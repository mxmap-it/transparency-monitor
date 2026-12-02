#!/bin/bash
# Watchdog of the long resumable jobs (AGENTS.md: every long job has a cron watchdog). Cron: every 30 minutes.
#   */30 * * * * ~/visibilita-pa/scripts/jobs_watchdog.sh >> ~/visibilita-pa/log/jobs-watchdog.log 2>&1
# Each job: skipped when its .finished marker exists; otherwise started under `flock -n` on the same lock the
# running instance holds (so a running job is never duplicated). A clean exit (rc 0) writes the marker.
# To add a job: one `job` line. To stop one for good: touch its marker.
set -u
cd "$(dirname "$0")/.."

tunnel_up() {  # residential SOCKS tunnel from Fabio's desktop (probe-0.2): answers through 127.0.0.1:1080
    curl -s -o /dev/null -m 15 --socks5-hostname 127.0.0.1:1080 https://www.google.com/
}

night() {  # residential window decided by Fabio (30/11): 00:00-07:00 Europe/Rome (system time zone)
    local h; h=$(date +%H); [ "$h" -lt 7 ]
}

job() {  # $1 name, $2 lock file, $3 marker, $4 log, rest = command
    local name="$1" lock="$2" marker="$3" log="$4"; shift 4
    [ -f "$marker" ] && return 0
    # quick check: lock held -> running
    if ! flock -n "$lock" true; then return 0; fi
    echo "$(date -u +%FT%TZ) start $name"
    setsid nohup bash -c 'flock -n "$1" nice -n 10 "${@:4}" >> "$3" 2>&1 && touch "$2"' _ \
        "$lock" "$marker" "$log" "$@" < /dev/null > /dev/null 2>&1 &
}

job cross-pvl-2026-11 lavoro/at-map/cross-pvl.lock lavoro/at-map/cross-pvl-2026-11.finished \
    log/at-map-cross-pvl.log \
    .venv/bin/python -m visibilita_pa.products.at.map cross-pvl --run cross-pvl-2026-11 \
    --pairs lavoro/at-map/pvl-pairs-2026-11.csv

# re-measure of the trasparenza-pa.net sections after the platform's robots.txt change of 29/11/2026
# (server only, no tunnel, any hour; resumable on remeasure_done, changes in lavoro/at-map/changes-2026-12.jsonl)
job at-map-remeasure-tpn lavoro/at-map/remeasure.lock \
    lavoro/at-map/remeasure-tpn-robots-2026-11-29.finished log/at-map-remeasure.log \
    .venv/bin/python -m visibilita_pa.products.at.map remeasure --run cross-pvl-2026-11 \
    --host-re '(^|\.)trasparenza-pa\.net\.?$' --label tpn-robots-2026-11-29

# residential retry: without the tunnel every error would be recorded as final, so it waits for the tunnel
night && tunnel_up && job indicepa-expand-retry-errors lavoro/indicepa-expand/confirm.lock \
    lavoro/indicepa-expand/retry-errors-2026-11.finished log/indicepa-expand-confirm.log \
    .venv/bin/python tools/indicepa_expand/confirm_sites.py --retry-errors --limit 100000

# stall watchdog of the counter-check (W1-1, OPS-04; the night of 30/11 was lost with the process alive): inside the
# 00-07 window, alive for 40 min without a new result -> alarm in lavoro/residential/health.json (refreshed at every
# pass, also by day) and stop; the job line below starts it again. One line in this log only on alarm.
.venv/bin/python tools/residential/countercheck.py health --stall-minutes 40 --restart

# residential counter-check of the server KO (cross-pvl + PVL L1); stops with rc 2 when the tunnel drops.
# No closing screenshots during the run (verification of 2/12: they would delay the .finished that cross-pvl-residential,
# the rc97 retry, L5 and AT-04 wait for); the cases closed get them afterwards with `countercheck.py screenshots`.
night && tunnel_up && job residential-countercheck-2026-11 lavoro/residential/countercheck.lock \
    lavoro/residential/countercheck-2026-11.finished log/residential-countercheck.log \
    .venv/bin/python tools/residential/countercheck.py run --until 07:00 --screenshots none

# then: cross-pvl pairs accepted from home join the AT map (one connection; after the counter-check,
# so the project never holds more than 3 tunnel connections — /opt/residenziale/LEGGIMI.md)
[ -f lavoro/residential/countercheck-2026-11.finished ] && night && tunnel_up && \
    job cross-pvl-residential-2026-11 lavoro/at-map/cross-pvl.lock \
    lavoro/at-map/cross-pvl-residential-2026-11.finished log/at-map-cross-pvl.log \
    .venv/bin/python -m visibilita_pa.products.at.map cross-pvl-residential --run cross-pvl-2026-11

# then: the errors of the 18/11 indicepa-expand residential retry, redone once with the tunnel verified
# (that retry had no tunnel check); one connection, in parallel with cross-pvl-residential (2 in all)
[ -f lavoro/residential/countercheck-2026-11.finished ] && night && tunnel_up && \
    job indicepa-recheck-home-errors lavoro/indicepa-expand/confirm.lock \
    lavoro/indicepa-expand/recheck-home-errors-2026-11.finished log/indicepa-expand-confirm.log \
    .venv/bin/python tools/indicepa_expand/confirm_sites.py --recheck-home-errors --limit 100000
[ -f lavoro/indicepa-expand/recheck-home-errors-2026-11.finished ] && night && tunnel_up && \
    job indicepa-control-recheck-home-errors lavoro/indicepa-expand/confirm.lock \
    lavoro/indicepa-expand/control-recheck-home-errors-2026-11.finished log/indicepa-expand-confirm.log \
    .venv/bin/python tools/indicepa_expand/validate_control.py --recheck-home-errors
