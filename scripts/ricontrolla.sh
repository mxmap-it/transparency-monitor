#!/bin/bash
# Regola dei 3 giorni (METODO.md, 1.3.0): una volta al giorno rimisura gli enti con esito di rete ancora provvisorio
# e riesporta il run. Da cron dopo la fine di giro.sh, es.: 30 6 * * * ~/visibilita-pa/scripts/ricontrolla.sh 2026-12
# Idempotente nello stesso giorno UTC; quando non restano casi provvisori crea lavoro/ricontrolla-RUN.finito.
set -u
cd "$(dirname "$0")/.."
RUN="${1:?run}"
ELENCO="${ELENCO:-}"
mkdir -p log lavoro
exec 9>"lavoro/ricontrolla-$RUN.lock"
flock -n 9 || exit 0
[ -f "lavoro/ricontrolla-$RUN.finito" ] && exit 0
[ -f "lavoro/giro-$RUN.finito" ] || { echo "$(date -u +%FT%TZ) giro $RUN non ancora finito"; exit 0; }
PY=(nice -n 10 .venv/bin/python -m visibilita_pa.products.at.run)
X=()
[ -z "${DISPLAY:-}" ] && command -v xvfb-run >/dev/null && X=(xvfb-run -a)
EL=()
[ -n "$ELENCO" ] && EL=(--elenco "$ELENCO")
until "${X[@]}" "${PY[@]}" ricontrolla --run "$RUN" "${EL[@]}"; rc=$?; [ $rc -ne 3 ]; do :; done
"${PY[@]}" esporta --run "$RUN" || exit 1
[ "$rc" -eq 0 ] && touch "lavoro/ricontrolla-$RUN.finito"
echo "$(date -u +%FT%TZ) ricontrolla $RUN: rc=$rc"
