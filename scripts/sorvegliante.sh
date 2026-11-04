#!/bin/bash
# Ripresa automatica: da cron ogni 30 minuti. Se il giro non gira e non è finito, lo rilancia (giro.sh è idempotente).
#   */30 * * * * ~/visibilita-pa/scripts/sorvegliante.sh 2026-11-pilota /home/mxmap.it/visibilita-pa/lavoro/pilota/enti.json
set -u
cd "$(dirname "$0")/.."
RUN="$1"; ELENCO="${2:-}"
[ -f "lavoro/giro-$RUN.finito" ] && exit 0
mkdir -p log
ELENCO="$ELENCO" setsid nohup scripts/giro.sh "$RUN" >> "log/giro-$RUN.log" 2>&1 < /dev/null &
