#!/bin/bash
# Run completo dell'imbuto di scoperta AT (METODO at-discovery-0.2) dal datacenter, livelli L0-L4, ripartibile.
# Enti: `discovery targets` (AT «non misurati» del Monitor + sezioni non trovate dalla home).
#
# Uso, come mxmap.it (sopravvive alla sessione):
#   cd ~/visibilita-pa && setsid nohup scripts/at_discovery_run.sh [RUN] [ENTITIES] [PARALLEL] >/dev/null 2>&1 </dev/null &
#
# - Checkpoint: entity_status in lavoro/at-discovery/discovery.sqlite. Un ente finito non si rifà; uno interrotto a
#   metà si rifà da capo (i tentativi restano, vale l'ultimo di ogni livello).
# - Istanza unica: flock su lavoro/at-discovery/<RUN>.lock; PID dello script in <RUN>.pid.
# - Se Python esce con errore si riparte dopo 60 s, al massimo 20 volte. A fine lavoro: resoconto e <RUN>.finished.
# - Ritmo: >= 5 s per IP (core/pacing.py), nice 10. L5 (residenziale) NON parte da qui: scripts/at_discovery_l5.sh.
# - Nessun cron: la riga del watchdog è proposta in STATE.md e aspetta l'ok di Fabio.
set -u
cd "$(dirname "$0")/.."
RUN="${1:-full-2026-12}"
ENTITIES="${2:-lavoro/at-discovery/full-2026-12-entities.json}"
PARALLEL="${3:-8}"
W=lavoro/at-discovery
LOG="$W/$RUN.log"
MARK="$W/$RUN.finished"
ts() { date -u +%FT%TZ; }
[ -f "$MARK" ] && { echo "$(ts) $RUN già finito ($MARK)" >> "$LOG"; exit 0; }
exec 9> "$W/$RUN.lock"
flock -n 9 || { echo "$(ts) $RUN già in corso (lock $W/$RUN.lock)" >> "$LOG"; exit 0; }
echo $$ > "$W/$RUN.pid"
for i in $(seq 1 20); do
    echo "$(ts) avvio $i: run=$RUN entities=$ENTITIES parallel=$PARALLEL" >> "$LOG"
    nice -n 10 .venv/bin/python -m visibilita_pa.products.at.discovery run --run "$RUN" --entities "$ENTITIES" \
        --levels L0-L4 --parallel "$PARALLEL" >> "$LOG" 2>&1 9>&-
    rc=$?
    if [ "$rc" -eq 0 ]; then
        .venv/bin/python -m visibilita_pa.products.at.discovery report --run "$RUN" >> "$LOG" 2>&1 9>&-
        touch "$MARK"
        echo "$(ts) $RUN finito" >> "$LOG"
        exit 0
    fi
    echo "$(ts) uscita rc=$rc: riparto tra 60 s" >> "$LOG"
    sleep 60
done
echo "$(ts) $RUN: 20 uscite con errore, mi fermo" >> "$LOG"
exit 1
