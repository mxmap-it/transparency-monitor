#!/bin/bash
# L5 residenziale dell'imbuto di scoperta AT (METODO at-discovery-0.2): la coda L5 di tutti i run, dalla linea di casa.
# In coda ci sono solo gli enti che il datacenter non raggiunge: home irraggiungibile (non la pagina segnaposto),
# CAPTCHA, link AT forte respinto dal datacenter. Prima i blocchi (WAF, CAPTCHA, timeout), ultimi i DNS morti.
#
# Uso, come mxmap.it:
#   cd ~/visibilita-pa && setsid nohup scripts/at_discovery_l5.sh [RUNS] >/dev/null 2>&1 </dev/null &
# RUNS: «all» (predefinito), un run o più run separati da virgola.
#
# Regole (decisione di Fabio, /opt/residenziale/LEGGIMI.md):
# - solo tra le 00:00 e le 07:00 Europe/Rome: fuori finestra esce subito (rc 3); dentro, Python smette di prendere
#   enti alle 07:00 e residential_night_stop.sh lo ferma comunque;
# - regola g1 di D8 (Fabio 2/12, ops-pace-0.4): solo dopo lavoro/residential/countercheck-2026-11.finished, uno slot di
#   core/tunnel.py (un filo), entro 3 connessioni in tutto e il tetto comune di 2.800 URL via casa per notte: senza
#   slot esce (rc 3); se la finestra chiude, il tetto finisce o un lavoro più importante aspetta, L5 si ferma (rc 4);
# - tunnel provato con una richiesta vera prima di partire e prima di ogni ente (fail closed): se cade durante un
#   tentativo, il tentativo diventa `error` e l'ente resta in coda;
# - nessun CAPTCHA si risolve. Nessun cron nuovo: lo rilancia scripts/jobs_watchdog.sh (D8, opzione 1).
set -u
cd "$(dirname "$0")/.."
RUNS="${1:-all}"
W=lavoro/at-discovery
LOG="$W/l5.log"
ts() { date -u +%FT%TZ; }
h=$(TZ=Europe/Rome date +%H)
# finestra della linea di casa: 00-07 più le estensioni decise da Fabio (core/tunnel.py, window-extension.json)
if ! .venv/bin/python -c 'import sys; from visibilita_pa.core import tunnel; sys.exit(0 if tunnel.in_night_window() else 1)'; then
    echo "$(ts) fuori dalla finestra della linea di casa (ora $h Europe/Rome): niente L5" >> "$LOG"
    exit 3
fi
exec 9> "$W/l5.lock"
flock -n 9 || { echo "$(ts) L5 già in corso (lock $W/l5.lock)" >> "$LOG"; exit 0; }
echo $$ > "$W/l5.pid"
nice -n 10 .venv/bin/python -m visibilita_pa.products.at.discovery residential --run "$RUNS" --parallel 1 \
    >> "$LOG" 2>&1 9>&-
rc=$?
echo "$(ts) L5 uscito rc=$rc" >> "$LOG"
exit $rc
