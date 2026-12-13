#!/bin/bash
# Watchdog of the long resumable jobs (AGENTS.md: every long job has a cron watchdog). Cron: every 30 minutes.
#   */30 * * * * ~/visibilita-pa/scripts/jobs_watchdog.sh >> ~/visibilita-pa/log/jobs-watchdog.log 2>&1
# Each job: skipped when its .finished marker exists; otherwise started under `flock -n` on the same lock the
# running instance holds (so a running job is never duplicated). A clean exit (rc 0) writes the marker.
# To add a job: one `job` line. To stop one for good: touch its marker.
set -u
cd "$(dirname "$0")/.."

tunnel_up() {  # residential SOCKS tunnel from Fabio's desktop (probe-0.2): answers through 127.0.0.1:1080
    # 4/12: dal vecchio tunnel mxmap.it Google cade in TLS mentre i siti PA rispondono: basta uno dei due
    curl -s -o /dev/null -m 15 --socks5-hostname 127.0.0.1:1080 https://www.google.com/ || \
        curl -s -o /dev/null -m 15 --socks5-hostname 127.0.0.1:1080 https://example.com/
}

night() {  # residential window decided by Fabio (30/11): 00:00-07:00 Europe/Rome (system time zone),
    # plus the recovery Fabio asks for explicitly (lavoro/residential/window-extension.json, core/tunnel.py)
    local h; h=$(date +%H); [ "$h" -lt 7 ] && return 0
    .venv/bin/python -c 'import sys; from visibilita_pa.core import tunnel; sys.exit(0 if tunnel.in_night_window() else 1)' 2>/dev/null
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

script_job() {  # $1 name, $2 lock, $3 marker, $4 log, rest = command that takes its own lock and writes its own marker
    # (scripts/*.sh con `flock -n 9`, `map recheck`): il watchdog guarda il lock senza tenerlo, e non scrive il marcatore
    local name="$1" lock="$2" marker="$3" log="$4"; shift 4
    [ -f "$marker" ] && return 0
    if ! flock -n "$lock" true; then return 0; fi
    echo "$(date -u +%FT%TZ) start $name"
    setsid nohup nice -n 10 "$@" >> "$log" 2>&1 < /dev/null &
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

# home counter-check of the December PVL run 2026-12-pvl (Fabio 12/12, option 1): own job lock (the run takes
# countercheck-2026-12.lock itself), marker written by job() only on rc 0 (= finished); tunnel cap from
# window-extension.json (max_connections, T-007: 6). After it: integrate 2026-12-pvl in make_real_data (STATE.md).
night && tunnel_up && job residential-countercheck-2026-12 lavoro/residential/countercheck-2026-12.job.lock \
    lavoro/residential/countercheck-2026-12.finished log/residential-countercheck-2026-12.log \
    .venv/bin/python tools/residential/countercheck.py run --run 2026-12 --level1-run 2026-12-pvl \
    --cross-run cross-pvl-2026-12 --sources-dir lavoro/residential/sources-2026-12 --screenshots none --parallel 60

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

# D8 (g1, 2/12): ripasso unico da casa delle 1.061 righe rc97 del 26/11 (+32 control_check), slot `indicepa-recheck`,
# conta nel tetto della notte; rc 2 (finestra chiusa, tetto, precedenza) non scrive il marcatore e riprende dopo
[ -f lavoro/indicepa-expand/control-recheck-home-errors-2026-11.finished ] && night && tunnel_up && \
    job indicepa-recheck-rc97 lavoro/indicepa-expand/confirm.lock \
    lavoro/indicepa-expand/recheck-rc97-2026-11.finished log/indicepa-expand-confirm.log \
    .venv/bin/python tools/indicepa_expand/confirm_sites.py --recheck-rc97 --limit 100000
[ -f lavoro/indicepa-expand/recheck-rc97-2026-11.finished ] && night && tunnel_up && \
    job indicepa-control-recheck-rc97 lavoro/indicepa-expand/confirm.lock \
    lavoro/indicepa-expand/control-recheck-rc97-2026-11.finished log/indicepa-expand-confirm.log \
    .venv/bin/python tools/indicepa_expand/validate_control.py --recheck-rc97

# --- D8, opzione 1 del watchdog (Fabio, 2/12: «fai il giro completo»): righe solo per i lavori lunghi esistenti, nessun
# orario nuovo. Ogni lavoro ha il suo lock e il suo marcatore; un .alarm o un .stop lo lasciano fermo per un controllo
# a mano. I lavori via casa seguono la regola g1 (core/tunnel.py, ops-pace-0.4).
FUNNEL_DONE=lavoro/at-discovery/full-2026-12.finished
COUNTERCHECK_DONE=lavoro/residential/countercheck-2026-11.finished

# (a) imbuto AT L0-L4 `full-2026-12`, dal datacenter (riprende dagli enti senza esito)
# Blocco: il 2/12 sera il processo è rimasto vivo senza toccare la rete per un'ora (21:17-22:14Z). Vivo ma senza righe
# nel log da 45 minuti (era 60; secondo blocco il 3/12 13:34Z) -> stack nel log (SIGUSR1), poi si ferma l'intero gruppo di processi (browser compresi) e la riga sotto lo riavvia.
FUNNEL_PID=$(cat lavoro/at-discovery/full-2026-12.pid 2>/dev/null)
if [ ! -f "$FUNNEL_DONE" ] && [ -n "$FUNNEL_PID" ] && kill -0 "$FUNNEL_PID" 2>/dev/null && \
        [ -n "$(find lavoro/at-discovery/full-2026-12.log -mmin +45 2>/dev/null)" ]; then
    echo "$(date -u +%FT%TZ) imbuto full-2026-12 bloccato (log fermo da 45 min): fermo il gruppo $FUNNEL_PID"
    pkill -USR1 -g "$FUNNEL_PID" -f "visibilita_pa.products.at.discovery" 2>/dev/null; sleep 3  # stack nel log
    kill -TERM -- "-$FUNNEL_PID" 2>/dev/null; sleep 10; kill -KILL -- "-$FUNNEL_PID" 2>/dev/null; sleep 2
fi
script_job at-discovery-full-2026-12 lavoro/at-discovery/full-2026-12.lock "$FUNNEL_DONE" log/at-discovery-watchdog.log \
    scripts/at_discovery_run.sh full-2026-12 lavoro/at-discovery/full-2026-12-entities.json 8

# (b) L5 residenziale dell'imbuto: notte, tunnel su, solo dopo il .finished della controprova; uno slot, tetto per notte.
# Nessun marcatore di fine (la coda cresce con l'imbuto): per fermarlo `touch lavoro/at-discovery/l5.stop`
[ -f "$COUNTERCHECK_DONE" ] && night && tunnel_up && \
    script_job at-discovery-l5 lavoro/at-discovery/l5.lock lavoro/at-discovery/l5.stop log/at-discovery-watchdog.log \
    scripts/at_discovery_l5.sh all

# (d) W1-2, ricontrollo confermabile della mappa AT (stesso run e parallelismo del lancio del 2/12); scrivono da sé il
# loro .finished; `lavoro/at-map/recheck-2026-12.stop` li ferma entrambi
[ ! -f lavoro/at-map/recheck-2026-12.stop ] && \
    script_job at-map-recheck-2026-12 lavoro/at-map/recheck-2026-12.lock lavoro/at-map/recheck-2026-12.finished \
    lavoro/at-map/recheck-2026-12.log env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m visibilita_pa.products.at.map \
    recheck run --run 2026-12 --parallel 6
# W2-3 (5/12): ricontrollo confermabile delle 13.928 sezioni AT nuove della mappa at-home-2026-12 (universo:
# lavoro/at-map/recheck-2026-12h-input.json, le sezioni non presenti nel 2026-12); stesso ritmo e stesse regole
[ ! -f lavoro/at-map/recheck-2026-12h.stop ] && \
    script_job at-map-recheck-2026-12h lavoro/at-map/recheck-2026-12h.lock lavoro/at-map/recheck-2026-12h.finished \
    lavoro/at-map/recheck-2026-12h.log env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m visibilita_pa.products.at.map \
    recheck run --run 2026-12h --parallel 6
[ ! -f lavoro/at-map/recheck-2026-12.stop ] && \
    script_job at-map-ladder-2026-12 lavoro/at-map/ladder-2026-12.lock lavoro/at-map/ladder-2026-12.finished \
    lavoro/at-map/ladder-2026-12.log env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m visibilita_pa.products.at.map \
    ladder-recheck --run 2026-12 --parallel 3

# W1-3, seconde misure PVL L1 `2026-12-recheck` (aspetta da sé la fine dell'imbuto; fermo se c'è il .alarm)
[ ! -f lavoro/pvl-level1/2026-12-recheck.alarm ] && \
    script_job pvl-level1-2026-12-recheck lavoro/pvl-level1/2026-12-recheck.lock lavoro/pvl-level1/2026-12-recheck.finished \
    log/pvl-level1-2026-12-recheck.log env INPUT=lavoro/pvl-level1/2026-12-recheck.input.csv \
    WAIT_FOR="$FUNNEL_DONE" BLACKLIST=1 LOOP=3600 PARALLEL=64 \
    HTTP_SOURCE=lavoro/residential/sources/pvl-level1-http-2026-12.csv \
    NETWORK_SOURCE=lavoro/pvl-level1/2026-12-recheck/pvl-level1-network-2026-12.csv \
    scripts/pvl_level1.sh 2026-12-recheck 2026-11-pvl

# (e) giro PVL L1 di dicembre su tutti gli URL (`2026-12-pvl`, confronto con 2026-11-pvl; fermo se c'è il .alarm)
[ ! -f lavoro/pvl-level1/2026-12-pvl.alarm ] && \
    script_job pvl-level1-2026-12-pvl lavoro/pvl-level1/2026-12-pvl.lock lavoro/pvl-level1/2026-12-pvl.finished \
    log/pvl-level1-2026-12-pvl.log env HOST_THRESHOLD=100000000 BLACKLIST=1 LOOP=3600 PARALLEL=128 \
    scripts/pvl_level1.sh 2026-12-pvl 2026-11-pvl

# W1-6, PVL livello 3 del campione: le origini saltate per IP occupato si rifanno a imbuto finito, poi export
[ -f "$FUNNEL_DONE" ] && job pvl-level3-2026-12-sample lavoro/pvl-level3/2026-12-sample.lock \
    lavoro/pvl-level3/2026-12-sample.finished lavoro/pvl-level3/2026-12-sample.watchdog.log \
    bash -c '.venv/bin/python -m visibilita_pa.products.pvl.level3 measure --run 2026-12-sample && .venv/bin/python -m visibilita_pa.products.pvl.level3 export --run 2026-12-sample'

# (f) W1-9 -> giro FOIA completo `foia-2026-12`: dopo il pilota `foia-pilot-2026-12b` (finito) e la fine dell'imbuto,
# perché l'universo prende le ricette di partenza da discovery.sqlite. Nessuna PEC, nessuna comunicazione.
[ -f lavoro/foia/runs/foia-pilot-2026-12b/finished ] && [ -f "$FUNNEL_DONE" ] && \
    script_job foia-2026-12 lavoro/foia/runs/foia-2026-12/script.lock lavoro/foia/runs/foia-2026-12/finished \
    log/foia-watchdog.log env FULL_RUN_APPROVED="decisions/fabio-answers-2026-12-02.md D8 (f)" \
    scripts/foia_run.sh foia-2026-12 "" 8

exit 0  # le righe con [ … ] && finiscono con rc 1 quando la condizione è falsa: non è un errore
