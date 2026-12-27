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
#   HOST_THRESHOLD (2000)     `sample --host-threshold`: gli host con al più tanti URL si misurano tutti; un valore
#                             più grande di ogni host (es. 100000000) misura tutti gli URL (giro di dicembre, D8 e)
#   PARALLEL (128)            fili, uno per IP       DRY_RUN=1 stampa i comandi e non esegue nulla
#   WAIT_FOR=<file>           niente rete finché il file non esiste (es. lavoro/at-discovery/full-2026-12.finished)
#   WAIT_MAX_S (259200)       oltre questa attesa si ferma senza misurare
#   BLACKLIST=1               tools/ops/blacklist_check.py run --home skip prima della prima misura (rc 1: non parte)
#   LOOP=<s>                  ripete il giro ogni <s> secondi finché il run non è finito (al posto del cron)
#   HTTP_SOURCE=<file>        dopo il confronto riscrive la lista della controprova (`level1_review http-source`)
#   NETWORK_SOURCE=<file>     a run finito, gli esiti di rete confermati dal server senza verdetto da casa
#                             (`level1_review network-source`); da tenere fuori da lavoro/residential/sources/
# Allarmi: attesa di WAIT_FOR scaduta o lista nera -> RUN.alarm (riga con data e motivo), da controllare a mano.
# Codice: prima di ogni measure/recheck una riga in RUN.code.log (git HEAD, sha256 dei moduli usati): se cambia
# fra un passo e l'altro, le misure dello stesso run vengono da codice diverso.
# Stop: kill del PID in lavoro/pvl-level1/RUN.pid e del Python `level1 measure|recheck --run RUN`; si riprende
# rilanciando lo stesso comando (le misure fatte restano).
set -u
cd "$(dirname "$0")/.."
RUN="${1:?RUN}"; PREV="${2:-}"
SEED="${SEED:-sizing-2026-11-05}"; PARALLEL="${PARALLEL:-128}"; INPUT="${INPUT:-}"; DRY_RUN="${DRY_RUN:-0}"
HOST_THRESHOLD="${HOST_THRESHOLD:-2000}"
WAIT_FOR="${WAIT_FOR:-}"; WAIT_MAX_S="${WAIT_MAX_S:-259200}"; BLACKLIST="${BLACKLIST:-0}"; LOOP="${LOOP:-}"
HTTP_SOURCE="${HTTP_SOURCE:-}"; NETWORK_SOURCE="${NETWORK_SOURCE:-}"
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
    else run $L1 sample --run "$RUN" --seed "$SEED" --host-threshold "$HOST_THRESHOLD"; run $L1 measure --run "$RUN" --origin server --parallel "$PARALLEL"; fi
    run $L1 recheck --run "$RUN" --origin server --parallel "$PARALLEL"
    run $L1 export --run "$RUN" "${prev_args[@]}"
    [ -n "$PREV" ] && [ -n "$INPUT" ] && run $REVIEW compare --run "$PREV" --with "$RUN"
    [ -n "$PREV" ] && [ -n "$HTTP_SOURCE" ] && run $REVIEW http-source --run "$PREV" --with "$RUN" --out "$HTTP_SOURCE"
    [ -n "$PREV" ] && [ -n "$NETWORK_SOURCE" ] && run $REVIEW network-source --run "$PREV" --with "$RUN" --out "$NETWORK_SOURCE"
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

is_number() {  # count fallito (sqlite occupato, Python ucciso) = risposta vuota: non si può decidere il passo
    case "$1" in ''|*[!0-9]*) log "conteggio degli URL fallito ('$1'): non proseguo"; return 1;; esac
}

alarm() { echo "$(ts) $*" >> "$W/$RUN.alarm"; log "ALLARME: $*"; }

code_mark() {  # provenienza del codice che misura (verifica di W1-3: il job importa i moduli a ogni passo)
    local head files
    head=$(git rev-parse HEAD 2>/dev/null || echo unknown)
    files=$(sha256sum visibilita_pa/products/pvl/level1.py visibilita_pa/products/pvl/dedup.py \
        visibilita_pa/registry/icann_tlds.txt visibilita_pa/core/common.py 2>/dev/null | awk '{printf "%s:%s ", $2, substr($1,1,16)}')
    echo "$(ts) $1 head=$head dirty=$(git status --porcelain -- visibilita_pa/products/pvl visibilita_pa/registry/icann_tlds.txt 2>/dev/null | wc -l) $files" >> "$W/$RUN.code.log"
}

review() {  # confronto con PREV e lista della controprova (senza rete)
    [ -n "$PREV" ] && [ -n "$INPUT" ] && run $REVIEW compare --run "$PREV" --with "$RUN" 9>&-
    [ -n "$PREV" ] && [ -n "$HTTP_SOURCE" ] && run $REVIEW http-source --run "$PREV" --with "$RUN" --out "$HTTP_SOURCE" 9>&-
    return 0
}

waited=0
one_pass() {  # 0 = giro fatto, 1 = in attesa di WAIT_FOR, 2 = attesa scaduta, 3 = lista nera, 4 = errore
    if [ -n "$WAIT_FOR" ] && [ ! -f "$WAIT_FOR" ]; then
        [ "$waited" -ge "$WAIT_MAX_S" ] && { alarm "attesa di $WAIT_FOR scaduta dopo ${waited}s: non misuro"; return 2; }
        log "attendo $WAIT_FOR (${waited}s)"
        return 1
    fi
    urls=$(count urls); is_number "$urls" || return 4
    if [ "$urls" -eq 0 ]; then
        if [ -n "$INPUT" ]; then
            log "lista d'ingresso $INPUT"
        else
            log "campione con seme $SEED, host-threshold $HOST_THRESHOLD"
            run $L1 sample --run "$RUN" --seed "$SEED" --host-threshold "$HOST_THRESHOLD" 9>&- || return 4
        fi
    fi
    todo=$(count todo); is_number "$todo" || return 4
    urls=$(count urls); is_number "$urls" || return 4
    if [ "$todo" -gt 0 ] || [ "$urls" -eq 0 ]; then
        if [ "$BLACKLIST" = "1" ] && [ ! -f "$W/$RUN.blacklist.done" ]; then
            $PY tools/ops/blacklist_check.py run --home skip 9>&-
            brc=$?
            log "blacklist_check rc=$brc"
            [ "$brc" -eq 1 ] && { alarm "lista nera: non misuro (lavoro/blacklist/latest.json)"; return 3; }
            ts > "$W/$RUN.blacklist.done"
        fi
        log "measure: $todo da fare"
        code_mark measure
        run $L1 measure --run "$RUN" --origin server --parallel "$PARALLEL" ${INPUT:+--input "$INPUT"} 9>&-
        run $L1 export --run "$RUN" "${prev_args[@]}" 9>&- > /dev/null
        todo=$(count todo); is_number "$todo" || return 4
        [ "$todo" -eq 0 ] && review
        return 0
    fi
    code_mark recheck
    run $L1 recheck --run "$RUN" --origin server --parallel "$PARALLEL" 9>&-; rc=$?
    run $L1 export --run "$RUN" "${prev_args[@]}" 9>&- > /dev/null
    review
    if [ "$rc" -eq 0 ]; then
        [ -n "$PREV" ] && [ -n "$NETWORK_SOURCE" ] && run $REVIEW network-source --run "$PREV" --with "$RUN" --out "$NETWORK_SOURCE" 9>&-
        touch "$F"; log "finito"
    fi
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
