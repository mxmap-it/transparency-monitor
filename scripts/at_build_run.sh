#!/bin/bash
# Build AT del giro completo (D8 (c), via di Fabio del 2/12; pacchetto W2-3, passi 1-2): parte da solo alla fine
# dell'imbuto L0-L4. Ripartibile, istanza unica, senza cron.
#
# Uso, come mxmap.it (sopravvive alla sessione):
#   cd ~/visibilita-pa && setsid nohup scripts/at_build_run.sh [DISCOVERY_RUN] [MAP_RUN] [PARALLEL] >/dev/null 2>&1 </dev/null &
#   DISCOVERY_RUN (full-2026-12)  run dell'imbuto; MAP_RUN (at-home-2026-12)  run della mappa; PARALLEL (4)
# Passi:
#   1. attende lavoro/at-discovery/DISCOVERY_RUN.finished (un controllo ogni POLL s, al massimo WAIT_MAX_S: poi
#      allarme in lavoro/at-map/MAP_RUN.alarm e uscita senza rete);
#   2. `discovery export --run DISCOVERY_RUN` (e del pilota pilot-2026-12-01): scrive
#      lavoro/at-discovery/<run>-measure-entities.json e <run>-outcomes.jsonl (senza rete);
#   3. `map build --run MAP_RUN --entities lavoro/at-discovery/DISCOVERY_RUN-measure-entities.json --ladder`: le
#      sezioni trovate si misurano come ogni sezione (indicizzabilità). Ritmo >= 5 s per IP col Pacer condiviso; la
#      scala va da casa solo con uno slot di core/tunnel.py, cioè di notte, dopo la controprova e entro il tetto di
#      2.800 URL (ops-pace-0.4); altrimenti il caso va nella coda residenziale. Riprende dalle entità senza mappa.
#      Se Python esce con errore si riparte dopo 60 s, al massimo 5 volte. A fine lavoro: lavoro/at-map/MAP_RUN.finished.
# Poi (a mano, W2-3 passi 3-5): `map recheck`, `tools/at/additions.py`, `tools/make_real_data.py`.
# Stop: kill del PID in lavoro/at-map/MAP_RUN.build.pid e del Python `map build --run MAP_RUN`; si riprende
# rilanciando lo stesso comando (le mappe fatte restano).
set -u
cd "$(dirname "$0")/.."
DRUN="${1:-full-2026-12}"
MRUN="${2:-at-home-2026-12}"
PARALLEL="${3:-4}"
POLL="${POLL:-600}"
WAIT_MAX_S="${WAIT_MAX_S:-432000}"
W=lavoro/at-map
D=lavoro/at-discovery
LOG="$W/$MRUN.build.log"
MARK="$W/$MRUN.finished"
PY=.venv/bin/python
ts() { date -u +%FT%TZ; }
log() { echo "$(ts) [$MRUN] $*" >> "$LOG"; }
mkdir -p "$W"
[ -f "$MARK" ] && { log "già finito ($MARK)"; exit 0; }
exec 9> "$W/$MRUN.build.lock"
flock -n 9 || { log "già in corso (lock $W/$MRUN.build.lock)"; exit 0; }
echo $$ > "$W/$MRUN.build.pid"

waited=0
while [ ! -f "$D/$DRUN.finished" ]; do
    if [ "$waited" -ge "$WAIT_MAX_S" ]; then
        echo "$(ts) attesa di $D/$DRUN.finished scaduta dopo ${waited}s: niente build" >> "$W/$MRUN.alarm"
        log "ALLARME: attesa scaduta"
        exit 2
    fi
    [ $((waited % 3600)) -eq 0 ] && log "attendo $D/$DRUN.finished (${waited}s)"
    sleep "$POLL"
    waited=$((waited + POLL))
done

log "export dell'imbuto: $DRUN e pilot-2026-12-01"
$PY -m visibilita_pa.products.at.discovery export --run "$DRUN" >> "$LOG" 2>&1 9>&- || { log "export fallito"; exit 3; }
$PY -m visibilita_pa.products.at.discovery export --run pilot-2026-12-01 >> "$LOG" 2>&1 9>&- || log "export del pilota fallito (non blocca)"
ENT="$D/$DRUN-measure-entities.json"
[ -s "$ENT" ] || { log "manca $ENT"; exit 3; }
git rev-parse HEAD > "$W/$MRUN.code" 2>/dev/null

for i in 1 2 3 4 5; do
    log "build $i: entities=$ENT parallel=$PARALLEL --ladder"
    PYTHONDONTWRITEBYTECODE=1 nice -n 10 $PY -m visibilita_pa.products.at.map build --run "$MRUN" --entities "$ENT" \
        --ladder --parallel "$PARALLEL" >> "$LOG" 2>&1 9>&-
    rc=$?
    if [ "$rc" -eq 0 ]; then
        $PY -m visibilita_pa.products.at.map status --run "$MRUN" >> "$LOG" 2>&1 9>&-
        touch "$MARK"
        log "finito"
        exit 0
    fi
    log "uscita rc=$rc: riparto tra 60 s"
    sleep 60
done
log "5 uscite con errore, mi fermo"
exit 1
