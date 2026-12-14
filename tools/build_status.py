"""Stato quasi in tempo reale dei lavori, per la pagina «Lavori in corso» del sito (Fabio, 7/12/2026).

Scrive `build/public/status/status.json`: i lavori del registro `pipeline/jobs.json` (T-008, 14/12) con stato
(in corso, pronto, in attesa con il motivo, pianificato con la prossima esecuzione, fermo, concluso), avanzamento e
ultima riga di log; le prossime 24 ore; tunnel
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
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visibilita_pa.core.privacy import mask_ipv4  # noqa: E402

JOBS_FILE = ROOT / "pipeline" / "jobs.json"  # registro unico dei lavori (T-008)
TZ = ZoneInfo("Europe/Rome")  # gli orari dei cron del server sono in ora italiana
WATCHDOG_CRON = "*/30 * * * *"


def load_jobs(path: Path = JOBS_FILE) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["jobs"]


PROGRESS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T[\d:]+(?:Z|[+-]\d{2}:\d{2})\s+(\d+)/(\d+)\b")  # «<ts> 737750/790710 …»
TS_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})")


def ps_lines() -> list[str]:
    """Righe di comando dei processi vivi, senza questo processo (che altrimenti si vedrebbe «in corso» da sé)."""
    try:
        out = subprocess.run(["ps", "-eo", "pid=,args="], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    me = {os.getpid(), os.getppid()}
    rows = []
    for ln in out.splitlines():
        pid, _, args = ln.strip().partition(" ")
        if pid.isdigit() and int(pid) not in me and "build_status.py" not in args:
            rows.append(args)
    return rows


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


def _field(spec: str, lo: int, hi: int) -> set[int]:
    out: set[int] = set()
    for part in spec.split(","):
        step = 1
        if "/" in part:
            part, st = part.split("/")
            step = int(st)
        if part == "*":
            a, b = lo, hi
        elif "-" in part:
            a, b = map(int, part.split("-"))
        else:
            a = b = int(part)
        out.update(range(a, b + 1, step))
    return out


def cron_next(expr: str, after: datetime) -> datetime | None:
    """Prossima esecuzione di un'espressione cron a 5 campi (numeri, *, */n, a-b, liste) dopo `after`, in ora
    italiana come il cron del server. Giorno del mese e della settimana: basta uno dei due se entrambi sono vincolati."""
    mi, ho, dom, mon, dow = expr.split()
    M, H = _field(mi, 0, 59), _field(ho, 0, 23)
    D, MO = _field(dom, 1, 31), _field(mon, 1, 12)
    W = {d % 7 for d in _field(dow, 0, 7)}
    t = after.astimezone(TZ).replace(second=0, microsecond=0) + timedelta(minutes=1)
    for _ in range(60 * 24 * 32):
        cw = (t.weekday() + 1) % 7  # cron: 0 = domenica
        day_ok = (t.day in D or cw in W) if (dom != "*" and dow != "*") else (t.day in D and cw in W)
        if t.minute in M and t.hour in H and t.month in MO and day_ok:
            return t
        t += timedelta(minutes=1)
    return None


DAYS = ("domenica", "lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato")


def cron_human(expr: str | None) -> str:
    """Le forme di cron del progetto in italiano; le altre restano come sono."""
    if not expr:
        return ""
    mi, ho, dom, mon, dow = expr.split()
    if mi.startswith("*/") and ho == dom == mon == dow == "*":
        return f"ogni {mi[2:]} minuti"
    if mi.isdigit() and ho == dom == mon == dow == "*":
        return f"ogni ora al minuto {mi}"
    if mi.isdigit() and ho.isdigit() and dom == mon == "*":
        at = f"{int(ho):02d}:{int(mi):02d}"
        return f"ogni giorno alle {at}" if dow == "*" else (
            f"ogni {DAYS[int(dow) % 7]} alle {at}" if dow.isdigit() else f"cron {expr}")
    return f"cron {expr}"


def _iso(ts: float | datetime | None) -> str | None:
    if ts is None:
        return None
    d = ts if isinstance(ts, datetime) else datetime.fromtimestamp(ts, timezone.utc)
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _progress(j: dict, lines: list[str]) -> dict | None:
    sp = j.get("progress")
    if sp and sp.get("sqlite"):
        db = ROOT / sp["sqlite"]
        if db.exists():
            try:
                c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
                done = int(c.execute(sp["sql"]).fetchone()[0])
                c.close()
                t = sp.get("total")
                return {"done": done, "total": t, "pct": round(100 * min(done, t) / t, 1) if t else None}
            except sqlite3.Error:
                pass
    for ln in reversed(lines):
        m = PROGRESS_RE.search(ln)
        if m:
            a, t = int(m[1]), int(m[2])
            if 0 < t and a <= t:
                return {"done": a, "total": t, "pct": round(100 * a / t, 1)}
    return None


def job_state(j: dict, procs: list[str], ctx: dict, by_id: dict[str, dict]) -> dict:
    """Stato di un lavoro: running, done, stopped, scheduled (cron), ready (il watchdog lo riavvia al prossimo
    giro), waiting (con i motivi: tunnel, finestra, lavoro da cui dipende, lancio a mano)."""
    now: datetime = ctx["now"]
    log = ROOT / j["log"] if j.get("log") else None
    lines = last_lines(log) if log else []
    alive = bool(j.get("proc")) and any(re.search(j["proc"], p) for p in procs)
    marker = ROOT / j["marker"] if j.get("marker") else None
    done = bool(marker) and marker.exists()
    stopped = [s for s in j.get("stop", []) if (ROOT / s).exists()]
    trig = j.get("trigger", {})
    reasons: list[str] = []
    next_run = None
    if alive:
        state = "running"
    elif done:
        state = "done"
    elif stopped:
        state = "stopped"
        reasons.append("fermato a mano per un controllo")
    elif trig.get("cron"):
        state = "scheduled"
        next_run = cron_next(trig["cron"], now)
    else:
        for n in j.get("needs", []):
            if n.startswith("after:"):
                dep = by_id.get(n[6:])
                dm = ROOT / dep["marker"] if dep and dep.get("marker") else None
                if not (dm and dm.exists()):
                    reasons.append("aspetta: " + (dep["title"] if dep else n[6:]))
            elif n == "night" and not ctx["night"]:
                reasons.append("fuori dalla finestra della linea di casa (00-07)")
            elif n == "tunnel" and not ctx["tunnel"]:
                reasons.append("linea di casa spenta")
        prog = _progress(j, lines)
        if trig.get("manual") and not reasons and prog and prog["total"] and prog["done"] >= prog["total"]:
            done = True  # lancio a mano senza marcatore, coda esaurita: concluso all'ultima riga di log
        elif trig.get("manual") and not reasons:
            reasons.append("da lanciare a mano")
        if done:
            state = "done"
        elif reasons:
            state = "waiting"
        else:
            state = "ready"
            next_run = cron_next(WATCHDOG_CRON, now)
    last = next((clean(x) for x in reversed(lines) if TS_RE.match(x)), clean(lines[-1]) if lines else "")
    return {k: j.get(k, "") for k in ("id", "title", "pillar", "kind", "what", "workflow", "stage", "then")} | {
        "trigger": "cron" if trig.get("cron") else "watchdog" if trig.get("watchdog") else "manuale",
        "cron": trig.get("cron"), "when": cron_human(trig.get("cron")), "needs": j.get("needs", []),
        "state": state, "reasons": reasons, "next_run": _iso(next_run),
        "finished": (_iso(marker.stat().st_mtime) if marker and marker.exists() else
                     _iso(log.stat().st_mtime) if log and log.exists() else None) if state == "done" else None,
        "progress": _progress(j, lines) if state != "scheduled" else None,
        "last_line": last, "log_updated": _iso(log.stat().st_mtime) if log and log.exists() else None}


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


def night_now() -> bool:
    try:
        from visibilita_pa.core import tunnel
        return tunnel.in_night_window()
    except Exception:  # noqa: BLE001 — lo stato si pubblica comunque
        return datetime.now(TZ).hour < 7


STATE_ORDER = ("running", "ready", "waiting", "scheduled", "stopped", "done")


def build(jobs: list[dict] | None = None, now: datetime | None = None) -> dict:
    procs = ps_lines()
    todo, gates = roadmap_items()
    now = now or datetime.now(timezone.utc)
    tun = tunnel_state()
    ctx = {"now": now, "night": night_now(), "tunnel": tun["up"]}
    jobs = load_jobs() if jobs is None else jobs
    by_id = {j["id"]: j for j in jobs}
    states = [job_state(j, procs, ctx, by_id) for j in jobs]
    states.sort(key=lambda x: (STATE_ORDER.index(x["state"]), x["next_run"] or "", x["finished"] and
                               -datetime.fromisoformat(x["finished"].replace("Z", "+00:00")).timestamp() or 0))
    summary = {s: sum(1 for x in states if x["state"] == s) for s in STATE_ORDER}
    horizon = _iso(now + timedelta(hours=24))
    upcoming = sorted(({"id": x["id"], "title": x["title"], "at": x["next_run"]} for x in states
                       if x["next_run"] and x["next_run"] <= horizon and x["cron"] not in ("*/5 * * * *", "*/10 * * * *")),
                      key=lambda u: u["at"])
    return {"generated": _iso(now), "refresh_s": 300, "jobs": states, "summary": summary, "upcoming": upcoming,
            "night": ctx["night"], "tunnel": tun, "backup": backup_state(),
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
