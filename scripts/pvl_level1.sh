#!/bin/bash
# PVL level 1 full run (R3.4): restartable, single instance, run from cron every 30 minutes.
#   */30 * * * * ~/visibilita-pa/scripts/pvl_level1.sh 2026-11-pvl >> ~/visibilita-pa/log/pvl-level1-2026-11-pvl.log 2>&1
# Phase 1: first measure of every URL from the server (idempotent: done URLs are skipped).
# Phase 2: once phase 1 is complete, daily recheck of provisional network outcomes (3-day rule), then export.
# Ends with lavoro/pvl-level1/RUN.finished when nothing is provisional any more.
set -u
cd "$(dirname "$0")/.."
RUN="$1"; PARALLEL="${PARALLEL:-128}"
F="lavoro/pvl-level1/$RUN.finished"
[ -f "$F" ] && exit 0
mkdir -p log
exec 9> "lavoro/pvl-level1/$RUN.lock"
flock -n 9 || exit 0
PY="nice -n 10 .venv/bin/python -m visibilita_pa.products.pvl.level1"
todo=$(.venv/bin/python - "$RUN" <<'P'
import sqlite3, sys
c = sqlite3.connect(f"lavoro/pvl-level1/{sys.argv[1]}.sqlite")
print(c.execute("SELECT count(*) FROM urls WHERE url_id NOT IN (SELECT url_id FROM measures WHERE origin='server' AND attempt=1)").fetchone()[0])
P
)
if [ "$todo" -gt 0 ]; then
  echo "$(date -u +%FT%TZ) measure: $todo to do"
  $PY measure --run "$RUN" --origin server --parallel "$PARALLEL"
  $PY export --run "$RUN" > /dev/null
  exit 0
fi
$PY recheck --run "$RUN" --origin server --parallel "$PARALLEL"; rc=$?
$PY export --run "$RUN" > /dev/null
[ "$rc" -eq 0 ] && touch "$F" && echo "$(date -u +%FT%TZ) finished"
exit 0
