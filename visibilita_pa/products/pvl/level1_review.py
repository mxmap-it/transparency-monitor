"""PVL livello 1, revisione di un run (pvl-L1-0.4, pacchetto W1-3 del piano docs/MEASUREMENT-GOAL-2026-12.md).

    python -m visibilita_pa.products.pvl.level1_review reclass     --run 2026-11-pvl [--link-cig F --level0 P]
    python -m visibilita_pa.products.pvl.level1_review select      --run 2026-11-pvl --into 2026-12-recheck
    python -m visibilita_pa.products.pvl.level1_review compare     --run 2026-11-pvl --with 2026-12-recheck
    python -m visibilita_pa.products.pvl.level1_review http-source --run 2026-11-pvl [--with 2026-12-recheck] --out F
    python -m visibilita_pa.products.pvl.level1_review network-source --run 2026-11-pvl --with 2026-12-recheck [--out F]

- `reclass` (senza rete): applica a un export già fatto le regole della 0.4 sui link scritti male
  (`dedup.malformed`) e segna i `tool_error` da rimisurare nella forma del browser. Scrive solo le righe che cambiano
  o vanno rimisurate (`<run>/level1-reclass.csv`) e un riepilogo con i conteggi prima e dopo su tutto il run
  (`level1-reclass.summary.json`). L'export del run non si tocca.
- `select` (senza rete): la lista della seconda misura dal server (`<into>.input.csv`), un motivo per URL, in
  quest'ordine: tool_error da rimisurare, discordanze OONI senza verdetto da casa, TLS non valido su host oggi
  validi, campione della Difesa, esiti HTTP «indipendenti dall'origine» (seconda misura, non conferma).
- `compare` (senza rete): prima e seconda misura URL per URL (`<with>/second-pass.csv` e riepilogo).
- `http-source` (senza rete): gli URL con esito HTTP «indipendente dall'origine» ancora KO, per la controprova da
  casa (fonte `pvl-level1-http`, la aggiunge W1-1). Correzione del critico del piano (§5 A) e decisione di Fabio del
  1/12: un C2/C3 è «confermato» solo dopo la controprova da casa, l'unica eccezione scritta è il TLS; finché Fabio
  non decide D15 questi URL restano candidati, anche con la seconda misura dal server.
- `network-source` (senza rete): gli esiti di rete che la seconda misura conferma dal server con la regola dei 3
  giorni (timeout, DNS, connessione, 5xx, discordanze OONI; il TLS no, ha l'eccezione scritta), senza verdetto da
  casa, in una lista nel formato delle fonti della controprova. Per default fuori da `lavoro/residential/sources/`:
  la mette lì W1-1 quando l'ordine e il tetto notturno lo consentono (verifica di W1-3, 2/12).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from visibilita_pa.core.common import ROOT, now_utc  # noqa: E402
from visibilita_pa.products.pvl import level1 as l1  # noqa: E402
from visibilita_pa.products.pvl.dedup import INVALID, browser_form, malformed, normalise, tld_source  # noqa: E402

REVIEW_VERSION = l1.METHOD
# esiti HTTP che non dipendono dall'origine (piano §2, PVL-01: 24.155 URL a novembre) e risposte di accesso
# (fonte `pvl-level1-access` della controprova: WAF, CAPTCHA, pagina vuota, 401/403/429)
HTTP_OUTCOMES = ("http_not_found", "http_4xx", "login_required", "soft_404", "redirect_loop")
ACCESS_STATUSES = ("401", "403", "429")
DIFESA_HOSTS = ("www.esercito.difesa.it", "www.aeronautica.difesa.it", "www.marina.difesa.it", "www.difesa.it")
REASONS = ("tool_error_remeasure", "ooni_disagreement", "tls_host_now_ok", "difesa_sample", "http_second_pass",
           "http_not_reproduced")
SOURCE_HTTP = "pvl-level1-http"
RECLASS_FIELDS = ["url_id", "url", "host", "origin_id", "outcome_before", "characteristic_before",
                  "confirmation_before", "outcome", "characteristic", "malformed_kind", "violation_type", "rule",
                  "remeasure", "fetch_url", "detail", "method_version"]
INPUT_FIELDS = ["url_id", "url", "host", "reason", "outcome_before", "confirmation_before"]
SECOND_FIELDS = ["url_id", "url", "host", "reason", "first_outcome", "first_confirmation", "first_ts",
                 "second_outcome", "second_confirmation", "second_ts", "second_detail", "same_outcome", "stability",
                 "malformed_kind"]
SOURCE_FIELDS = ["source", "item_id", "url", "host", "server_outcome", "status", "first_confirmation", "first_ts",
                 "second_outcome", "second_ts", "run", "method_version"]


def work() -> Path:
    return l1.WORK


def rows(run: str):
    with open(work() / run / "level1.csv", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def is_http_ko(r: dict) -> bool:
    """Esito HTTP «indipendente dall'origine» (404, altri 4xx che non sono di accesso, login, soft-404, redirect)."""
    return r["outcome"] in HTTP_OUTCOMES and not (r["outcome"] == "http_4xx" and r.get("status") in ACCESS_STATUSES)


def _write_csv(path: Path, fields: list[str], items) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    n = 0
    with tmp.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for it in items:
            w.writerow(it)
            n += 1
    tmp.replace(path)
    return n


def _write_json(path: Path, data: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


# --- riclassificazione (senza rete) ---------------------------------------------------------------------

def reclass_row(r: dict) -> dict | None:
    """Riga di `level1-reclass.csv` per una riga dell'export, None se con la 0.4 nulla cambia e nulla va rimisurato.
    Le regole sono quelle di `level1.classify` (il difetto del link è una funzione pura dell'URL): link che il browser
    non può richiedere → invalid_url; indirizzi incollati nel percorso → invalid_url se la risposta era un errore
    HTTP, da rimisurare se era un tool_error; gli altri tool_error → da rimisurare nella forma del browser."""
    url, o = r["url"], r["outcome"]
    kind, hard = malformed(url)
    base = {"url_id": r["url_id"], "url": url, "host": r.get("host", ""), "origin_id": r.get("origin_id", ""),
            "outcome_before": o, "characteristic_before": r.get("characteristic", ""),
            "confirmation_before": r.get("confirmation", ""), "malformed_kind": kind, "method_version": l1.METHOD}
    bad = {"outcome": "invalid_url", "characteristic": "C2", "violation_type": l1.MALFORMED_VIOLATION, "remeasure": ""}
    if hard:
        return base | bad | {"rule": "malformed", "detail": f"link scritto male: {l1.MALFORMED_LABELS[kind]}"}
    page = browser_form(url)
    keep = {"outcome": o, "characteristic": r.get("characteristic", ""), "violation_type": "",
            "fetch_url": page if page != url else ""}
    if kind == "concatenated":
        if o in l1.CONCAT_FAILURES and r.get("status") != "403":
            return base | bad | {"rule": "concatenated_http_error",
                                 "detail": f"link scritto male: due indirizzi incollati; il server rispondeva: "
                                           f"{r.get('detail', '')}"}
        if o == "tool_error":
            return base | keep | {"rule": "concatenated_remeasure", "remeasure": "1", "detail": r.get("detail", "")}
        return None
    if o == "tool_error":
        why = "forma del browser diversa (spazi, controlli o barre rovesciate)" if page != url else "errore dello strumento"
        return base | keep | {"rule": "tool_error_remeasure", "remeasure": "1",
                              "detail": f"{why}: {r.get('detail', '')}"[:300]}
    return None


def mirror_counts(link_cig: Path, level0: Path) -> dict:
    """CIG con un link scritto male nell'universo del mirror (CIG `ok_has_link` del livello 0, come la deduplica):
    per sottotipo, distinguendo i link che `normalise` già rifiutava (i «2.981 CIG» della deduplica del 5/11)."""
    import duckdb
    d = duckdb.connect()
    d.execute("SET threads=2; SET memory_limit='4GB'; SET preserve_insertion_order=false")
    cur = d.execute(f"""SELECT trim(split_part(p.documenti_di_gara_link, ' | ', 1)) link, count(DISTINCT p.cig) cigs
        FROM read_csv('{link_cig}', header=true, all_varchar=true) p
        JOIN (SELECT cig FROM read_parquet('{level0}') WHERE outcome = 'ok_has_link') o USING (cig)
        WHERE coalesce(p.documenti_di_gara_link, '') <> '' GROUP BY 1""")
    by_kind, links, invalid_before = Counter(), Counter(), Counter()
    total, bad = 0, []
    while batch := cur.fetchmany(50_000):
        for link, cigs in batch:
            total += cigs
            kind, hard = malformed(link)
            if not hard:
                continue
            bad.append(link)
            by_kind[kind] += cigs
            links[kind] += 1
            if normalise(link).startswith(INVALID) or not normalise(link):
                invalid_before[kind] += cigs
    # un CIG con più link scritti male conta una volta sola (verifica di W1-3: 23.515 era la somma per link)
    d.execute("CREATE TEMP TABLE bad(link VARCHAR)")
    d.executemany("INSERT INTO bad VALUES (?)", [(x,) for x in bad])
    distinct = d.execute(f"""SELECT count(DISTINCT p.cig) FROM read_csv('{link_cig}', header=true, all_varchar=true) p
        JOIN (SELECT cig FROM read_parquet('{level0}') WHERE outcome = 'ok_has_link') o USING (cig)
        WHERE trim(split_part(p.documenti_di_gara_link, ' | ', 1)) IN (SELECT link FROM bad)""").fetchone()[0]
    return {"universe": "CIG ok_has_link del livello 0 (come la deduplica del 5/11)", "cigs_with_link": total,
            "cigs_malformed": sum(by_kind.values()), "cigs_malformed_distinct": distinct,
            "cigs_counting": "cigs_malformed e cigs_by_kind sommano i CIG per link; cigs_malformed_distinct conta "
                             "ogni CIG una volta",
            "links_malformed": sum(links.values()),
            "cigs_by_kind": dict(by_kind.most_common()), "links_by_kind": dict(links.most_common()),
            "cigs_already_invalid_for_normalise": sum(invalid_before.values()),
            "note": "i link scritti male che una regola d'inferenza per modello non avrebbe misurato sono comunque "
                    "classificati: è una funzione dell'URL",
            "sources": {"link_cig": str(link_cig), "level0": str(level0), "level0_sha256": sha256_file(level0)}}


def cmd_reclass(a) -> int:
    src = work() / a.run / "level1.csv"
    out = Path(a.out) if a.out else work() / a.run / "level1-reclass.csv"
    before, after, rules, kinds = Counter(), Counter(), Counter(), Counter()
    soft_kept = Counter()

    def gen():
        for r in rows(a.run):
            before[r["outcome"]] += 1
            x = reclass_row(r)
            after[x["outcome"] if x else r["outcome"]] += 1
            if x is None:
                if malformed(r["url"])[0] == "concatenated":
                    soft_kept[r["outcome"]] += 1
                continue
            rules[x["rule"]] += 1
            if x["outcome"] == "invalid_url":
                kinds[x["malformed_kind"]] += 1
            yield x
    n = _write_csv(out, RECLASS_FIELDS, gen())
    summary = {"schema": "visibilita-pa.pvl.level1-reclass/0.1", "run": a.run, "method_version": l1.METHOD,
               "generated": now_utc(), "input": {"path": str(src.relative_to(ROOT)) if src.is_relative_to(ROOT) else str(src),
                                                 "sha256": sha256_file(src), "rows": sum(before.values())},
               "rows_written": n, "by_rule": dict(rules.most_common()),
               "invalid_url_by_kind": dict(kinds.most_common()),
               "outcomes_before": dict(before.most_common()), "outcomes_after": dict(after.most_common()),
               "invalid_url": {"before": before["invalid_url"], "after": after["invalid_url"],
                               "added": after["invalid_url"] - before["invalid_url"]},
               "tool_error": {"before": before["tool_error"], "after_before_remeasure": after["tool_error"]},
               "concatenated_kept_with_signal": dict(soft_kept.most_common()),
               "violation_type": l1.MALFORMED_VIOLATION + " (proposta, D4 da ratificare)",
               "tlds": tld_source()}
    if a.link_cig:
        summary["mirror"] = mirror_counts(Path(a.link_cig), Path(a.level0))
    _write_json(out.with_name(out.stem + ".summary.json"), summary)
    print(json.dumps({k: summary[k] for k in ("rows_written", "by_rule", "invalid_url", "tool_error",
                                               "invalid_url_by_kind")}, ensure_ascii=False))
    return 0


# --- lista della seconda misura (senza rete) ----------------------------------------------------------

def home_verdicts(path: Path) -> dict[str, str]:
    """{url_id: verdetto} della controprova per le fonti PVL (sola lettura; DB in WAL: va letto come mxmap.it)."""
    if not path or not Path(path).exists():
        return {}
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return {i: v or "" for i, v in c.execute("SELECT item_id, verdict FROM results WHERE source LIKE 'pvl-level1%'")}
    finally:
        c.close()


def tls_ok_hosts(path: Path) -> set[str]:
    """Host che la ridiagnosi TLS del 1/12 (tools/tls_recheck.py) trova oggi validi (`tls_ok`)."""
    if not path or not Path(path).exists():
        return set()
    with open(path, encoding="utf-8") as f:
        return {r["host"] for r in csv.DictReader(f) if r["subtype"] == "tls_ok"}


def pick_difesa(cands: dict[str, list[str]], n: int, seed: str) -> set[str]:
    """Campione deterministico di `n` URL KO della Difesa: per host, sha256(url_id + seme) crescente, a turno."""
    queues = {h: sorted(u, key=lambda x: hashlib.sha256((x + seed).encode()).hexdigest()) for h, u in cands.items()}
    out: set[str] = set()
    while len(out) < n and any(queues.values()):
        for h in sorted(queues):
            if queues[h] and len(out) < n:
                out.add(queues[h].pop(0))
    return out


def select(run: str, verdicts: dict[str, str], tls_ok: set[str], difesa_n: int, seed: str) -> list[dict]:
    """URL della seconda misura, un motivo ciascuno (ordine di `REASONS`)."""
    chosen: dict[str, dict] = {}
    difesa: dict[str, list[str]] = defaultdict(list)
    later: dict[str, list[dict]] = defaultdict(list)
    for r in rows(run):
        uid, o, conf = r["url_id"], r["outcome"], r.get("confirmation", "")
        item = {"url_id": uid, "url": r["url"], "host": r.get("host", ""), "outcome_before": o,
                "confirmation_before": conf}
        x = reclass_row(r)
        if x and x["outcome"] == "invalid_url":
            continue  # scritto male: classificato senza rete
        if x and x["remeasure"]:
            chosen[uid] = item | {"reason": "tool_error_remeasure"}
        elif o == "network_disagreement" and uid not in verdicts:
            chosen[uid] = item | {"reason": "ooni_disagreement"}
        elif o == "tls_invalid" and r.get("host") in tls_ok:
            chosen[uid] = item | {"reason": "tls_host_now_ok"}
        elif r.get("host") in DIFESA_HOSTS and o != "ok_reachable":
            difesa[r["host"]].append(uid)
            later[uid].append(item | {"reason": "difesa_sample"})
        elif is_http_ko(r):
            reason = "http_not_reproduced" if conf.startswith("not_reproduced") else "http_second_pass"
            chosen[uid] = item | {"reason": reason}
    for uid in pick_difesa(difesa, difesa_n, seed):
        chosen[uid] = later[uid][0]
    order = {x: i for i, x in enumerate(REASONS)}
    return sorted(chosen.values(), key=lambda it: (order[it["reason"]], it["host"], it["url_id"]))


def cmd_select(a) -> int:
    out = work() / f"{a.into}.input.csv"
    items = select(a.run, home_verdicts(Path(a.countercheck)), tls_ok_hosts(Path(a.tls_diagnosis)), a.difesa, a.seed)
    _write_csv(out, INPUT_FIELDS, items)
    by_reason = Counter(it["reason"] for it in items)
    manifest = {"run": a.into, "from_run": a.run, "method_version": l1.METHOD, "created": now_utc(),
                "input": str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out),
                "input_sha256": sha256_file(out), "urls": len(items), "by_reason": dict(by_reason),
                "hosts": len({it["host"] for it in items}), "difesa_seed": a.seed,
                "sources": {"level1": str(work() / a.run / "level1.csv"), "countercheck": a.countercheck,
                            "tls_diagnosis": a.tls_diagnosis},
                "client": "come la prima misura: curl, UA del browser (core.common.UA_BROWSER), origine server, "
                          "OONI sugli esiti non diretti",
                "note": "seconda misura dal server in un giorno diverso: dato e stabilità C4, mai conferma di un C2/C3 "
                        "HTTP (decisione del 1/12, correzione del critico §5 A, D15)"}
    _write_json(work() / f"{a.into}.manifest.json", manifest)
    print(json.dumps({"urls": len(items), "by_reason": dict(by_reason), "hosts": manifest["hosts"]}))
    return 0


# --- confronto fra prima e seconda misura -------------------------------------------------------------

def second_rows(run: str) -> dict[str, dict]:
    p = work() / run / "level1.csv"
    if not p.exists():
        return {}
    with open(p, encoding="utf-8", newline="") as f:
        return {r["url_id"]: r for r in csv.DictReader(f) if r.get("origin_id", "server") == "server"}


def reasons_of(run: str) -> dict[str, str]:
    """{url_id: motivo} dalla tabella `urls` del run (sola lettura): vale qualunque sia la lista d'ingresso."""
    p = work() / f"{run}.sqlite"
    if not p.exists():
        return {}
    c = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    try:
        return dict(c.execute("SELECT url_id, reason FROM urls"))
    finally:
        c.close()


def cmd_compare(a) -> int:
    second, reasons = second_rows(a.with_run), reasons_of(a.with_run)
    stats: dict[str, Counter] = defaultdict(Counter)
    trans: Counter = Counter()

    def gen():
        for r in rows(a.run):
            uid = r["url_id"]
            if uid not in reasons:
                continue
            s = second.get(uid)
            reason = reasons[uid]
            stats[reason]["urls"] += 1
            if not s:
                stats[reason]["not_measured"] += 1
                yield {"url_id": uid, "url": r["url"], "host": r.get("host", ""), "reason": reason,
                       "first_outcome": r["outcome"], "first_confirmation": r.get("confirmation", ""),
                       "first_ts": r.get("ts", ""), "same_outcome": "not_measured"}
                continue
            same = "yes" if s["outcome"] == r["outcome"] else "no"
            stats[reason]["measured"] += 1
            stats[reason]["same" if same == "yes" else "changed"] += 1
            stats[reason][f"now:{s['outcome']}"] += 1
            if same == "no":
                trans[f"{r['outcome']}->{s['outcome']}"] += 1
            yield {"url_id": uid, "url": r["url"], "host": r.get("host", ""), "reason": reason,
                   "first_outcome": r["outcome"], "first_confirmation": r.get("confirmation", ""),
                   "first_ts": r.get("ts", ""), "second_outcome": s["outcome"],
                   "second_confirmation": s.get("confirmation", ""), "second_ts": s.get("ts", ""),
                   "second_detail": s.get("detail", ""), "same_outcome": same, "stability": s.get("stability", ""),
                   "malformed_kind": s.get("malformed_kind", "")}
    dest = work() / a.with_run / "second-pass.csv"
    n = _write_csv(dest, SECOND_FIELDS, gen())
    by_reason = {}
    for reason, c in stats.items():
        measured = c["measured"]
        by_reason[reason] = {"urls": c["urls"], "measured": measured,
                             "measured_pct": round(100 * measured / c["urls"], 1) if c["urls"] else 0.0,
                             "same": c["same"], "changed": c["changed"],
                             "now": {k[4:]: v for k, v in c.most_common() if k.startswith("now:")}}
    summary = {"schema": "visibilita-pa.pvl.level1-second-pass/0.1", "first_run": a.run, "second_run": a.with_run,
               "method_version": l1.METHOD, "generated": now_utc(), "rows": n, "by_reason": by_reason,
               "transitions": dict(trans.most_common(40)),
               "note": "per gli esiti HTTP la seconda misura dal server non è una conferma (D15): restano candidati "
                       "fino alla controprova da casa; il TLS segue la regola dei 3 giorni del nuovo run"}
    _write_json(dest.with_name("second-pass.summary.json"), summary)
    print(json.dumps({"rows": n, "by_reason": {k: {x: v[x] for x in ("urls", "measured", "measured_pct", "same",
                                                                      "changed")} for k, v in by_reason.items()}}))
    return 0


# --- lista per la controprova da casa -----------------------------------------------------------------

def served(r: dict) -> bool:
    """Il server ha avuto una pagina (2xx/3xx: login servito con 200, soft-404, redirect senza fine). La controprova
    giudica «accettata» proprio una pagina servita, quindi per questi URL non distingue la casa dal server: vanno a
    parte, con un confronto del contenuto (W1-1, D15), e non nella fonte (escalation su tutto l'host)."""
    return (r.get("status") or "")[:1] in ("2", "3")


def http_source(run: str, with_run: str = "", source: str = SOURCE_HTTP) -> tuple[list[dict], list[dict], Counter]:
    """(righe della fonte, righe servite tenute a parte, conteggi). Esiti HTTP «indipendenti dall'origine» di `run`
    (anche i `not_reproduced` con un esito finale HTTP KO), senza i link scritti male; con la seconda misura, solo
    quelli ancora KO dal server (un URL di nuovo raggiungibile non va a casa)."""
    second = second_rows(with_run) if with_run else {}
    out, kept, stats = [], [], Counter()
    for r in rows(run):
        if not is_http_ko(r):
            continue
        x = reclass_row(r)
        if x and x["outcome"] == "invalid_url":
            stats["malformed"] += 1
            continue
        s = second.get(r["url_id"])
        if s and s["outcome"] == "ok_reachable":
            stats["ok_on_second_pass"] += 1
            continue
        item = {"source": source, "item_id": r["url_id"], "url": r["url"], "host": r.get("host", ""),
                "server_outcome": r["outcome"], "status": r.get("status", ""),
                "first_confirmation": r.get("confirmation", ""), "first_ts": r.get("ts", ""),
                "second_outcome": (s or {}).get("outcome", ""), "second_ts": (s or {}).get("ts", ""),
                "run": run, "method_version": l1.METHOD}
        if served(r):
            stats["served_kept_apart"] += 1
            kept.append(item)
        else:
            stats["listed"] += 1
            out.append(item)
    key = lambda x: (x["host"], x["item_id"])  # noqa: E731
    return sorted(out, key=key), sorted(kept, key=key), stats


def cmd_http_source(a) -> int:
    out = Path(a.out)
    items, kept, stats = http_source(a.run, a.with_run, out.stem)
    _write_csv(out, SOURCE_FIELDS, items)
    apart = Path(a.served_out) if a.served_out else work() / a.run / f"{out.stem}-served.csv"
    _write_csv(apart, SOURCE_FIELDS, kept)
    meta = {"source": out.stem, "run": a.run, "second_run": a.with_run, "method_version": l1.METHOD,
            "generated": now_utc(), "urls": len(items), "hosts": len({i["host"] for i in items}),
            "by_outcome": dict(Counter(i["server_outcome"] for i in items).most_common()), "excluded": dict(stats),
            "sha256": sha256_file(out),
            "served_kept_apart": {"path": str(apart), "urls": len(kept), "hosts": len({i["host"] for i in kept}),
                                  "why": "risposta 2xx/3xx dal server (login servito con 200, soft-404, redirect): "
                                         "la controprova la giudica «accettata» e passerebbe a tutto l'host; serve "
                                         "un confronto del contenuto (W1-1, D15)"},
            "rule": "C2/C3 confermato solo dopo la controprova da casa (Fabio, 1/12; critico del piano §5 A; D15): "
                    "questi URL sono candidati finché la controprova non li vede KO anche da casa",
            "consumer": "tools/residential/countercheck.py (0.2): ogni CSV di lavoro/residential/sources è una fonte "
                        "col nome del file; campione di 2 URL per host"}
    _write_json(out.with_name(out.stem + ".meta.json"), meta)
    print(json.dumps({k: meta[k] for k in ("urls", "hosts", "by_outcome", "excluded")}))
    return 0


NETWORK_EXCLUDED = ("tls_invalid",)  # TLS: confermato dal server per l'eccezione scritta (decisione del 1/12)


def network_source(run: str, with_run: str, verdicts: dict[str, str], source: str) -> tuple[list[dict], Counter]:
    """(righe della fonte, conteggi). URL di `with_run` con un esito di rete confermato dal server (regola dei 3
    giorni) e senza verdetto da casa per le fonti PVL; `first_*` dalla prima misura di `run`."""
    first = {r["url_id"]: r for r in rows(run)} if (work() / run / "level1.csv").exists() else {}
    out, stats = [], Counter()
    for uid, s in second_rows(with_run).items():
        if s["outcome"] not in l1.NETWORK_OUTCOMES or s["outcome"] in NETWORK_EXCLUDED:
            continue
        if (s.get("confirmation") or "").split(" (")[0] != "confirmed":
            stats["not_confirmed"] += 1
            continue
        if verdicts.get(uid):
            stats["home_verdict"] += 1
            continue
        f = first.get(uid, {})
        stats["listed"] += 1
        out.append({"source": source, "item_id": uid, "url": s["url"], "host": s.get("host", ""),
                    "server_outcome": s["outcome"], "status": s.get("status", ""),
                    "first_confirmation": f.get("confirmation", ""), "first_ts": f.get("ts", ""),
                    "second_outcome": s["outcome"], "second_ts": s.get("ts", ""), "run": with_run,
                    "method_version": l1.METHOD})
    return sorted(out, key=lambda x: (x["host"], x["item_id"])), stats


def cmd_network_source(a) -> int:
    out = Path(a.out) if a.out else work() / a.with_run / f"pvl-level1-network-{a.with_run}.csv"
    items, stats = network_source(a.run, a.with_run, home_verdicts(Path(a.countercheck)), out.stem)
    _write_csv(out, SOURCE_FIELDS, items)
    meta = {"source": out.stem, "run": a.run, "second_run": a.with_run, "method_version": l1.METHOD,
            "generated": now_utc(), "urls": len(items), "hosts": len({i["host"] for i in items}),
            "by_outcome": dict(Counter(i["server_outcome"] for i in items).most_common()), "excluded": dict(stats),
            "sha256": sha256_file(out),
            "rule": "esiti di rete confermati dal server (3 giorni) senza verdetto da casa: per la controprova, che "
                    "decide se il blocco è dell'origine; il TLS resta fuori (eccezione scritta)",
            "consumer": "W1-1: copiare (come .csv.part e rename) in lavoro/residential/sources/ quando ordine e tetto "
                        "notturno lo consentono; finché resta qui la controprova non la legge"}
    _write_json(out.with_name(out.stem + ".meta.json"), meta)
    print(json.dumps({k: meta[k] for k in ("urls", "hosts", "by_outcome", "excluded")}))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("reclass")
    s.add_argument("--run", required=True)
    s.add_argument("--out", default="")
    s.add_argument("--link-cig", default="", help="link_cig.csv del mirror: aggiunge i CIG con link scritto male")
    s.add_argument("--level0", default=str(ROOT / "lavoro" / "pvl-level0" / "cig_level0.parquet"))
    s = sub.add_parser("select")
    s.add_argument("--run", required=True)
    s.add_argument("--into", required=True)
    s.add_argument("--countercheck", default=str(ROOT / "lavoro" / "residential" / "countercheck-2026-11.sqlite"))
    s.add_argument("--tls-diagnosis", default=str(ROOT / "lavoro" / "tls-diagnosis-2026-12-01.csv"))
    s.add_argument("--difesa", type=int, default=50)
    s.add_argument("--seed", default="w1-3-2026-12")
    s = sub.add_parser("compare")
    s.add_argument("--run", required=True)
    s.add_argument("--with", dest="with_run", required=True)
    s = sub.add_parser("http-source")
    s.add_argument("--run", required=True)
    s.add_argument("--with", dest="with_run", default="")
    s.add_argument("--out", required=True)
    s.add_argument("--served-out", default="", help="URL con risposta 2xx/3xx, tenuti fuori dalla fonte")
    s = sub.add_parser("network-source")
    s.add_argument("--run", required=True)
    s.add_argument("--with", dest="with_run", required=True)
    s.add_argument("--out", default="", help="default <with>/pvl-level1-network-<with>.csv, fuori da sources/")
    s.add_argument("--countercheck", default=str(ROOT / "lavoro" / "residential" / "countercheck-2026-11.sqlite"))
    a = ap.parse_args(argv)
    return {"reclass": cmd_reclass, "select": cmd_select, "compare": cmd_compare,
            "http-source": cmd_http_source, "network-source": cmd_network_source}[a.command](a)


if __name__ == "__main__":
    sys.exit(main())
