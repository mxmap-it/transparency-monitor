"""Input <-> IPA reconciliation on fiscal code, BEFORE the full AT run (METODO at-map-0.2,
NO-HOME-IPA-2026-11-06 consequence 2): ceased entities leave the perimeter with a recorded
cause (anac_l190_entity_not_in_ipa) instead of ending up as no_section_found.

Usage: python tools/at/ipa_reconcile.py [input_csv_gz] [ipa_dump_csv] [out_dir]
Defaults: lavoro/beta/enti.csv.gz, newest lavoro/ipa/enti-*.csv, lavoro/at-map/ipa-reconcile-<date>/

Classes (one per CF, `perimeter` says whether the full run measures it):
    in_ipa                 alive with Sito_istituzionale -> measured (site may differ from the
                           beta's: ipa_site_changed=yes, discovery uses the CURRENT one)
    in_ipa_liquidation     alive but Ente_in_liquidazione=S -> measured, flagged
    ipa_site_missing       alive without site -> measured via cross-pvl/at_url_anac only; defect
    not_in_ipa_known       already "non in IndicePA" in the beta input -> out, cause recorded
    not_in_ipa_new         in IPA at beta time, gone today (newly ceased/merged) -> out, cause
Every exit is a registry defect to notify (after R2.5), never an art. 9 violation.
Optional 4th argument (1/12/2026): tools/legacy_govit.py output. A non-central entity whose declared .gov.it site
no longer resolves gets defect `ipa_site_legacy_govit` and, if a successor was confirmed on the page, that site
as `ipa_site` («sito dichiarato in IPA scaduto, sostituito da X»); otherwise no site («sito non trovato»).
Never a violation; not notified (the IPA outreach for wrong sites is done by others).
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]


def norm_host(url: str) -> str:
    if not url:
        return ""
    u = url.strip()
    if "://" not in u:
        u = "http://" + u
    return (urlsplit(u).hostname or "").lower().removeprefix("www.")


def load_ipa(path: Path) -> dict[str, dict]:
    out = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            cf = (r.get("Codice_fiscale_ente") or "").strip()
            if cf:
                out[cf] = {"ipa_code": r.get("Codice_IPA", ""), "name": r.get("Denominazione_ente", ""),
                           "tipologia": r.get("Tipologia", ""), "site": (r.get("Sito_istituzionale") or "").strip(),
                           "liquidation": (r.get("Ente_in_liquidazione") or "").strip().upper() == "S"}
    return out


def load_legacy(path: Path | None) -> dict[str, dict]:
    """CF -> riga di tools/legacy_govit.py ipa, solo per i siti scaduti."""
    if not path or not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {r["cf"]: r for r in csv.DictReader(f) if r["status"] in ("replaced", "not_found")}


def classify(row: dict, ipa: dict[str, dict], legacy: dict | None = None) -> dict:
    cf = row["cf"]
    hit = ipa.get(cf)
    old = (legacy or {}).get(cf)
    if hit is not None and old:
        return {"cf": cf, "name": hit["name"], "cls": "in_ipa_liquidation" if hit["liquidation"] else "in_ipa",
                "perimeter": "in", "defect": "ipa_site_legacy_govit", "ipa_site": old["successor"],
                "site_changed": "yes" if old["successor"] else ""}
    if hit is None:
        known = row.get("tipologia", "") == "non in IndicePA"
        return {"cf": cf, "name": row.get("denominazione", ""),
                "cls": "not_in_ipa_known" if known else "not_in_ipa_new",
                "perimeter": "out", "defect": "anac_l190_entity_not_in_ipa",
                "ipa_site": "", "site_changed": ""}
    if not hit["site"]:
        return {"cf": cf, "name": hit["name"], "cls": "ipa_site_missing", "perimeter": "in",
                "defect": "ipa_site_missing", "ipa_site": "", "site_changed": ""}
    changed = "yes" if (norm_host(row.get("sito_ipa", "")) and
                        norm_host(row["sito_ipa"]) != norm_host(hit["site"])) else ""
    return {"cf": cf, "name": hit["name"],
            "cls": "in_ipa_liquidation" if hit["liquidation"] else "in_ipa",
            "perimeter": "in", "defect": "", "ipa_site": hit["site"], "site_changed": changed}


def main(argv=None):
    a = argv or sys.argv[1:]
    src = Path(a[0]) if a else ROOT / "lavoro" / "beta" / "enti.csv.gz"
    dump = Path(a[1]) if len(a) > 1 else sorted((ROOT / "lavoro" / "ipa").glob("enti-*.csv"))[-1]
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out_dir = Path(a[2]) if len(a) > 2 else ROOT / "lavoro" / "at-map" / f"ipa-reconcile-{day}"
    out_dir.mkdir(parents=True, exist_ok=True)
    legacy = load_legacy(Path(a[3]) if len(a) > 3 else None)

    ipa = load_ipa(dump)
    rows, counts = [], {}
    with gzip.open(src, "rt", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            c = classify(r, ipa, legacy)
            rows.append(c)
            counts[c["cls"]] = counts.get(c["cls"], 0) + 1

    with (out_dir / "perimeter.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summary = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "input": str(src), "input_entities": len(rows),
               "ipa_dump": str(dump), "ipa_dump_sha256": hashlib.sha256(dump.read_bytes()).hexdigest(),
               "ipa_entities": len(ipa), "counts": counts,
               "site_changed": sum(1 for r in rows if r["site_changed"]),
               "defects": {d: sum(1 for r in rows if r["defect"] == d) for d in sorted({r["defect"] for r in rows} - {""})},
               "perimeter_in": sum(1 for r in rows if r["perimeter"] == "in")}
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary["counts"], indent=1), "\nperimeter_in:", summary["perimeter_in"],
          "site_changed:", summary["site_changed"], "\n->", out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
