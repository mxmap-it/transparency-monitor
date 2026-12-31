"""Esegue gli stadi della pipeline dichiarati in pipeline/stages.json (decisione di Fabio, 13/12/2026).

    python pipeline/run.py list                       # stadi e gruppi
    python pipeline/run.py show <stadio>              # ingressi, uscite, rete, comando
    python pipeline/run.py run demo                   # rifà da zero gli stadi offline su dati finti
    python pipeline/run.py run <stadio|gruppo> [--network] [--dry-run] [--set chiave=valore ...]

Predefinito offline: uno stadio con `network: true` parte solo con --network. Un ingresso mancante ferma lo stadio
prima di eseguirlo (rc 2), con il motivo. Ogni esecuzione aggiunge una riga a `log/pipeline-runs.jsonl` (stadio,
comando, inizio, fine, codice di uscita, commit del codice). I segnaposto `{run}`, `{entities}` si danno con --set;
`{python}` è l'interprete che esegue questo file.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from glob import glob
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGES = ROOT / "pipeline" / "stages.json"
RUN_LOG = ROOT / "log" / "pipeline-runs.jsonl"


def load(path: Path = STAGES) -> dict:
    spec = json.loads(path.read_text(encoding="utf-8"))
    ids = [s["id"] for s in spec["stages"]]
    if len(ids) != len(set(ids)):
        raise SystemExit("stages.json: id di stadio ripetuti")
    for g, members in spec.get("groups", {}).items():
        missing = [m for m in members if m not in ids]
        if missing:
            raise SystemExit(f"stages.json: il gruppo {g} cita stadi inesistenti {missing}")
    return spec


def resolve(spec: dict, name: str) -> list[dict]:
    by_id = {s["id"]: s for s in spec["stages"]}
    if name in spec.get("groups", {}):
        return [by_id[i] for i in spec["groups"][name]]
    if name in by_id:
        return [by_id[name]]
    raise SystemExit(f"stadio o gruppo sconosciuto: {name!r} (python pipeline/run.py list)")


def fill(items: list[str], values: dict[str, str]) -> list[str]:
    out = []
    for x in items:
        for k, v in values.items():
            x = x.replace("{" + k + "}", v)
        out.append(x)
    return out


def missing_inputs(stage: dict, values: dict[str, str]) -> list[str]:
    """Ingressi dichiarati che non ci sono (un segnaposto non dato conta come mancante). `<run>` resta generico."""
    out = []
    for p in fill(stage.get("inputs", []), values):
        if "{" in p:
            out.append(p)
            continue
        if "<" in p:
            p = p.split("<", 1)[0]
        if not (glob(str(ROOT / p)) if "*" in p else (ROOT / p).exists()):
            out.append(p)
    return out


def git_commit() -> str:
    r = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def log_run(row: dict) -> None:
    RUN_LOG.parent.mkdir(parents=True, exist_ok=True)
    with RUN_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def run_stage(stage: dict, values: dict[str, str], network: bool, dry_run: bool,
              produced: frozenset[str] = frozenset()) -> int:
    """`produced`: uscite degli stadi precedenti dello stesso gruppo; in prova a secco contano come presenti."""
    sid = stage["id"]
    if stage.get("network") and not network:
        print(f"[{sid}] stadio di rete: serve --network (e il rispetto di AGENTS.md: 5 s per host, niente CAPTCHA)")
        return 2
    miss = missing_inputs(stage, values)
    if dry_run:
        miss = [p for p in miss if p not in produced]
    if miss:
        hint = "" if stage.get("inputs_public", True) else " (ingressi del server, non pubblici: vedi pipeline/PIPELINE.md)"
        print(f"[{sid}] ingressi mancanti: {', '.join(miss)}{hint}")
        return 2
    cmd = fill(stage["cmd"], values)
    if any("{" in c for c in cmd):
        print(f"[{sid}] segnaposto senza valore nel comando: {' '.join(cmd)} (usa --set chiave=valore)")
        return 2
    print(f"[{sid}] {stage['title']}\n  $ {' '.join(cmd)}", flush=True)
    if dry_run:
        return 0
    start = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rc = subprocess.run(cmd, cwd=ROOT).returncode
    log_run({"stage": sid, "cmd": cmd, "start": start, "end": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "rc": rc, "commit": git_commit()})
    print(f"[{sid}] uscita {rc}")
    return rc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    s = sub.add_parser("show")
    s.add_argument("name")
    r = sub.add_parser("run")
    r.add_argument("name")
    r.add_argument("--network", action="store_true", help="permette gli stadi che fanno richieste in rete")
    r.add_argument("--dry-run", action="store_true", help="controlla ingressi e comandi senza eseguire")
    r.add_argument("--set", action="append", default=[], metavar="CHIAVE=VALORE", help="segnaposto del comando")
    a = ap.parse_args(argv)
    spec = load()
    if a.cmd == "list":
        for st in spec["stages"]:
            flags = ("rete" if st.get("network") else "offline") + ("" if st.get("inputs_public", True) else ", ingressi del server")
            print(f"{st['id']:<26} {st['title']} [{flags}]")
        for g, members in spec.get("groups", {}).items():
            print(f"gruppo {g}: {' → '.join(members)}")
        return 0
    if a.cmd == "show":
        for st in resolve(spec, a.name):
            print(json.dumps(st, ensure_ascii=False, indent=1))
        return 0
    values = {"python": sys.executable}
    for kv in a.set:
        k, _, v = kv.partition("=")
        values[k] = v
    produced: frozenset[str] = frozenset()
    for st in resolve(spec, a.name):
        rc = run_stage(st, values, a.network, a.dry_run, produced)
        if rc:
            return rc
        produced |= set(fill(st.get("outputs", []), values))
    return 0


if __name__ == "__main__":
    sys.exit(main())
