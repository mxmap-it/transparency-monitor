#!/usr/bin/env bash
# OONI services watchdog: the backend (18767) must answer the test-helpers route and oohelperd (18765)
# must answer HTTP. A port that is open but does not answer means a stuck process: it is killed by PID
# (taken from ss, never pkill by pattern) and ensure_services restarts both. Cron: every 10 minutes.
set -u
cd "$(dirname "$0")/.."

check() {  # $1 = port, $2 = path, $3 = expected substring
    curl -fsS -m 10 "http://127.0.0.1:$1$2" 2>/dev/null | grep -q "$3"
}

kill_port() {
    local pid
    pid=$(ss -tlnp "sport = :$1" 2>/dev/null | grep -oP 'pid=\K[0-9]+' | head -1)
    [ -n "${pid:-}" ] && kill "$pid" 2>/dev/null && sleep 2
}

check 18767 /api/v1/test-helpers web-connectivity || kill_port 18767
check 18765 / "" || true   # oohelperd answers 404 on /: reachable is enough; -f fails on 404, so probe the socket
curl -s -m 10 -o /dev/null "http://127.0.0.1:18765/" || kill_port 18765

.venv/bin/python -c "from visibilita_pa.core import ooni; ooni.ensure_services()"
