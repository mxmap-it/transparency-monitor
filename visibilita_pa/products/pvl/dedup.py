"""PVL level 1 sizing: deduplicate the documenti_di_gara_link of the CIGs that have one (ROADMAP R3.1). No network.

Two levels of deduplication, both deterministic:
  url_id     sha256 of the normalised URL (lowercase scheme and host, no default port, no fragment, no "www."
             difference kept: www is a different host for DNS/TLS)
  url_model  the URL with variable parts replaced: runs of digits -> {n}, long hex/uuid tokens -> {id},
             query values -> {v} (query keys kept and sorted). One model = one platform template:
             measuring a few URLs per model tells how the whole model behaves (ANALISI A8)

Input:  cig_level0.parquet (products/pvl/level0.py) joined with link_cig.csv for the link itself.
Output: --out/summary.json, hosts.csv (by host), models.csv (by model, with 3 example URLs).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit, urlunsplit

RX_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
RX_HEX = re.compile(r"\b[0-9a-fA-F]{16,}\b")
RX_NUM = re.compile(r"\d+")
INVALID = "invalid:"


def normalise(url: str) -> str:
    u = (url or "").strip().split(" | ")[0].strip()
    if not u:
        return ""
    if "://" not in u:
        u = "http://" + u
    try:
        p = urlsplit(u)
        host = (p.hostname or "").lower()
        port = p.port
    except ValueError:  # e.g. "https://www.x.it:asst-rhodense.it/": an invalid URL is a finding (C2), not noise
        return INVALID + u
    if not host:
        return INVALID + u
    netloc = host if port in (None, 80 if p.scheme.lower() == "http" else 443) else f"{host}:{port}"
    return urlunsplit((p.scheme.lower(), netloc, p.path or "/", p.query, ""))


def url_id(url: str) -> str:
    return hashlib.sha256(normalise(url).encode("utf-8")).hexdigest()


def url_model(url: str) -> str:
    n = normalise(url)
    if not n:
        return ""
    if n.startswith(INVALID):
        return "invalid-url"
    p = urlsplit(n)
    path = RX_NUM.sub("{n}", RX_HEX.sub("{id}", RX_UUID.sub("{id}", p.path)))
    q = "&".join(f"{k}={{v}}" for k in sorted({k for k, _ in parse_qsl(p.query, keep_blank_values=True)}))
    return urlunsplit((p.scheme, p.netloc, path, q, ""))


def run(level0: Path, pvl: Path, out: Path, threads: int = 2, memory: str = "4GB") -> dict:
    import duckdb

    out.mkdir(parents=True, exist_ok=True)
    c = duckdb.connect()
    c.execute(f"SET memory_limit='{memory}'; SET threads={threads}; SET preserve_insertion_order=false; "
              f"SET temp_directory='{out / 'tmp'}'")
    c.execute(f"""CREATE TABLE links AS
      SELECT p.cig, any_value(trim(split_part(p.documenti_di_gara_link, ' | ', 1))) link
      FROM read_csv('{pvl}', header=true, all_varchar=true) p
      JOIN (SELECT cig FROM '{level0}' WHERE outcome = 'ok_has_link') o USING (cig)
      WHERE coalesce(p.documenti_di_gara_link, '') <> '' GROUP BY p.cig""")
    # normalise/url_model in Python (the tested functions), in batches, through a temporary CSV:
    # DuckDB Python UDFs would need numpy, not worth a dependency
    import csv
    tmpcsv = out / "tmp" / "normalised.csv"
    tmpcsv.parent.mkdir(parents=True, exist_ok=True)
    cur = c.execute("SELECT link, count(*) cigs FROM links GROUP BY link")
    with tmpcsv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["url", "model", "host", "cigs"])
        while rows := cur.fetchmany(50_000):
            for link, n in rows:
                u = normalise(link)
                valid = bool(u) and not u.startswith(INVALID)
                w.writerow([u, url_model(u), (urlsplit(u).hostname or "") if valid else "", n])
    c.execute(f"""CREATE TABLE d AS SELECT url, any_value(model) model, any_value(host) host, sum(cigs::BIGINT) cigs
      FROM read_csv('{tmpcsv}', header=true, all_varchar=true) GROUP BY url""")
    tmpcsv.unlink()
    tot = c.execute("""SELECT (SELECT count(*) FROM links), count(*), count(DISTINCT model), count(DISTINCT host)
                       FROM d WHERE url <> ''""").fetchone()
    c.execute(f"""COPY (SELECT host, sum(cigs) cigs, count(*) urls, count(DISTINCT model) models
      FROM d WHERE url <> '' GROUP BY 1 ORDER BY 2 DESC) TO '{out / 'hosts.csv'}' (HEADER)""")
    c.execute(f"""COPY (SELECT model, any_value(host) host, sum(cigs) cigs, count(*) urls,
        list(url ORDER BY cigs DESC)[1:3] examples
      FROM d WHERE url <> '' GROUP BY 1 ORDER BY 3 DESC) TO '{out / 'models.csv'}' (HEADER)""")
    top = c.execute("""WITH m AS (SELECT model, sum(cigs) n FROM d WHERE url <> '' GROUP BY 1),
        r AS (SELECT n, sum(n) OVER (ORDER BY n DESC ROWS UNBOUNDED PRECEDING) acc, sum(n) OVER () t FROM m)
      SELECT count(*) FILTER (WHERE acc - n < t * 0.5), count(*) FILTER (WHERE acc - n < t * 0.9) FROM r""").fetchone()
    inv = c.execute("SELECT count(*), coalesce(sum(cigs), 0) FROM d WHERE model = 'invalid-url'").fetchone()
    s = {"schema": "visibilita-pa.pvl.dedup/0.1", "cigs_with_link": tot[0], "distinct_urls": tot[1],
         "invalid_urls": inv[0], "cigs_with_invalid_url": inv[1],
         "url_models": tot[2], "hosts": tot[3],
         "models_covering_50pct_cigs": top[0], "models_covering_90pct_cigs": top[1]}
    (out / "summary.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    return s


def main(argv=None) -> int:
    root = Path(__file__).resolve().parents[3]
    home = Path(os.path.expanduser("~"))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--level0", type=Path, default=root / "lavoro" / "pvl-level0" / "cig_level0.parquet")
    ap.add_argument("--pvl", type=Path, default=home / "analisi-spesa-ict" / "lavoro" / "pvl" / "link_cig.csv")
    ap.add_argument("--out", type=Path, default=root / "lavoro" / "pvl-dedup")
    a = ap.parse_args(argv)
    print(json.dumps(run(a.level0, a.pvl, a.out), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
