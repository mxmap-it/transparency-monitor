#!/bin/bash
# Fine della finestra notturna del tunnel residenziale (07:00, decisione di Fabio 30/11): ferma i lavori via
# casa ancora attivi. Sono tutti ripartibili (ogni esito si registra subito) e il watchdog li riprende la notte dopo.
# Cron: 0 7 * * * ~/visibilita-pa/scripts/residential_night_stop.sh >> ~/visibilita-pa/log/jobs-watchdog.log 2>&1
for p in "countercheck.py run" "map cross-pvl-residential" "confirm_sites.py --recheck-home-errors" \
         "validate_control.py --recheck-home-errors" "confirm_sites.py --retry-errors" \
         "discovery residential"; do
    pkill -TERM -f "python.*$p" && echo "$(date -u +%FT%TZ) finestra notturna chiusa: fermato $p"
done
exit 0
