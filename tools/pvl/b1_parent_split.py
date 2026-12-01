"""Famiglia B1 (contratti discendenti da accordo quadro o convenzione): quanti CIG vengono da un accordo quadro e
quanti da una convenzione, letti dal CIG «padre» nel mirror locale ANAC (scheda D11, decisions/pending-2026-12/).

Serve a delimitare la base [V] dell'art. 111 c.3 d.lgs. 36/2023: l'esenzione dall'avviso per singolo appalto vale
solo per gli appalti basati su un accordo quadro concluso ai sensi dell'art. 59, nel regime degli avvisi degli
artt. 84-85 richiamato dal c.1. Per le convenzioni (art. 26 l. 488/1999) e per il sotto soglia resta [I]
(normativa/ESENZIONI-PVL.md, E2).

Nessuna richiesta di rete; nessun cambio di classificazione: è un conteggio informativo.
  - CIG figli: famiglia `B1_framework_call_off` di `cig_status.parquet` (exemptions-0.2), con il loro
    `cig_accordo_quadro` dall'ultima versione nei file del mirror (stesso ordine di R1).
  - CIG padri: tutte le versioni nei file del mirror dal 2007 (mensili in ordine di nome, poi lotti di
    aggiornamento); vale l'ultima.

`parent_kind`, per ogni CIG figlio, con `parent_basis` che dice da dove viene:
  - `framework_agreement`  accordo quadro: `modalita_realizzazione` del padre = «ACCORDO QUADRO»
                           (`declared_mode`), oppure, per le altre modalità, «accordo quadro» nell'oggetto della gara
                           o del lotto padre senza «convenzione» (`object_text`);
  - `convention`           convenzione (art. 26 l. 488/1999 o soggetto aggregatore): modalità «CONVENZIONE», oppure
                           «convenzione» nell'oggetto senza «accordo quadro»;
  - `dps_specific_contract` il padre è un appalto specifico di un sistema dinamico («appalto specifico», «sistema
                           dinamico», «SDA» nell'oggetto) e non è dichiarato accordo quadro o convenzione;
  - `undetermined`         il padre c'è ma né la modalità né l'oggetto lo dicono: modalità «CONTRATTO D'APPALTO» o
                           simili, l'etichetta ambigua «ACCORDO QUADRO/CONVENZIONE», un padre a sua volta
                           «discendente da accordo quadro/convenzione», oppure un oggetto che nomina entrambi;
  - `parent_not_found`     `cig_accordo_quadro` valorizzato ma il padre non è nel mirror;
  - `no_parent_cig`        `cig_accordo_quadro` vuoto: B1 solo per l'etichetta della modalità del figlio.
`parent_code`: `dlgs36` se il padre è pubblicato dal 1/7/2023 (data di efficacia del d.lgs. 36/2023), `dlgs50` se
prima, `n/a` senza padre. `parent_amount_class`: importo del lotto padre (o, se manca, della gara) `ge_140k` o
`lt_140k`, `n/a` se manca. 140.000 € è il primo confine delle classi di importo di `level0.py` ed `exemptions.py`
vicino alla soglia UE più bassa per forniture e servizi: è un'approssimazione del regime degli artt. 84-85, perché la
soglia vera dipende da tipo di appalto, amministrazione e anno. `parent_consip`: il padre è di Consip
(CF 05359681003).

Base dell'art. 111 c.3 [V], per eccesso: `framework_agreement` + `dlgs36` + `ge_140k`. Tutto il resto è [I] o non
determinabile dal mirror.

Uso (come mxmap.it, sul server):
  nice .venv/bin/python tools/pvl/b1_parent_split.py \
    --out decisions/pending-2026-12/d11-b1-parent-split.csv
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from visibilita_pa.products.pvl.exemptions import file_rank, sha256_of  # noqa: E402

CONSIP_CF = "05359681003"
B1 = "B1_framework_call_off"
AQ_RE = r"ACCORD[OI][ -]?QUADR[OI]"
CONV_RE = r"CONVENZION"
DPS_RE = r"APPALT[OI] SPECIFIC[OI]|SISTEMA DINAMICO|\bSDA(PA)?\b"


def rel(p: Path, base: Path) -> str:
    """Path relative to `base` when it lies inside it (no absolute server paths in published files)."""
    try:
        return str(Path(p).resolve().relative_to(base))
    except ValueError:
        return str(p)


def all_files_rank(cig_dir: Path) -> list[tuple[int, str]]:
    """Every CIG file of the mirror: monthly files from 2007 in name order, then the dated update batches."""
    monthly = sorted(cig_dir.glob("cig_csv_[12][0-9][0-9][0-9]_*.csv"))
    batches = sorted(cig_dir.glob("20[2-9][0-9][0-1][0-9][0-3][0-9]-cig_csv.csv"))
    return [(i, str(p)) for i, p in enumerate([*monthly, *batches])]


def run(cig_status: Path, cig_dir: Path, out_csv: Path, threads: int, memory: str, tmp: Path) -> dict:
    import duckdb

    tmp.mkdir(parents=True, exist_ok=True)
    c = duckdb.connect()
    c.execute(f"SET memory_limit='{memory}'; SET threads={threads}; SET preserve_insertion_order=false; "
              f"SET temp_directory='{tmp}'")
    c.execute(f"CREATE TABLE b1 AS SELECT cig, in_perimeter FROM read_parquet('{cig_status}') WHERE family = '{B1}'")

    child_files = file_rank(cig_dir)
    c.execute("CREATE TABLE child_rank(rank INTEGER, path VARCHAR)")
    c.executemany("INSERT INTO child_rank VALUES (?, ?)", child_files)
    paths = [p for _, p in child_files]
    c.execute(f"""CREATE TABLE child AS SELECT cig, parent FROM (
        SELECT v.cig, coalesce(v.cig_accordo_quadro, '') parent,
               row_number() OVER (PARTITION BY v.cig ORDER BY r.rank DESC) rn
        FROM read_csv({paths}, delim=';', header=true, all_varchar=true, union_by_name=true, ignore_errors=true,
                      filename=true) v
        JOIN child_rank r ON r.path = v.filename
        WHERE v.cig IN (SELECT cig FROM b1)) WHERE rn = 1""")

    parent_files = all_files_rank(cig_dir)
    c.execute("CREATE TABLE parent_rank(rank INTEGER, path VARCHAR)")
    c.executemany("INSERT INTO parent_rank VALUES (?, ?)", parent_files)
    ppaths = [p for _, p in parent_files]
    c.execute(f"""CREATE TABLE parent AS SELECT * EXCLUDE (rn) FROM (
        SELECT v.cig parent, upper(coalesce(v.modalita_realizzazione, '')) parent_mode,
               upper(coalesce(v.oggetto_gara, '') || ' ' || coalesce(v.oggetto_lotto, '')) parent_text,
               try_cast(v.data_pubblicazione AS DATE) parent_published,
               coalesce(try_cast(v.importo_lotto AS DOUBLE), try_cast(v.importo_complessivo_gara AS DOUBLE)) amount,
               coalesce(v.cf_amministrazione_appaltante, '') parent_cf,
               row_number() OVER (PARTITION BY v.cig ORDER BY r.rank DESC) rn
        FROM read_csv({ppaths}, delim=';', header=true, all_varchar=true, union_by_name=true, ignore_errors=true,
                      filename=true) v
        JOIN parent_rank r ON r.path = v.filename
        WHERE v.cig IN (SELECT DISTINCT parent FROM child WHERE parent <> '')) WHERE rn = 1""")
    c.execute(f"""CREATE TABLE parent_class AS SELECT *,
        regexp_matches(parent_text, '{AQ_RE}') t_aq, regexp_matches(parent_text, '{CONV_RE}') t_conv,
        regexp_matches(parent_text, '{DPS_RE}') t_dps FROM parent""")
    c.execute(f"""CREATE TABLE split AS SELECT
        CASE WHEN coalesce(ch.parent, '') = '' THEN 'no_parent_cig'
             WHEN p.parent IS NULL THEN 'parent_not_found'
             WHEN p.parent_mode = 'ACCORDO QUADRO' THEN 'framework_agreement'
             WHEN p.parent_mode = 'CONVENZIONE' THEN 'convention'
             WHEN p.t_dps AND NOT p.t_aq AND NOT p.t_conv THEN 'dps_specific_contract'
             WHEN p.t_aq AND NOT p.t_conv THEN 'framework_agreement'
             WHEN p.t_conv AND NOT p.t_aq THEN 'convention'
             ELSE 'undetermined' END parent_kind,
        CASE WHEN coalesce(ch.parent, '') = '' OR p.parent IS NULL THEN 'none'
             WHEN p.parent_mode IN ('ACCORDO QUADRO', 'CONVENZIONE') THEN 'declared_mode'
             WHEN (p.t_dps AND NOT p.t_aq AND NOT p.t_conv) OR (p.t_aq <> p.t_conv) THEN 'object_text'
             ELSE 'none' END parent_basis,
        CASE WHEN p.parent_published IS NULL THEN 'n/a'
             WHEN p.parent_published >= DATE '2023-07-01' THEN 'dlgs36' ELSE 'dlgs50' END parent_code,
        CASE WHEN p.amount IS NULL THEN 'n/a' WHEN p.amount >= 140000 THEN 'ge_140k' ELSE 'lt_140k' END
            parent_amount_class,
        coalesce(p.parent_cf = '{CONSIP_CF}', false) parent_consip,
        coalesce(p.parent_mode, '') parent_mode,
        b1.in_perimeter
        FROM b1 LEFT JOIN child ch USING (cig) LEFT JOIN parent_class p ON p.parent = ch.parent""")
    rows = c.execute("""SELECT parent_kind, parent_basis, parent_code, parent_amount_class, parent_consip,
        count(*) cigs, count(*) FILTER (WHERE in_perimeter) cigs_in_perimeter
        FROM split GROUP BY ALL ORDER BY parent_kind, parent_basis, parent_code, parent_amount_class,
        parent_consip""").fetchall()
    cols = ["parent_kind", "parent_basis", "parent_code", "parent_amount_class", "parent_consip", "cigs",
            "cigs_in_perimeter"]
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        f.write(",".join(cols) + "\n")
        for r in rows:
            f.write(",".join('"' + str(v).replace('"', '""') + '"' if isinstance(v, str) and ("," in v or '"' in v)
                             else str(v).lower() if isinstance(v, bool) else str(v) for v in r) + "\n")

    def totals(group: str) -> dict:
        return {k: {"cigs": a, "cigs_in_perimeter": b} for k, a, b in c.execute(
            f"SELECT {group}, count(*), count(*) FILTER (WHERE in_perimeter) FROM split GROUP BY 1 ORDER BY 1"
        ).fetchall()}

    summary = {
        "generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tool": "tools/pvl/b1_parent_split.py",
        "family": B1,
        "cig_status": {"path": rel(cig_status, ROOT), "sha256": sha256_of(cig_status)},
        "mirror": {"dir": rel(cig_dir, ROOT.parent), "child_files": len(child_files),
                   "parent_files": len(parent_files)},
        "b1_cigs": c.execute("SELECT count(*) FROM b1").fetchone()[0],
        "b1_cigs_in_perimeter": c.execute("SELECT count(*) FROM b1 WHERE in_perimeter").fetchone()[0],
        "distinct_parents": c.execute("SELECT count(DISTINCT parent) FROM child WHERE parent <> ''").fetchone()[0],
        "parents_found": c.execute("SELECT count(*) FROM parent").fetchone()[0],
        "art111c3_upper_bound": dict(zip(("cigs", "cigs_in_perimeter"), c.execute(
            "SELECT count(*), count(*) FILTER (WHERE in_perimeter) FROM split WHERE parent_kind = "
            "'framework_agreement' AND parent_code = 'dlgs36' AND parent_amount_class = 'ge_140k'").fetchone())),
        "by_parent_kind": totals("parent_kind"),
        "by_kind_and_basis": totals("parent_kind || '/' || parent_basis"),
        "by_kind_and_code": totals("parent_kind || '/' || parent_code"),
        "by_kind_code_amount": totals("parent_kind || '/' || parent_code || '/' || parent_amount_class"),
        "by_kind_and_consip": totals("parent_kind || '/' || CASE WHEN parent_consip THEN 'consip' ELSE 'other' END"),
        "undetermined_by_parent_mode": {k: v for k, v in totals(
            "CASE WHEN parent_kind = 'undetermined' THEN parent_mode END").items() if k is not None},
        "csv": {"path": rel(out_csv, ROOT), "rows": len(rows)},
    }
    out_csv.with_suffix(".json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n",
                                            encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)
    return summary


def main() -> None:
    root = ROOT
    home = root.parent
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cig-status", type=Path,
                    default=root / "esiti" / "pvl-exemptions" / "2026-12-01" / "cig_status.parquet")
    ap.add_argument("--cig-dir", type=Path, default=home / "analisi-spesa-ict" / "lavoro" / "cig_completo")
    ap.add_argument("--out", type=Path, required=True, help="CSV di uscita; il riepilogo va accanto, in .json")
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--memory", default="3GB")
    ap.add_argument("--tmp", type=Path, default=root / "lavoro" / ".duckdb-tmp" / "b1-parent-split")
    a = ap.parse_args()
    s = run(a.cig_status, a.cig_dir, a.out, a.threads, a.memory, a.tmp)
    print(json.dumps({k: s[k] for k in ("b1_cigs", "b1_cigs_in_perimeter", "distinct_parents", "parents_found",
                                        "art111c3_upper_bound", "by_parent_kind")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
