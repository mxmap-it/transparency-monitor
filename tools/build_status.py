"""Stato quasi in tempo reale dei lavori, per la pagina «Lavori in corso» del sito (Fabio, 7/12/2026).

Scrive `build/public/status/status.json`: lotti di lavorazione (stato, avanzamento, ultima riga di log), tunnel
residenziale (solo acceso/spento), backup, attività da avviare e decisioni attese dalla ROADMAP, ultimi commit.
Gira ogni 5 minuti (cron di mxmap.it). Solo letture; nessun IP pubblico nel file: il sito è pubblico.

Uso: .venv/bin/python tools/build_status.py [--out build/public/status/status.json]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visibilita_pa.core.privacy import mask_ipv4  # noqa: E402

# Lotti noti: id, titolo, pilastro, che cosa fa, file di log, marcatore di fine, processo (regex su `ps`), lock.
# Un lotto nuovo si aggiunge qui (e nel watchdog, che lo tiene in vita).
BATCHES = [
    dict(id="pvl-level1-2026-12-pvl", title="PVL livello 1 — giro di dicembre", pillar="PVL",
         what="Apre ogni link ai documenti di gara pubblicato nella PVL (790.710 URL) e registra se funziona.",
         log="log/pvl-level1-2026-12-pvl.log", done="lavoro/pvl-level1/2026-12-pvl.finished",
         proc=r"pvl\.level1 measure --run 2026-12-pvl"),
    dict(id="pvl-level1-2026-12-recheck", title="PVL livello 1 — seconde misure", pillar="PVL",
         what="Rimisura i link falliti in giorni diversi: un KO conta solo se si ripete (regola dei 3 giorni).",
         log="log/pvl-level1-2026-12-recheck.log", done="lavoro/pvl-level1/2026-12-recheck.finished",
         proc=r"pvl_level1\.sh 2026-12-recheck"),
    dict(id="pvl-level3-2026-12-sample", title="PVL livello 3 — campione", pillar="PVL",
         what="Sul campione: i documenti di gara sono indicizzabili dai motori di ricerca?",
         log="lavoro/pvl-level3/2026-12-sample.watchdog.log", done="lavoro/pvl-level3/2026-12-sample.finished",
         proc=r"pvl\.level3"),
    dict(id="at-discovery-full-2026-12", title="AT — imbuto di scoperta dalla home", pillar="AT",
         what="Per ogni ente cerca la sezione «Amministrazione trasparente» partendo dalla home: statico, JavaScript, "
              "interazione, browser reale.",
         log="lavoro/at-discovery/full-2026-12.log", done="lavoro/at-discovery/full-2026-12.finished",
         proc=r"products\.at\.discovery"),
    dict(id="at-discovery-l5", title="AT — ultimo gradino da una linea di casa", pillar="AT",
         what="Riprova di notte, da una connessione residenziale, gli enti che respingono il server.",
         log="log/at-discovery-l5.log", done="", proc=r"at_discovery_l5\.sh"),
    dict(id="at-discovery-expand-2026-12", title="AT — imbuto sugli enti fuori IndicePA", pillar="AT",
         what="Le 702 sezioni non ancora misurate degli enti fuori IndicePA entrati nel perimetro il 7/12 "
              "(indicepa-expand): stesso imbuto dalla home.",
         log="lavoro/at-discovery/expand-2026-12.log", done="lavoro/at-discovery/expand-2026-12.finished",
         proc=r"discovery run --run expand-2026-12"),
    dict(id="at-alt-entries-2026-12", title="AT — ingressi alternativi (T-002)", pillar="AT",
         what="Per gli enti in cui la sezione non è stata trovata, l'imbuto riparte da un sito alternativo: quello "
              "scritto in IndicePA a volte è sbagliato, assente o superato.",
         log="lavoro/at-discovery/alt-2026-12.log", done="", proc=r"discovery alt-entries"),
    dict(id="at-map-recheck-2026-12", title="AT — ricontrollo delle sezioni (novembre)", pillar="AT",
         what="Rimisura ogni sezione trovata in giorni diversi, per confermare gli esiti.",
         log="lavoro/at-map/recheck-2026-12.log", done="lavoro/at-map/recheck-2026-12.finished",
         proc=r"recheck run --run 2026-12 "),
    dict(id="at-map-recheck-2026-12h", title="AT — ricontrollo delle sezioni nuove", pillar="AT",
         what="Stesso ricontrollo per le 13.928 sezioni trovate dall'imbuto di dicembre.",
         log="lavoro/at-map/recheck-2026-12h.log", done="lavoro/at-map/recheck-2026-12h.finished",
         proc=r"recheck run --run 2026-12h"),
    dict(id="at-map-ladder-2026-12", title="AT — scala dei client", pillar="AT",
         what="Per le sezioni che respingono il bot: quale client passa (browser, Chrome reale)?",
         log="lavoro/at-map/ladder-2026-12.log", done="lavoro/at-map/ladder-2026-12.finished",
         proc=r"ladder-recheck"),
    dict(id="foia-2026-12", title="Accesso civico — giro completo", pillar="FOIA",
         what="Cerca la pagina dell'accesso civico di ogni ente e controlla ufficio, recapiti e registro.",
         log="log/foia-watchdog.log", done="lavoro/foia/runs/foia-2026-12/finished", proc=r"foia_run\.sh|products\.foia"),
    dict(id="foia-expand-2026-12", title="Accesso civico — enti fuori IndicePA", pillar="FOIA",
         what="Lo stesso giro dell'accesso civico per gli 876 enti fuori IndicePA entrati nel perimetro il 7/12.",
         log="lavoro/foia/runs/foia-expand-2026-12/run.log", done="lavoro/foia/runs/foia-expand-2026-12/finished",
         proc=r"foia_run\.sh foia-expand|--run-id foia-expand"),
    dict(id="residential-countercheck", title="Controprova da una linea di casa", pillar="trasversale",
         what="I link che falliscono dal server si riprovano da una connessione residenziale: blocco del datacenter "
              "o sito davvero irraggiungibile?",
         log="log/residential-countercheck.log", done="lavoro/residential/countercheck-2026-11.finished",
         proc=r"countercheck\.py run"),
    dict(id="llm-countersearch", title="Contro-ricerca con più LLM (pilota T-001)", pillar="trasversale",
         what="Sui negativi, più assistenti AI cercano la sezione che il software non ha trovato; ogni caso trovato "
              "diventa un bug da correggere nel software.",
         log="lavoro/llm-countersearch/pilot-2026-12/run.log", done="", proc=r"llm_countersearch"),
    dict(id="at-map-l5-2026-12", title="AT — misura delle sezioni trovate da casa (L5)", pillar="AT",
         what="1.221 sezioni che l'imbuto ha trovato solo dalla linea di casa (L5, notti dal 4/12) e che il Monitor non "
              "vedeva: misura di accessibilità e indicizzabilità con la scala dei client e la controprova da casa.",
         log="lavoro/at-map/at-l5-2026-12.build.log", done="lavoro/at-map/at-l5-2026-12.finished",
         proc=r"map build --run at-l5-2026-12"),
    dict(id="at-l5home-countercheck-2026-12", title="AT — controprova da casa delle sezioni trovate solo da casa",
         pillar="AT",
         what="861 sezioni che il server non raggiunge e che l'imbuto ha aperto da casa: la scala dei client si rifà "
              "dalla linea di casa (finestra 00-07, tetto della notte) per confermarle come bloccate ai datacenter.",
         log="lavoro/at-map/l5home-countercheck-2026-12.log", done="lavoro/at-map/l5home-countercheck-2026-12.finished",
         proc=r"l5_countercheck.py"),
    dict(id="at-confirm-2026-12", title="AT — imbuto di conferma dei negativi (D7)", pillar="AT",
         what="Per ogni sezione «non trovata dalla home»: tutti i menu aperti, tutti i link letti in JavaScript, poi "
              "screenshot della pagina intera con testo visibile e OCR. Ogni sezione trovata così è un bug del "
              "software con ticket.",
         log="lavoro/at-confirm/confirm-2026-12-redo.log", done="", proc=r"confirm_negatives.py"),
    dict(id="llm-nosite-2026-12", title="Enti senza sito in IndicePA: sito chiesto alle LLM", pillar="AT",
         what="Per i 725 enti senza sito in IndicePA e senza misura AT, una LLM per ente (a rotazione) cerca il sito "
              "istituzionale; il sito proposto diventa un ingresso dell'imbuto e vale solo se la sezione passa la "
              "validazione (Fabio, 7/12/2026).",
         log="lavoro/llm-countersearch/nosite-2026-12/ask.log", done="lavoro/llm-countersearch/nosite-2026-12/ask.finished",
         proc=r"llm_countersearch/run.py ask --run nosite"),
]
PROGRESS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T[\d:]+(?:Z|[+-]\d{2}:\d{2})\s+(\d+)/(\d+)\b")  # «<ts> 737750/790710 …»
TS_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})")


def ps_lines() -> list[str]:
    try:
        return subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True, timeout=10).stdout.splitlines()
    except (OSError, subprocess.TimeoutExpired):
        return []


def last_lines(p: Path, n: int = 40) -> list[str]:
    try:
        with open(p, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 16384))
            return [x for x in f.read().decode("utf-8", "replace").splitlines() if x.strip()][-n:]
    except OSError:
        return []


def clean(line: str) -> str:
    line = mask_ipv4(line.strip())
    return line if len(line) <= 220 else line[:217] + "…"


def batch_state(b: dict, procs: list[str]) -> dict:
    log = ROOT / b["log"]
    lines = last_lines(log)
    alive = any(re.search(b["proc"], p) for p in procs)
    done = bool(b["done"]) and (ROOT / b["done"]).exists()
    state = "running" if alive else "done" if done else "waiting"
    progress = None
    for ln in reversed(lines):
        m = PROGRESS_RE.search(ln)
        if m:
            a, t = int(m[1]), int(m[2])
            if 0 < t and a <= t:
                progress = {"done": a, "total": t, "pct": round(100 * a / t, 1)}
                break
    last = next((clean(x) for x in reversed(lines) if TS_RE.match(x)), clean(lines[-1]) if lines else "")
    mtime = datetime.fromtimestamp(log.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") \
        if log.exists() else None
    return {k: b[k] for k in ("id", "title", "pillar", "what")} | {
        "state": state, "progress": progress, "last_line": last, "log_updated": mtime}


def tunnel_state() -> dict:
    """Solo acceso o spento: l'IP d'uscita non si scrive mai."""
    try:
        r = subprocess.run(["curl", "-s", "-m", "8", "-o", "/dev/null", "-w", "%{http_code}",
                            "--socks5-hostname", "127.0.0.1:1080", "https://example.com"],
                           capture_output=True, text=True, timeout=15)
        up = r.stdout.strip() not in ("", "000")
    except (OSError, subprocess.TimeoutExpired):
        up = False
    return {"up": up, "window": "00-07 ora italiana", "note": "linea residenziale per la controprova"}


def roadmap_items() -> tuple[list[dict], list[dict]]:
    """(da avviare, decisioni attese) dalle tabelle della ROADMAP con la colonna «stato» (le sezioni correnti;
    le tabelle storiche R0-R9 non hanno uno stato per riga)."""
    todo, gates = [], []
    section, cols = "", []
    for ln in (ROOT / "ROADMAP.md").read_text(encoding="utf-8").splitlines():
        if ln.startswith("## "):
            section, cols = ln[3:].strip(), []
        if not ln.startswith("|") or ln.startswith("|---"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if cells and cells[0] == "#":
            cols = cells
            continue
        if "stato" not in cols or len(cells) != len(cols):
            continue
        row = dict(zip(cols, cells))
        item = {"id": row["#"], "task": row.get("compito", ""), "status": row["stato"],
                "depends": row.get("dipende da", ""), "section": section}
        st = item["status"].lower()
        if st.startswith(("fatto", "**fatto", "✅", "chius")):
            continue
        if "⛔" in ln:
            gates.append(item)
        elif any(k in st for k in ("todo", "da progettare", "da fare", "da avviare", "proposta")):
            todo.append(item)
    return todo, gates


def git_log(n: int = 12) -> list[dict]:
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "log", f"-{n}", "--format=%h%x09%cI%x09%s"],
                             capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    rows = []
    for ln in out.splitlines():
        h, ts, s = ln.split("\t", 2)
        rows.append({"commit": h, "ts": ts, "subject": mask_ipv4(s)})
    return rows


def backup_state() -> dict:
    p = ROOT / "lavoro/.backup-secondario.last"
    return {"last": p.read_text().strip() if p.exists() else None, "copies": 14,
            "where": "secondo server del progetto"}


def build() -> dict:
    procs = ps_lines()
    todo, gates = roadmap_items()
    return {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "refresh_s": 300,
            "batches": [batch_state(b, procs) for b in BATCHES],
            "tunnel": tunnel_state(), "backup": backup_state(),
            "todo": todo, "gates": gates, "commits": git_log()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "build/public/status/status.json"))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(build(), ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
