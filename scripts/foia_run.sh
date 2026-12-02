#!/bin/bash
# Giro dell'accesso civico dal server (foia-pipeline-0.1, METODO «Accesso civico: pipeline»), ripartibile.
# Pilota: con ENTITIES_FROM. Giro completo (via di Fabio su D8 (f), 2/12): senza ENTITIES_FROM e con
# FULL_RUN_APPROVED=<riferimento alla decisione>, passato a `crawl universe --full-run-approved`.
#
# Uso, come mxmap.it (sopravvive alla sessione):
#   cd ~/visibilita-pa && setsid nohup scripts/foia_run.sh RUN_ID [ENTITIES_FROM] [WORKERS] >/dev/null 2>&1 </dev/null &
#   es. scripts/foia_run.sh foia-pilot-2026-12b lavoro/foia/pilot-sample-2026-12.json 8
#   giro completo: FULL_RUN_APPROVED="decisions/fabio-answers-2026-12-02.md D8 (f)" scripts/foia_run.sh foia-2026-12 "" 8
# Nessuna PEC e nessuna comunicazione: lo script misura ed esporta (export --validate), non invia nulla.
#
# - Universo: se manca runs/RUN_ID/entities.json lo crea (`crawl universe`, con --entities-from se dato).
# - Attesa: non parte finché è vivo un processo di rete avviato prima del Pacer condiviso (W1-0, 1/12 22:04Z),
#   cioè il run dell'imbuto `discovery run` che non vede il DB del ritmo: si riprova ogni 5 minuti, al massimo
#   48 ore (WAIT_BEFORE, WAIT_MAX_S).
# - Lista nera: `tools/ops/blacklist_check.py run --home skip` una volta per giro; con l'allarme (rc 1) non parte.
# - Misura: `crawl run`; se Python esce con errore si riparte dopo 60 s, al massimo 3 volte. Gli enti finiti non si
#   rifanno; quelli in errore si riprovano (al massimo 3 tentativi per ente).
# - A fine giro: `export --validate` (non pubblica nulla) e stato.
# - Istanza unica: flock su runs/RUN_ID/script.lock; PID dello script in runs/RUN_ID/script.pid.
# - Log: lavoro/foia/runs/RUN_ID/run.log. Stop: kill del PID in script.pid e del Python `crawl run --run-id RUN_ID`.
# - Ritmo: >= 5 s per IP (Pacer condiviso), limiti di ENT-R12/R13, nice 10. Nessun cron.
set -u
cd "$(dirname "$0")/.."
RUN="${1:?RUN_ID}"
FROM="${2:-}"
WORKERS="${3:-8}"
WAIT_BEFORE="${WAIT_BEFORE:-2026-12-01T22:04:00Z}"
WAIT_MAX_S="${WAIT_MAX_S:-172800}"
FULL_RUN_APPROVED="${FULL_RUN_APPROVED:-}"
D="lavoro/foia/runs/$RUN"
mkdir -p "$D"
LOG="$D/run.log"
PY=.venv/bin/python
ts() { date -u +%FT%TZ; }
[ -f "$D/finished" ] && { echo "$(ts) $RUN già finito ($D/finished)" >> "$LOG"; exit 0; }
exec 9> "$D/script.lock"
flock -n 9 || { echo "$(ts) $RUN già in corso (lock $D/script.lock)" >> "$LOG"; exit 0; }
echo $$ > "$D/script.pid"

legacy_net_jobs() {  # processi di rete avviati prima del Pacer condiviso
    local cutoff
    cutoff=$(date -u -d "$WAIT_BEFORE" +%s)
    ps -eo pid=,lstart=,args= | while read -r pid d1 d2 d3 d4 d5 args; do
        case "$args" in
            *"visibilita_pa.products.at.discovery run"*)
                started=$(date -d "$d1 $d2 $d3 $d4 $d5" +%s 2>/dev/null || echo 0)
                [ "$started" -lt "$cutoff" ] && echo "$pid" ;;
        esac
    done
}

waited=0
while :; do
    old=$(legacy_net_jobs | tr '\n' ' ')
    [ -z "$old" ] && break
    if [ "$waited" -ge "$WAIT_MAX_S" ]; then
        echo "$(ts) attesa finita senza via: processi senza Pacer condiviso ancora vivi ($old); non parto" >> "$LOG"
        exit 3
    fi
    [ "$waited" -eq 0 ] && echo "$(ts) attendo la fine o il riavvio di: $old (senza Pacer condiviso)" >> "$LOG"
    sleep 300
    waited=$((waited + 300))
done

# lista nera prima del giro (W1-0): solo dal server; allarme (rc 1) = l'IP del server è stato bloccato, non si parte
if [ ! -f "$D/blacklist.done" ]; then
    $PY tools/ops/blacklist_check.py run --home skip >> "$LOG" 2>&1 9>&-
    brc=$?
    echo "$(ts) blacklist_check rc=$brc" >> "$LOG"
    [ "$brc" -eq 1 ] && { echo "$(ts) allarme lista nera: non parto (lavoro/blacklist/latest.json)" >> "$LOG"; exit 4; }
    date -u +%FT%TZ > "$D/blacklist.done"
fi
if [ ! -f "$D/entities.json" ]; then
    echo "$(ts) universo: run=$RUN entities-from=${FROM:-tutti}" >> "$LOG"
    $PY -m visibilita_pa.products.foia.crawl universe --run-id "$RUN" ${FROM:+--entities-from "$FROM"} \
        ${FULL_RUN_APPROVED:+--full-run-approved "$FULL_RUN_APPROVED"} >> "$LOG" 2>&1 9>&- \
        || { echo "$(ts) universo fallito" >> "$LOG"; exit 2; }
fi
for i in 1 2 3; do
    echo "$(ts) avvio $i: run=$RUN workers=$WORKERS" >> "$LOG"
    nice -n 10 $PY -m visibilita_pa.products.foia.crawl run --run-id "$RUN" --workers "$WORKERS" >> "$LOG" 2>&1 9>&-
    rc=$?
    [ "$rc" -eq 0 ] && break
    echo "$(ts) uscita rc=$rc: riparto tra 60 s" >> "$LOG"
    sleep 60
done
$PY -m visibilita_pa.products.foia.crawl status --run "$RUN" >> "$LOG" 2>&1 9>&-
$PY -m visibilita_pa.products.foia.export --run "$RUN" --validate >> "$LOG" 2>&1 9>&-
echo "$(ts) export rc=$?; fine dello script" >> "$LOG"
