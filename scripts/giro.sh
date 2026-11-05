#!/bin/bash
# Un solo comando: rifà il giro da zero, da un clone pulito, ed è ripartibile e idempotente.
#   scripts/giro.sh [RUN]                 giro completo (tutti gli enti: SOLO con il via di Fabio)
#   ELENCO=file.json scripts/giro.sh RUN  giro su un elenco di enti (pilota)
# Passi: ambiente (.venv + requirements.lock + Chromium di Playwright, tutto come utente) -> fonti -> misura giro 1
#        -> conferma giro 2 a >= 60 min sui non accessibili -> esporta. Stato in lavoro/ (SQLite), log in log/.
# Rilanciarlo riprende dal punto in cui si era fermato; se è già in corso o finito esce subito (va bene da cron).
set -u
cd "$(dirname "$0")/.."
RUN="${1:-$(date +%Y-%m)}"
ELENCO="${ELENCO:-}"
PARALLELI="${PARALLELI:-12}"
MEMORIA="${MEMORIA:-8G}"
mkdir -p log lavoro
exec 9>"lavoro/giro-$RUN.lock"
flock -n 9 || { echo "$(date -u +%FT%TZ) giro $RUN già in corso"; exit 0; }
[ -f "lavoro/giro-$RUN.finito" ] && { echo "$(date -u +%FT%TZ) giro $RUN già finito"; exit 0; }
echo "$(date -u +%FT%TZ) giro $RUN: inizio o ripresa"
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv || exit 1; fi
.venv/bin/pip -q install -r requirements.lock || exit 1
.venv/bin/python -m playwright install chromium >/dev/null || exit 1
PY=(nice -n 10 .venv/bin/python -m visibilita_pa.products.at.run)
LIM=()
systemd-run --user --scope -q -p MemoryMax="$MEMORIA" true 2>/dev/null && LIM=(systemd-run --user --scope -q -p MemoryMax="$MEMORIA")
X=()
[ -z "${DISPLAY:-}" ] && command -v xvfb-run >/dev/null && X=(xvfb-run -a)
EL=()
[ -n "$ELENCO" ] && EL=(--elenco "$ELENCO")
if [ -z "$ELENCO" ] && [ ! -f "lavoro/fonti-$RUN.fatto" ]; then
  "${PY[@]}" fonti && touch "lavoro/fonti-$RUN.fatto" || exit 1
fi
# giro 1 (il sorvegliante interno esce con 3 su un ente bloccato: si rilancia subito, l'ente resta registrato)
until "${LIM[@]}" "${X[@]}" "${PY[@]}" misura --run "$RUN" "${EL[@]}" --uc --paralleli "$PARALLELI"; do
  [ $? -eq 3 ] || exit 1
done
# giro 2 di conferma: codice 4 = ci sono enti da riprovare quando saranno passati 60 minuti
while true; do
  "${LIM[@]}" "${X[@]}" "${PY[@]}" conferma --run "$RUN" "${EL[@]}" --paralleli "$PARALLELI"
  rc=$?
  [ $rc -eq 0 ] && break
  [ $rc -eq 4 ] || [ $rc -eq 3 ] || exit 1
  sleep 600
done
"${PY[@]}" esporta --run "$RUN" || exit 1
touch "lavoro/giro-$RUN.finito"
echo "$(date -u +%FT%TZ) giro $RUN finito"
