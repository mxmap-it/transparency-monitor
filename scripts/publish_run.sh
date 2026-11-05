#!/usr/bin/env bash
# Pubblica un run nel repo dati transparency-monitor (SPECIFICA §1). SOLO manuale, mai da cron.
# Uso: scripts/publish_run.sh <run_id_sorgente> <run_id_pubblico>   (es. 2026-11-pilota 2026-11-pilot)
set -euo pipefail
SRC=${1:?run_id sorgente}; DST=${2:?run_id pubblico}
RADICE=$(cd "$(dirname "$0")/.." && pwd)
TM=${TM_DIR:-$HOME/transparency-monitor}
test -d "$TM/.git" || { echo "repo dati non trovato in $TM (TM_DIR per cambiarlo)"; exit 1; }
test -e "$TM/runs/$DST" && { echo "runs/$DST esiste già: i run sono immutabili (usa ${DST}r1)"; exit 1; }
mkdir -p "$TM/runs/$DST"
cp "$RADICE/pubblica/giri/$SRC/enti.csv" "$TM/runs/$DST/entities.csv"
cp "$RADICE/pubblica/giri/$SRC/riepilogo.json" "$TM/runs/$DST/summary.json"
COMMIT=$(git -C "$RADICE" rev-parse --short HEAD)
METODO=$(python3 - "$RADICE" <<'P'
import re,sys
print(re.search(r"versione (\d+\.\d+\.\d+)", open(sys.argv[1]+"/METODO.md",encoding="utf-8").readline()).group(1))
P
)
"$RADICE/.venv/bin/python" - "$TM/runs/$DST" "$DST" "$COMMIT" "$METODO" <<'P'
import hashlib,json,sys,datetime
from pathlib import Path
d,run,commit,metodo=Path(sys.argv[1]),sys.argv[2],sys.argv[3],sys.argv[4]
files={p.name:{"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"bytes":p.stat().st_size}
       for p in sorted(d.iterdir()) if p.name!="manifest.json"}
summary=json.loads((d/"summary.json").read_text(encoding="utf-8"))
m={"schema":"transparency-monitor.run-manifest/0.1","run_id":run,"generated":summary.get("generato",""),
   "published":datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
   "method_version":summary.get("metodo",metodo),
   "code":{"repo":"mxmap-it/monitoraggio-pvl-e-amministrazione-trasparente","commit":commit},
   "entities":summary.get("enti",0),"files":files,"immutable":True,"license":"CC BY 4.0"}
(d/"manifest.json").write_text(json.dumps(m,ensure_ascii=False,indent=1),encoding="utf-8")
(d.parents[1]/"LATEST").write_text(run+"\n")
P
git -C "$TM" add -A
git -C "$TM" commit -m "Run $DST (metodo $METODO, codice $COMMIT)" -m "Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>"
echo "fatto: ora 'git -C $TM push' (manuale, come da regola)"
