"""Verifica della lista nera prima di ogni giro (W1-0, OPS-21; versione ops-pace-0.2).

    .venv/bin/python tools/ops/blacklist_check.py plan  [--canary 12] [--blocked 8]     # nessuna rete: il campione
    .venv/bin/python tools/ops/blacklist_check.py run   [--home auto|skip|require] [--wait 0]
    .venv/bin/python tools/ops/blacklist_check.py show                                   # ultimo esito

Domanda: l'IP del server è finito (di nuovo) in una lista nera? Si guarda un campione fisso di host «sensibili» presi
dalla controprova residenziale (`lavoro/residential/countercheck-2026-11.sqlite`, sola lettura):
- `canary`: host `recovered`, cioè respinti dal server a novembre ma poi accettati di nuovo dal server. Se ora il
  server è respinto e casa passa, è un blocco nuovo dell'IP del server: **allarme** (rc 1), il giro aspetta.
- `blocked`: host `datacenter_blocked`. Dicono se un blocco noto è ancora lì o è cessato (informazione).
- `control`: due siti che rispondono a chiunque. Se il server non li raggiunge, la verifica non dice nulla (rc 2).

Regole: stesso client e UA delle misure (bot dichiarato, `clients.attempt("bot")`), Pacer condiviso (≥ 5 s per IP
qualunque sia l'origine), una richiesta per host dal server; da casa solo gli host respinti dal server, con uno slot
di core/tunnel.py e nella finestra 00:00-07:00 (fuori finestra o senza slot la parte da casa si salta e si scrive
perché). La finestra si guarda prima di **ogni** richiesta da casa, non solo alla presa dello slot: alle 07:00 la parte
da casa si ferma (`window_closed`), e si ferma anche se un lavoro più importante aspetta lo slot (`yielded`) o se il
tunnel cade (`tunnel_lost`); lo slot si libera subito. Al massimo circa 40 richieste per verifica. L'IP di casa non si scrive. Campione deterministico
(sha256 dell'host), uguale da una verifica all'altra finché la controprova non cambia.
Esito: `lavoro/blacklist/check-<UTC>.json` e `lavoro/blacklist/latest.json`.
Codici d'uscita: 0 nessun blocco nuovo; 1 allarme; 2 controlli falliti o campione vuoto; 3 casa richiesta
(`--home require`) ma non disponibile.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

METHOD = "ops-pace-0.4"  # 0.4: solo il tetto per notte del tunnel (D8 g1); 0.3: slot (W1-1); verifica invariata
JOB = "blacklist-check"
COUNTERCHECK_DB = ROOT / "lavoro" / "residential" / "countercheck-2026-11.sqlite"
OUT_DIR = ROOT / "lavoro" / "blacklist"
CONTROLS = ("https://www.google.com/generate_204", "https://www.wikipedia.org/")
N_CANARY, N_BLOCKED = 12, 8
CANARY_KO_SHARE = 0.5  # senza la parte da casa: allarme se almeno metà dei canary è respinta dal server


class HomeStopped(Exception):
    """La parte da casa si ferma qui: `reason` finisce in `home.reason` dell'esito."""
    reason = "home_stopped"


class TunnelLost(HomeStopped):
    reason = "tunnel_lost"


class WindowClosed(HomeStopped):
    reason = "window_closed"


class Yielded(HomeStopped):
    reason = "yielded"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def _host(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def candidates(db: Path = COUNTERCHECK_DB) -> list[dict]:
    """Righe della controprova utili al campione: (verdict, host, url, item_id). Sola lettura."""
    if not db.exists():
        return []
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=30)
    try:
        rows = c.execute("SELECT verdict, host, url, item_id FROM results WHERE (verdict = 'recovered' AND "
                         "server_now_accepted = 1) OR (verdict = 'datacenter_blocked' AND server_now_accepted = 0)")
        return [dict(zip(("verdict", "host", "url", "item_id"), r)) for r in rows]
    finally:
        c.close()


PAGE_EXT = ("", ".html", ".htm", ".php", ".asp", ".aspx", ".jsp", ".do", ".action", ".xhtml", ".shtml", ".cfm")


def is_page(url: str) -> bool:
    """Solo pagine, mai documenti (zip, pdf, p7m...): curl scarica il corpo intero, anche dalla linea di casa."""
    try:
        last = (urlsplit(url).path or "/").rsplit("/", 1)[-1].lower()
    except ValueError:
        return False
    return ("." + last.rsplit(".", 1)[-1] if "." in last else "") in PAGE_EXT


def build_sample(rows: list[dict], n_canary: int = N_CANARY, n_blocked: int = N_BLOCKED,
                 controls: tuple[str, ...] = CONTROLS) -> list[dict]:
    """Campione deterministico: per gruppo, gli host col sha256 più piccolo; per host, la pagina col sha256 più
    piccolo (i documenti non entrano). Un host sta in un solo gruppo (canary prima)."""
    by_group: dict[str, dict[str, dict]] = {"canary": {}, "blocked": {}}
    for r in rows:
        g = "canary" if r["verdict"] == "recovered" else "blocked"
        host = (r.get("host") or _host(r["url"])).lower()
        if not host or not is_page(r["url"]):
            continue
        cur = by_group[g].get(host)
        if cur is None or _h(r["item_id"]) < _h(cur["item_id"]):
            by_group[g][host] = {**r, "host": host}
    out, seen = [], set()
    for g, n in (("canary", n_canary), ("blocked", n_blocked)):
        for host in sorted(by_group[g], key=_h):
            if len([x for x in out if x["group"] == g]) >= n:
                break
            if host in seen:
                continue
            seen.add(host)
            r = by_group[g][host]
            out.append({"group": g, "host": host, "url": r["url"], "baseline": r["verdict"]})
    out += [{"group": "control", "host": _host(u), "url": u, "baseline": "control"} for u in controls]
    return out


def _brief(a: dict | None) -> dict | None:
    if a is None:
        return None
    return {"accepted": bool(a.get("accepted")), "kind": a.get("kind"), "status": a.get("status"),
            "error": (a.get("errore") or "")[:200]}


def verdict(group: str, server: dict, home: dict | None) -> str:
    if server["accepted"]:
        return "server_ok"
    if group == "control":
        return "control_failed"
    if home is None:
        return "server_ko_home_unmeasured"
    return "server_blocked" if home["accepted"] else "blocked_everywhere"


def run_check(sample: list[dict], fetch_server, fetch_home=None, home_reason: str = "") -> dict:
    """fetch_server(url) / fetch_home(url) -> tentativo normalizzato (`clients.attempt`). fetch_home None = niente
    casa (home_reason dice perché); se solleva HomeStopped (tunnel perso, finestra chiusa, slot ceduto) la parte da
    casa si ferma e il motivo si scrive."""
    rows = []
    for s in sample:
        srv = _brief(fetch_server(s["url"]))
        home = None
        if not srv["accepted"] and s["group"] != "control" and fetch_home is not None:
            try:
                home = _brief(fetch_home(s["url"]))
            except HomeStopped as exc:
                fetch_home, home_reason = None, exc.reason
        rows.append({**s, "server": srv, "home": home, "verdict": verdict(s["group"], srv, home), "ts": now()})
    return {"rows": rows, "home_reason": home_reason}


def summarize(rows: list[dict], previous: dict | None = None) -> dict:
    by = Counter((r["group"], r["verdict"]) for r in rows)
    canary = [r for r in rows if r["group"] == "canary"]
    controls = [r for r in rows if r["group"] == "control"]
    new_blocks = [r["host"] for r in canary if r["verdict"] == "server_blocked"]
    canary_ko = [r["host"] for r in canary if not r["server"]["accepted"]]
    unmeasured = [r for r in canary if r["verdict"] == "server_ko_home_unmeasured"]
    alarm = bool(new_blocks) or (bool(canary) and len(unmeasured) >= CANARY_KO_SHARE * len(canary))
    prev = {r["host"]: r["verdict"] for r in (previous or {}).get("rows", [])}
    changes = [{"host": r["host"], "group": r["group"], "before": prev[r["host"]], "now": r["verdict"]}
               for r in rows if r["host"] in prev and prev[r["host"]] != r["verdict"]]
    return {"counts": {f"{g}:{v}": n for (g, v), n in sorted(by.items())},
            "controls_ok": bool(controls) and all(r["server"]["accepted"] for r in controls),
            "canary": len(canary), "canary_server_ko": canary_ko, "new_blocks": new_blocks,
            "lifted_blocks": [r["host"] for r in rows if r["group"] == "blocked" and r["verdict"] == "server_ok"],
            "alarm": alarm, "changes": changes}


def home_summary(res: dict, origin=None) -> dict:
    """Parte da casa dell'esito: disponibile solo se ha girato fino in fondo (nessun motivo di stop)."""
    return {"available": origin is not None and not res["home_reason"], "reason": res["home_reason"],
            "measured": sum(1 for r in res["rows"] if r.get("home") is not None),
            "origin_id": origin.id if origin is not None else ""}


def exit_code(result: dict, home_required: bool = False) -> int:
    s = result["summary"]
    if not result["rows"] or not s["controls_ok"]:
        return 2
    if home_required and not result["home"]["available"]:
        return 3
    return 1 if s["alarm"] else 0


def write_result(result: dict, out_dir: Path = OUT_DIR) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / f"check-{result['ts'].replace('-', '').replace(':', '')}.json"
    text = json.dumps(result, ensure_ascii=False, indent=1)
    p.write_text(text, encoding="utf-8")
    tmp = out_dir / f".latest.{os.getpid()}.json"
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, out_dir / "latest.json")
    return p


def load_previous(out_dir: Path = OUT_DIR) -> dict | None:
    try:
        return json.loads((out_dir / "latest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def cmd_plan(a) -> int:
    sample = build_sample(candidates(), a.canary, a.blocked)
    print(json.dumps({"method_version": METHOD, "sample_sha256": _h(json.dumps(sample, sort_keys=True)),
                      "size": Counter(s["group"] for s in sample), "sample": sample}, ensure_ascii=False, indent=1))
    return 0 if sample else 2


def home_fetcher(slot, origin, pacer, attempt, tunnel_up):
    """fetch_home per run_check: prima di ogni richiesta da casa controlla lo slot (finestra 00-07, priorità); dopo un
    errore di rete controlla il tunnel. Se si ferma, libera subito lo slot e solleva HomeStopped."""
    def fetch_home(url):
        if slot.expired():
            slot.release()
            raise WindowClosed(url)
        if slot.should_yield() or not slot.consume(1):  # ops-pace-0.4: un URL del tetto della notte (g1)
            slot.release()
            raise Yielded(url)
        with pacer(_host(url)):
            r = attempt("bot", url, origin=origin)
        if r["kind"] == "network" and not tunnel_up():
            slot.release()
            raise TunnelLost(url)
        return r
    return fetch_home


def cmd_run(a) -> int:
    from visibilita_pa.core import clients, origins, tunnel
    from visibilita_pa.core.pacing import Pacer
    sample = build_sample(candidates(), a.canary, a.blocked)
    pacer = Pacer(job=JOB)

    def fetch_server(url):
        with pacer(_host(url)):
            return clients.attempt("bot", url)

    slot, origin, fetch_home, home_reason = None, None, None, ""
    if a.home == "skip":
        home_reason = "skipped"
    else:
        slot = tunnel.acquire_slot(JOB, wait=a.wait)
        if slot is None:
            home_reason = "out_of_window" if not tunnel.in_night_window() else "no_slot"
        elif not tunnel.tunnel_up():
            slot.release()
            slot, home_reason = None, "tunnel_down"
        else:
            origin = origins.residential()
            fetch_home = home_fetcher(slot, origin, pacer, clients.attempt, tunnel.tunnel_up)
    try:
        res = run_check(sample, fetch_server, fetch_home, home_reason)
    finally:
        if slot is not None:
            slot.release()
    result = {"method_version": METHOD, "ts": now(), "job": JOB,
              "sample_sha256": _h(json.dumps(sample, sort_keys=True)),
              "home": home_summary(res, origin if fetch_home is not None else None),
              "rows": res["rows"]}
    result["summary"] = summarize(res["rows"], load_previous())
    p = write_result(result)
    rc = exit_code(result, a.home == "require")
    s = result["summary"]
    print(f"{now()} blacklist_check: {p} rc={rc} alarm={s['alarm']} new_blocks={len(s['new_blocks'])} "
          f"controls_ok={s['controls_ok']} home={result['home']}", flush=True)
    return rc


def cmd_show(a) -> int:
    prev = load_previous()
    if prev is None:
        print("nessuna verifica registrata")
        return 2
    print(json.dumps({k: prev.get(k) for k in ("method_version", "ts", "home", "summary")}, ensure_ascii=False,
                     indent=1))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verifica della lista nera dell'IP del server (prima di ogni giro)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, f in (("plan", cmd_plan), ("run", cmd_run), ("show", cmd_show)):
        s = sub.add_parser(name)
        s.add_argument("--canary", type=int, default=N_CANARY)
        s.add_argument("--blocked", type=int, default=N_BLOCKED)
        s.set_defaults(f=f)
        if name == "run":
            s.add_argument("--home", choices=("auto", "skip", "require"), default="auto",
                           help="parte da casa: auto = se c'è uno slot in finestra")
            s.add_argument("--wait", type=float, default=0.0, help="secondi di attesa per uno slot del tunnel")
    a = ap.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
