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
# - al massimo 3 connessioni nel tunnel CONTANDO gli altri lavori via casa del progetto (controprova 3,
#   cross-pvl-residential 1, ripassi indicepa 1): se non ce ne sono di libere esce (rc 3); se un altro lavoro parte
#   mentre L5 gira, L5 si ferma;
# - tunnel provato con una richiesta vera prima di partire e prima di ogni ente (fail closed): se cade durante un
#   tentativo, il tentativo diventa `error` e l'ente resta in coda;
# - nessun CAPTCHA si risolve. Nessun cron: si lancia a mano; la riga del watchdog aspetta l'ok di Fabio (STATE.md).
set -u
cd "$(dirname "$0")/.."
RUNS="${1:-all}"
W=lavoro/at-discovery
LOG="$W/l5.log"
ts() { date -u +%FT%TZ; }
h=$(TZ=Europe/Rome date +%H)
if [ "${h#0}" -ge 7 ] 2>/dev/null; then
    echo "$(ts) fuori dalla finestra 00:00-07:00 Europe/Rome (ora $h): niente L5" >> "$LOG"
    exit 3
fi
exec 9> "$W/l5.lock"
flock -n 9 || { echo "$(ts) L5 già in corso (lock $W/l5.lock)" >> "$LOG"; exit 0; }
echo $$ > "$W/l5.pid"
nice -n 10 .venv/bin/python -m visibilita_pa.products.at.discovery residential --run "$RUNS" --parallel 3 \
    >> "$LOG" 2>&1 9>&-
rc=$?
echo "$(ts) L5 uscito rc=$rc" >> "$LOG"
exit $rc
