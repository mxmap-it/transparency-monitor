#!/bin/bash
# Run del PVL livello 1 (R3.4; METODO «PVL — livello 1», pvl-L1-0.4): ripartibile, istanza unica, senza cron.
#
# Uso, come mxmap.it (sopravvive alla sessione):
#   cd ~/visibilita-pa && setsid nohup scripts/pvl_level1.sh RUN [PREV] >> log/pvl-level1-RUN.log 2>&1 < /dev/null &
#   RUN   id del run (lavoro/pvl-level1/RUN.sqlite)
#   PREV  run precedente: `export --previous PREV` (C4, stabilità per URL) e, per un run con lista d'ingresso,
#         confronto prima/seconda misura (`level1_review compare`)
# Passi (ogni giro fa il primo che serve):
#   0. RUN.finished esiste: esce;
#   1. run vuoto: `sample --seed SEED` (idempotente; stesso seme = stesso campione), oppure la lista INPUT;
#   2. URL senza la prima misura: `measure` (solo dopo WAIT_FOR e la verifica della lista nera), poi `export`;
#   3. tutti misurati: `recheck` (regola dei 3 giorni: misura solo gli esiti di rete provvisori, una volta al giorno
#      UTC), `export`, confronto con PREV; senza provvisori scrive RUN.finished.
# Ambiente:
#   SEED (sizing-2026-11-05)  seme del campione     INPUT     lista CSV (url, url_id, reason) al posto del campione
#   PARALLEL (128)            fili, uno per IP       DRY_RUN=1 stampa i comandi e non esegue nulla
#   WAIT_FOR=<file>           niente rete finché il file non esiste (es. lavoro/at-discovery/full-2026-12.finished)
#   WAIT_MAX_S (259200)       oltre questa attesa si ferma senza misurare
#   BLACKLIST=1               tools/ops/blacklist_check.py run --home skip prima della prima misura (rc 1: non parte)
#   LOOP=<s>                  ripete il giro ogni <s> secondi finché il run non è finito (al posto del cron)
#   HTTP_SOURCE=<file>        dopo il confronto riscrive la lista della controprova (`level1_review http-source`)
# Stop: kill del PID in lavoro/pvl-level1/RUN.pid e del Python `level1 measure|recheck --run RUN`; si riprende
# rilanciando lo stesso comando (le misure fatte restano).
set -u
cd "$(dirname "$0")/.."
RUN="${1:?RUN}"; PREV="${2:-}"
SEED="${SEED:-sizing-2026-11-05}"; PARALLEL="${PARALLEL:-128}"; INPUT="${INPUT:-}"; DRY_RUN="${DRY_RUN:-0}"
WAIT_FOR="${WAIT_FOR:-}"; WAIT_MAX_S="${WAIT_MAX_S:-259200}"; BLACKLIST="${BLACKLIST:-0}"; LOOP="${LOOP:-}"
HTTP_SOURCE="${HTTP_SOURCE:-}"
W="${PVL_L1_WORK:-lavoro/pvl-level1}"
F="$W/$RUN.finished"
ts() { date -u +%FT%TZ; }
log() { echo "$(ts) [$RUN] $*"; }
PY=".venv/bin/python"
L1="$PY -m visibilita_pa.products.pvl.level1"
REVIEW="$PY -m visibilita_pa.products.pvl.level1_review"
run() {  # esegue (nice 10) o, in prova a secco, stampa
    if [ "$DRY_RUN" = "1" ]; then echo "+ $*"; return 0; fi
    nice -n 10 "$@"
}
prev_args=(); [ -n "$PREV" ] && prev_args=(--previous "$PREV")

if [ "$DRY_RUN" = "1" ]; then  # il piano di un run completo, nell'ordine: nessun DB letto, nessuna rete
    if [ -n "$INPUT" ]; then run $L1 measure --run "$RUN" --origin server --input "$INPUT" --parallel "$PARALLEL"
    else run $L1 sample --run "$RUN" --seed "$SEED"; run $L1 measure --run "$RUN" --origin server --parallel "$PARALLEL"; fi
    run $L1 recheck --run "$RUN" --origin server --parallel "$PARALLEL"
    run $L1 export --run "$RUN" "${prev_args[@]}"
    [ -n "$PREV" ] && [ -n "$INPUT" ] && run $REVIEW compare --run "$PREV" --with "$RUN"
    [ -n "$PREV" ] && [ -n "$HTTP_SOURCE" ] && run $REVIEW http-source --run "$PREV" --with "$RUN" --out "$HTTP_SOURCE"
    exit 0
fi

[ -f "$F" ] && { log "già finito ($F)"; exit 0; }
mkdir -p "$W" log
exec 9> "$W/$RUN.lock"
flock -n 9 || { log "già in corso (lock $W/$RUN.lock)"; exit 0; }
echo $$ > "$W/$RUN.pid"

count() {  # $1 = urls | todo
    $PY - "$W/$RUN.sqlite" "$1" <<'P'
import sqlite3, sys
from pathlib import Path
if not Path(sys.argv[1]).exists():
    print(0); sys.exit()
c = sqlite3.connect(sys.argv[1])
if not c.execute("SELECT 1 FROM sqlite_master WHERE name='urls'").fetchone():
    print(0); sys.exit()
q = {"urls": "SELECT count(*) FROM urls",
     "todo": "SELECT count(*) FROM urls WHERE url_id NOT IN (SELECT url_id FROM measures WHERE origin='server' AND attempt=1)"}
print(c.execute(q[sys.argv[2]]).fetchone()[0])
P
}

review() {  # confronto con PREV e lista della controprova (senza rete)
    [ -n "$PREV" ] && [ -n "$INPUT" ] && run $REVIEW compare --run "$PREV" --with "$RUN" 9>&-
    [ -n "$PREV" ] && [ -n "$HTTP_SOURCE" ] && run $REVIEW http-source --run "$PREV" --with "$RUN" --out "$HTTP_SOURCE" 9>&-
    return 0
}

waited=0
one_pass() {  # 0 = giro fatto, 1 = in attesa di WAIT_FOR, 2 = attesa scaduta, 3 = lista nera, 4 = errore
    if [ -n "$WAIT_FOR" ] && [ ! -f "$WAIT_FOR" ]; then
        [ "$waited" -ge "$WAIT_MAX_S" ] && { log "attesa di $WAIT_FOR scaduta dopo ${waited}s: non misuro"; return 2; }
        log "attendo $WAIT_FOR (${waited}s)"
        return 1
    fi
    if [ "$(count urls)" -eq 0 ]; then
        if [ -n "$INPUT" ]; then
            log "lista d'ingresso $INPUT"
        else
            log "campione con seme $SEED"
            run $L1 sample --run "$RUN" --seed "$SEED" 9>&- || return 4
        fi
    fi
    todo=$(count todo)
    if [ "$todo" -gt 0 ] || [ "$(count urls)" -eq 0 ]; then
        if [ "$BLACKLIST" = "1" ] && [ ! -f "$W/$RUN.blacklist.done" ]; then
            $PY tools/ops/blacklist_check.py run --home skip 9>&-
            brc=$?
            log "blacklist_check rc=$brc"
            [ "$brc" -eq 1 ] && { log "allarme lista nera: non misuro (lavoro/blacklist/latest.json)"; return 3; }
            ts > "$W/$RUN.blacklist.done"
        fi
        log "measure: $todo da fare"
        run $L1 measure --run "$RUN" --origin server --parallel "$PARALLEL" ${INPUT:+--input "$INPUT"} 9>&-
        run $L1 export --run "$RUN" "${prev_args[@]}" 9>&- > /dev/null
        [ "$(count todo)" -eq 0 ] && review
        return 0
    fi
    run $L1 recheck --run "$RUN" --origin server --parallel "$PARALLEL" 9>&-; rc=$?
    run $L1 export --run "$RUN" "${prev_args[@]}" 9>&- > /dev/null
    review
    if [ "$rc" -eq 0 ]; then touch "$F"; log "finito"; fi
    return 0
}

while :; do
    one_pass; prc=$?
    [ -f "$F" ] && exit 0
    [ "$prc" -ge 2 ] && exit "$prc"
    [ -z "$LOOP" ] && exit 0
    sleep "$LOOP"
    [ "$prc" -eq 1 ] && waited=$((waited + LOOP))
done
