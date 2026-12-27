#!/bin/bash
# Snapshot settimanale pubblico di tutti i dati (decisione di Fabio, 13/12/2026): build, verifica (sha256 e IP di
# casa), pulizia delle settimane vecchie, link della settimana in SNAPSHOTS.md su GitHub (test prima del commit).
# Cron (domenica 03:30): 30 3 * * 0 ~/visibilita-pa/scripts/weekly_snapshot.sh >> ~/visibilita-pa/log/snapshot.log 2>&1
set -u
cd "$(dirname "$0")/.." || exit 1
exec 9>lavoro/snapshot.lock
flock -n 9 || { echo "$(date -u +%FT%TZ) snapshot già in corso"; exit 0; }
STORE=/home/mxmap.it/snapshots/visibilita-pa
MIN_FREE_GB=${MIN_FREE_GB:-25}
free_gb=$(df -BG --output=avail "$STORE" | tail -1 | tr -dc 0-9)
if [ "$free_gb" -lt "$MIN_FREE_GB" ]; then
  echo "$(date -u +%FT%TZ) spazio libero ${free_gb} GB < ${MIN_FREE_GB} GB: snapshot non fatto"; exit 2
fi
PY=.venv/bin/python
nice -n 15 ionice -c3 $PY tools/release/snapshot.py build || exit 1
nice -n 15 ionice -c3 $PY tools/release/snapshot.py verify || exit 1
$PY tools/release/snapshot.py gc --keep "${KEEP_WEEKS:-3}"
$PY tools/release/snapshot.py index --out SNAPSHOTS.md || exit 1
if ! git diff --quiet -- SNAPSHOTS.md; then
  if $PY -m pytest -q -x > log/snapshot-pytest.log 2>&1; then
    # solo SNAPSHOTS.md: nel checkout condiviso l'indice può contenere il lavoro a metà di un'altra sessione
    git commit -q -m "SNAPSHOTS: snapshot settimanale $(python3 -c 'import json;print(json.load(open("'$STORE'/latest.json"))["week"])')" \
      -m "Generato da scripts/weekly_snapshot.sh (decisione di Fabio, 13/12/2026)." \
      -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01D25ELRGL2qMYG6KkR7gLqX" -- SNAPSHOTS.md || { echo "$(date -u +%FT%TZ) commit di SNAPSHOTS.md fallito"; exit 1; }
  else
    echo "$(date -u +%FT%TZ) test falliti: SNAPSHOTS.md non pubblicato (log/snapshot-pytest.log)"; exit 1
  fi
fi
# anche un commit rimasto locale da un giro precedente: finché il push non riesce l'indice pubblico è vecchio
pending=$(git log --format=%h '@{u}..' -- SNAPSHOTS.md) || { echo "$(date -u +%FT%TZ) ramo remoto sconosciuto: SNAPSHOTS.md non pubblicato"; exit 1; }
if [ -n "$pending" ] && ! git push -q; then
  echo "$(date -u +%FT%TZ) push fallito: SNAPSHOTS.md resta nel commit locale, si riprova al prossimo giro o a mano"; exit 1
fi
echo "$(date -u +%FT%TZ) snapshot settimanale fatto"
