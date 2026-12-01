"""Public dashboard «exemptions» (PVL level 0, C1-bis and C1): drilldown on quantities and categories, with the
explanation of what is measured, the legal basis, the method, the limits and the downloads.

Self-contained static HTML (stdlib only, no CDN): data embedded from the outputs of products/pvl/exemptions.py.
Next to the page it writes the aggregated cube family x status x month (CSV and JSON, no entity names); the page
shows their sha256. Reproducible: the same inputs, commit and --generated date always give the same files
(sorted, no timestamps other than the ones passed in or read from the inputs).
Legal citations come only from normativa/PVL.md, normativa/ESENZIONI-PVL.md and decisions/pvl-0.2.md.

Usage: python -m visibilita_pa.dashboards.exemptions --data lavoro/pvl-exemptions --out build/exemptions.html \
          [--commit <git sha>] [--generated YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import io
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from visibilita_pa.products.pvl.exemptions import FAMILIES  # noqa: E402

DIMS = ["outcome", "status", "family", "procedure", "amount_class", "pub_month", "entity_kind", "region"]
MEASURES = ["cigs", "awarded", "no_result"]
RUN_ID = "pvl-exemptions-2026-11"
DATA_REPO = "mxmap-it/transparency-monitor"
CODE_REPO = "mxmap-it/monitoraggio-pvl-e-amministrazione-trasparente"
DOWNLOAD_STEM = "exemptions-cube"
DOWNLOAD_DIMS = ["outcome", "family", "status", "pub_month"]
STATUS_ORDER = ["exempt_verified", "exempt_interpretation", "system_defect", "not_decidable",
                "candidate_non_compliance"]

# UI labels (Italian, the language of the interface); keys are the English codes in the data
LABELS = {
    "dims": {"outcome": "cluster", "status": "stato dell'esenzione (proposto)", "family": "famiglia",
             "procedure": "tipo di procedura", "amount_class": "classe d'importo", "pub_month": "mese di pubblicazione",
             "entity_kind": "tipo di ente (dal nome)", "region": "regione"},
    "outcome": {"C1bis_no_pvl_notice": "C1-bis · nessun avviso PVL", "C1_no_link": "C1 · avviso senza link"},
    "status": {"exempt_verified": "esente [V]", "exempt_interpretation": "esente per nostra interpretazione [I]",
               "system_defect": "difetto di sistema (avvio PCP)", "not_decidable": "non decidibile dal mirror",
               "candidate_non_compliance": "non conformità candidata"},
    "entity_kind": {"municipality": "comune", "union_of_municipalities": "unione/comunità montana",
                    "province_metro_city": "provincia/città metropolitana", "region": "regione", "health": "sanità",
                    "school": "scuola/AFAM", "university": "università", "central_state": "Stato/amm. centrali",
                    "company": "società", "other_body": "altri enti", "unclassified": "non classificato"},
    "family": {k: f"{k.split('_')[0]} · {v[1]}" for k, v in FAMILIES.items()},
    "basis": {k: v[3] for k, v in FAMILIES.items()},
}

# meaning of each proposed status and whether it would be reported as a violation (decisions/pvl-0.2.md)
STATUS_INFO = {
    "exempt_verified": ("esente, con la norma letta da noi nel testo ufficiale [V]", "no"),
    "exempt_interpretation": ("esente secondo una nostra interpretazione di testi verificati [I]",
                              "no, finché un giurista non la conferma"),
    "system_defect": ("assenza spiegata da un difetto della piattaforma o del suo avvio; non è un'esenzione",
                      "no verso l'ente; sì come raccomandazione ad ANAC"),
    "not_decidable": ("gli open data non contengono le informazioni per decidere", "no"),
    "candidate_non_compliance": ("nessuna ragione legittima trovata nei dati",
                                 "solo dopo la verifica a campione e la validazione giuridica"),
}

# how each family is recognised in the data (Italian rendering of FAMILY_SQL in products/pvl/exemptions.py)
FAMILY_RULES = {
    "B1_framework_call_off": "campo <code>cig_accordo_quadro</code> valorizzato, oppure modalità di realizzazione "
                             "«discendente da accordo quadro» (nel mirror quasi tutti etichettati «affidamento diretto»)",
    "B2_traceability_only": "modalità di realizzazione «sola tracciabilità»",
    "B3_special_sectors": "settore «settori speciali»",
    "B4_direct_award_from_5k": "procedura «affidamento diretto» (gli affidamenti sotto 5.000 € sono già fuori "
                               "dal livello 0, regola R5)",
    "B5_negotiated_no_notice": "procedura negoziata «senza previa pubblicazione»",
    "B6_procedure_with_notice": "procedura aperta, ristretta, negoziata previa pubblicazione, dialogo competitivo, "
                                "competitiva con negoziazione, «procedura di gara»",
    "B7_other_procedures": "tutte le altre procedure (ad es. «altra procedura a fase unica / più fasi»)",
    "L1_pcp_startup_2024": "avviso con data di pubblicazione anteriore all'1/3/2024",
    "L2_nag_only": "l'unica scheda PVL del CIG è NAG",
    "L3_in_house_mixed": "tra le schede c'è A3_6 (in house) insieme ad altre",
    "L4_modifications_only": "solo schede di modifica M1/M2, nessuna scheda AD, A1, A2 o P",
    "L5_direct_award_notice": "almeno una scheda AD (affidamento diretto)",
    "L6_award_below_threshold_only": "schede di esito sotto soglia A2_x, nessuna scheda P",
    "L7_other_schemas": "tutte le altre combinazioni di schede",
}

# E1-E15 (normativa/ESENZIONI-PVL.md §2, reading of 5/11/2026):
# code, exemption, what it would exempt, legal basis, recognition in the mirror, level, families/where
HYPOTHESES = [
    ("E1", "Affidamento diretto sotto 5.000 € (scheda AD5, interfaccia web PCP)", "avviso",
     "Del. ANAC 263/2023, Allegato I: la scheda AD3 riguarda solo gli affidamenti diretti «di importo pari o "
     "superiore a cinquemila euro»; com. ANAC 10/1/2024 (scheda AD5) e 18/6/2025 (proroga senza termine)",
     "procedura «affidamento diretto» e importo &lt; 5.000 €",
     "[V] testo; [I] che l'assenza dall'Allegato I equivalga a nessun obbligo",
     "già fuori dai 796.826 (livello 0, R5); sopra la soglia: B4 e L5, non esenti"),
    ("E2", "Contratto discendente da accordo quadro o convenzione (adesione, contratto attuativo)", "avviso",
     "Allegato I della del. 263/2023: nessuna scheda di adesione [V per assenza]; del. ANAC 582/2023 e com. "
     "28/6/2024 e 18/12/2024 le trattano come fattispecie a parte [V]; la pubblicità è quella dell'accordo quadro "
     "o della convenzione a monte [I]",
     "<code>cig_accordo_quadro</code> valorizzato o modalità «discendente da accordo quadro»",
     "[I]", "B1 · esente [I]"),
    ("E3", "CIG ai soli fini di tracciabilità (scheda P5)", "avviso",
     "del. ANAC 582/2023; com. 28/6/2024 (P5 a regime); P5 assente dall'Allegato I della del. 263/2023",
     "modalità di realizzazione «sola tracciabilità»", "[V] testo; [I] effetto", "B2 · esente [I]"),
    ("E4", "Contratti esclusi (schede P3_1-P3_3)", "avviso",
     "d.lgs. 36/2023 art. 13 c.2, art. 56, art. 7 c.4, artt. 142-144, art. 149 c.3; del. ANAC 584/2023; "
     "P3_1-P3_3 assenti dall'Allegato I",
     "nessun campo dedicato nel mirror; solo indizi (procedura «altra procedura», CPV 66, 79.1, 70)",
     "[V] norma; [I] effetto", "B7 · non decidibile"),
    ("E5", "Difesa e sicurezza esclusi, contratti secretati", "avviso",
     "d.lgs. 36/2023 artt. 136 e 139; del. ANAC 584/2023",
     "nessun campo; indizi: amministrazioni centrali, CPV 35", "[V] norma; [I] effetto", "B7 · non decidibile"),
    ("E6", "In house (d.lgs. 36/2023 art. 7 c.2; scheda A3_6)", "solo il link",
     "la scheda A3_6 è nell'Allegato I, quindi l'avviso è dovuto; nei dati la scheda non ha il campo link "
     "(0 CIG con link su 31.804)",
     "scheda A3_6", "[V] avviso dovuto; [I] link non esigibile",
     "solo A3_6: già fuori (livello 0, R7); A3_6 con altre schede: L3 · non decidibile"),
    ("E7", "Procedura negoziata senza bando", "il bando, non l'avviso di esito",
     "d.lgs. 36/2023 art. 76 e art. 50 c.1 lett. c)-e); per l'esito: art. 50 c.9 e scheda A2.29 dell'Allegato I",
     "procedura «senza previa pubblicazione»; senza esito l'avviso di esito non è ancora dovuto [I]",
     "[V] norma; [I] effetto", "B5 · non decidibile"),
    ("E8", "Procedura non conclusa (nessun esito comunicato)", "l'avviso di esito",
     "d.lgs. 36/2023 art. 50 c.9, art. 111, art. 163 c.2 legano l'avviso alla conclusione della procedura",
     "esito vuoto e nessuna data di comunicazione dell'esito", "[I]",
     "B5 · non decidibile; in B6 non esenta: il bando era dovuto"),
    ("E9", "Settori speciali sotto soglia", "avviso (dubbio)",
     "d.lgs. 36/2023 art. 141 c.3 non richiama l'art. 50; l'Allegato I ha però schede sotto soglia per i settori "
     "speciali (P2.17, A2.30, AD2.26)",
     "settore «settori speciali»", "[I] dubbio", "B3 · non decidibile"),
    ("E10", "Avvio della PCP, gennaio-febbraio 2024", "il link (e l'avviso per gli affidamenti diretti)",
     "del. ANAC 582/2023 (gare avviate entro il 31/12/2023 restano su SIMOG); nessuna fonte esenta dal link "
     "[V per assenza]",
     "data di pubblicazione anteriore all'1/3/2024", "[I]: non è un'esenzione ma un difetto d'avvio",
     "L1 · difetto di sistema; B4 (99% gennaio-marzo 2024) resta candidata"),
    ("E11", "Scheda NAG (avviso di fatto senza campo link)", "il link",
     "NAG assente dall'Allegato I [V per assenza]; il significato della sigla non è ancora documentato "
     "(probabilmente «non aggiudicazione») [R]",
     "unica scheda NAG (1 CIG con link su 42.956)", "[R]", "L2 · esente [I], da confermare"),
    ("E12", "Solo modifiche contrattuali (schede M1/M2)", "il link (dubbio)",
     "M1 e M2 sono nell'Allegato I; l'obbligo del link nell'avviso di modifica non è ancora documentato",
     "solo schede M1/M2", "[R]", "L4 · non decidibile"),
    ("E13", "Ripetizione di lavori o servizi analoghi (art. 76 c.6) di gare anteriori al 2024", "avviso (dubbio)",
     "del. ANAC 582/2023; com. 28/6/2024 (interfaccia web); effetto sulla pubblicità [I]",
     "<code>IPOTESI_COLLEGAMENTO</code> = «ripetizione di lavori o servizi analoghi»", "[I]",
     "nessuna famiglia propria (324 C1-bis, 276 C1)"),
    ("E14", "Somma urgenza e protezione civile (art. 140)", "nessuna esenzione trovata",
     "d.lgs. 36/2023 art. 140: non deroga agli artt. 27 e 50", "<code>MOTIVO_URGENZA</code>",
     "[V] nessuna esenzione", "nessuna (meno di 100 C1-bis)"),
    ("E15", "Appalto specifico in un sistema dinamico di acquisizione; lotti di gare multilotto",
     "avviso (il bando è quello dell'istitutivo)",
     "d.lgs. 36/2023 art. 32: fonte non ancora archiviata e letta",
     "procedura ristretta sotto 40.000 €, gara con più lotti", "fonte da trovare",
     "B6 · resta candidata (solo 241 CIG hanno un altro lotto in PVL)"),
]


def it(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.1f}".replace(".", ",") if b else "0,0"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def read_json(p: Path | None) -> dict | None:
    if p and p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return None


def load(data: Path) -> dict:
    with (data / "cube.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    dicts = {d: sorted({r[d] or "" for r in rows}) for d in DIMS}
    index = {d: {v: i for i, v in enumerate(dicts[d])} for d in DIMS}
    encoded = sorted([index[d][r[d] or ""] for d in DIMS] + [int(r[m]) for m in MEASURES] for r in rows)
    summary = json.loads((data / "summary.json").read_text(encoding="utf-8"))
    return {"dims": DIMS, "measures": MEASURES, "dict": dicts, "rows": encoded, "summary": summary, "labels": LABELS}


def aggregate(data: Path) -> list[dict]:
    """Cube.csv summed over procedure, amount class, entity kind and region: outcome x family x status x month."""
    acc: dict[tuple, list[int]] = defaultdict(lambda: [0] * len(MEASURES))
    with (data / "cube.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            v = acc[tuple(r[d] or "" for d in DOWNLOAD_DIMS)]
            for i, m in enumerate(MEASURES):
                v[i] += int(r[m])
    return [dict(zip(DOWNLOAD_DIMS, k)) | dict(zip(MEASURES, v)) for k, v in sorted(acc.items())]


def write_downloads(data: Path, out_dir: Path, method: str, cube_sha: str) -> list[dict]:
    """Write <stem>.csv and <stem>.json next to the page; return name, sha256, bytes and rows of each."""
    rows = aggregate(data)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=DOWNLOAD_DIMS + MEASURES, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    csv_bytes = buf.getvalue().encode("utf-8")
    doc = {
        "schema": "visibilita-pa.pvl.exemptions-cube/0.1",
        "run_id": RUN_ID,
        "method_version": method,
        "source": {"file": "cube.csv", "sha256": cube_sha},
        "license": "CC BY 4.0",
        "legal_status": "proposed",
        "legal_note": "Stati di esenzione proposti, in attesa di validazione giuridica: una non conformità "
                      "candidata non è una violazione accertata.",
        "columns": {
            "outcome": "C1bis_no_pvl_notice (nessun avviso PVL) | C1_no_link (avviso senza link)",
            "family": "famiglia (B1-B7, L1-L7), una sola per CIG",
            "status": "stato di esenzione proposto: " + " | ".join(STATUS_ORDER),
            "pub_month": "mese di pubblicazione del CIG (AAAA-MM)",
            "cigs": "numero di CIG", "awarded": "di cui aggiudicati", "no_result": "di cui senza esito",
        },
        "rows": rows,
    }
    json_bytes = (json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=False) + "\n").encode("utf-8")
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    for ext, b in (("csv", csv_bytes), ("json", json_bytes)):
        name = f"{DOWNLOAD_STEM}.{ext}"
        (out_dir / name).write_bytes(b)
        files.append({"name": name, "sha256": sha256_bytes(b), "bytes": len(b), "rows": len(rows)})
    return files


MONTHS_IT = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre",
             "ottobre", "novembre", "dicembre"]


def month_span(months: list[str]) -> str:
    ms = sorted(m for m in months if len(m) == 7)
    if not ms:
        return "n.d."
    name = lambda m: f"{MONTHS_IT[int(m[5:]) - 1]} {m[:4]}"  # noqa: E731
    return f"da {name(ms[0])} a {name(ms[-1])} ({len(ms)} mesi)"


def e(x) -> str:
    return html.escape(str(x))


def doc_sections(summary: dict, cube_sha: str, files: list[dict], commit: str, generated: str,
                 manifest: dict | None, level0: dict | None, months: str = "") -> tuple[str, str]:
    """Return (intro block before the dashboard, explanatory sections after it). Italian text."""
    tot = summary.get("totals", {})
    c1bis, c1 = tot.get("C1bis_no_pvl_notice", 0), tot.get("C1_no_link", 0)
    total = c1bis + c1
    bys = summary.get("by_status", {})
    byf = summary.get("by_family", {})
    method = summary.get("method_version", "")

    intro = f"""
<div class="notice"><b>Stati di esenzione proposti, in attesa di validazione giuridica.</b>
Una <b>non conformità candidata</b> è un CIG per cui non abbiamo trovato nei dati nessuna ragione legittima
dell'assenza: <b>non è una violazione accertata</b>. Le esenzioni marcate [I] sono una nostra interpretazione di
testi verificati, da confermare con un giurista. La pagina non contiene nomi di enti né di persone.
<a href="#nota">Metodo, fonti e limiti</a> · <a href="#scarica">scarica i dati</a></div>
<nav class="toc small" aria-label="Sezioni"><a href="#cosa">Che cosa misura</a><a href="#fonte">Fonte</a>
<a href="#metodo">Metodo</a><a href="#ipotesi">Esenzioni E1-E15</a><a href="#limiti">Limiti</a>
<a href="#non-significa">Che cosa non significa</a><a href="#scarica">Dati</a><a href="#riprodurre">Riprodurre</a>
<a href="#licenza">Licenza</a></nav>"""

    # level 0: what is already outside the 796,826
    l0 = ""
    if level0:
        t = level0.get("totals", {})
        inp = level0.get("inputs", {})
        snap = level0.get("mirror_snapshot_max_published", "")
        snap_it = "/".join(reversed(snap.split("-"))) if snap else "n.d."
        l0 = f"""
<p>Il livello 0 del metodo (<code>{e(level0.get('method_version', ''))}</code>, METODO.md) parte da
<b>{it(t.get('cigs', 0))}</b> CIG pubblicati dall'1/1/2024. Prima di arrivare ai {it(total)} CIG di questa pagina
mette da parte, con regole proprie e senza contarli come irregolari:</p>
<ul>
<li>{it(t.get('not_decidable_too_recent', 0))} CIG pubblicati negli ultimi {e(level0.get('lag_days', 90))} giorni
prima del mirror, per i quali l'avviso di esito può legittimamente mancare ancora (R3);</li>
<li>{it(t.get('to_verify_direct_award_under_5k', 0))} affidamenti diretti sotto 5.000 € senza avviso (R5, ipotesi E1);</li>
<li>{it(t.get('not_decidable_framework_adhesion', 0))} adesioni ad accordi quadro e convenzioni (R4);</li>
<li>{it(t.get('not_applicable_schema_without_link', 0))} CIG con le sole schede senza campo link, oggi A3_6 in
house (R7, ipotesi E6);</li>
<li>{it(t.get('not_decidable_non_pcp_series', 0))} CIG di serie diversa da «B» (R8) e
{it(t.get('excluded_cancelled', 0))} CIG cancellati.</li>
</ul>
<p>Mirror usato: {e(inp.get('cig_files', ''))} file CIG, da <code>{e(inp.get('first_file', ''))}</code> a
<code>{e(inp.get('last_file', ''))}</code>; data di pubblicazione più recente presente: <b>{e(snap_it)}</b>.
Mesi coperti da questa pagina: {e(months)}.</p>"""

    fam_rows = "".join(
        f"<tr><td data-l='famiglia'><b>{e(k.split('_')[0])}</b> {e(v[1])}</td>"
        f"<td data-l='cluster'>{'C1-bis' if v[0] == 'C1bis' else 'C1'}</td>"
        f"<td data-l='come si riconosce'>{FAMILY_RULES[k]}</td>"
        f"<td data-l='CIG' class='num'>{it(byf.get(k, 0))}</td>"
        f"<td data-l='stato proposto'><i class='sw' style='background:var(--s-{v[2]})'></i>{e(LABELS['status'][v[2]])}</td>"
        f"<td data-l='ipotesi'>{e(v[3])}</td></tr>"
        for k, v in FAMILIES.items())

    status_rows = "".join(
        f"<tr><td data-l='stato'><i class='sw' style='background:var(--s-{s})'></i>{e(LABELS['status'][s])}</td>"
        f"<td data-l='significato'>{e(STATUS_INFO[s][0])}</td>"
        f"<td data-l='CIG' class='num'>{it(bys.get(s, 0))}</td><td data-l='quota' class='num'>{pct(bys.get(s, 0), total)}%</td>"
        f"<td data-l='si comunica come violazione?'>{e(STATUS_INFO[s][1])}</td></tr>"
        for s in STATUS_ORDER)

    hyp_rows = "".join(
        f"<tr><td data-l='codice'><b>{c}</b></td><td data-l='esenzione'>{e(name)}</td>"
        f"<td data-l='che cosa esenterebbe'>{e(what)}</td><td data-l='base giuridica'>{e(basis)}</td>"
        f"<td data-l='come si riconosce nei dati'>{detect}</td><td data-l='livello'>{e(level)}</td>"
        f"<td data-l='dove si applica'>{e(where)}</td></tr>"
        for c, name, what, basis, detect, level, where in HYPOTHESES)

    dl_rows = "".join(
        f"<tr><td data-l='file'><a href='{e(f['name'])}' download>{e(f['name'])}</a></td>"
        f"<td data-l='righe' class='num'>{it(f['rows'])}</td><td data-l='byte' class='num'>{it(f['bytes'])}</td>"
        f"<td data-l='sha256'><code>{e(f['sha256'])}</code></td></tr>" for f in files)

    man = ""
    if manifest:
        msha = manifest.get("files", {}).get("cube.csv", {}).get("sha256", "")
        same = "coincide" if msha == cube_sha else "<b>non coincide</b>"
        man = f"""
<li>Il run è preparato da <code>tools/release/export_runs.py</code> in <code>lavoro/release/2026-11/</code>
(manifest del {e(manifest.get('staged', '')[:10])}, codice <code>{e(manifest.get('code', {}).get('commit', ''))}</code>).
Lo sha256 di <code>cube.csv</code> nel manifest è <code>{e(msha)}</code>: {same} con l'ingresso di questa pagina.</li>"""

    inputs = summary.get("inputs", {})
    gen_it = "/".join(reversed(generated.split("-"))) if generated else "n.d."

    after = f"""
<section id="nota" class="doc">
<h2 id="cosa">Che cosa misura e perché</h2>
<p>Dal 1° gennaio 2024 la pubblicità legale dei contratti pubblici passa dalla Banca dati nazionale dei contratti
pubblici (BDNCP) di ANAC: bandi e avvisi sono trasmessi alla BDNCP, che li pubblica sulla Piattaforma per la
pubblicità a valore legale (PVL), e gli effetti giuridici decorrono da quella pubblicazione (d.lgs. 36/2023,
art. 27 c.1-2 e art. 85 c.4; decorrenza dall'1/1/2024: art. 225). Dopo la pubblicazione la stazione appaltante deve rendere accessibili i documenti di
gara attraverso il collegamento ipertestuale comunicato alla Banca dati, fino al completamento della procedura e
all'esecuzione del contratto (art. 85 c.4); l'art. 27 c.3 chiede che la documentazione sia «costantemente
accessibile attraverso il collegamento» con la BDNCP. Sotto soglia valgono le stesse modalità (art. 50 c.8-9).</p>
<p>La delibera ANAC 263/2023 attua queste norme: si pubblicano i bandi e gli avvisi «indicati nell'Allegato I»
(artt. 3.5 e 4.4); per il sotto soglia la BDNCP pubblica in estratto «riportando il collegamento ipertestuale di cui
all'articolo 85 comma 4» (art. 4.1); l'art. 6.2 ripete la regola del collegamento.</p>
<p>La pagina considera i CIG pubblicati dal 2024 che, negli open data, mostrano una di due assenze:</p>
<ul>
<li><b>C1-bis · nessun avviso PVL</b> ({it(c1bis)} CIG): per il CIG non risulta nessun avviso di pubblicità
legale, cioè la procedura non risulta pubblicata. È la situazione esaminata dalla delibera ANAC 529/2025: una
procedura aperta mai pubblicata in BDNCP, con il CIG rimasto «non perfezionato», per la quale ANAC ha accertato il
contrasto con gli artt. 27, 83, 84 e 85 del codice, tra gli altri.</li>
<li><b>C1 · avviso senza link</b> ({it(c1)} CIG): l'avviso c'è, ma in nessuno degli avvisi del CIG è compilato
il campo <code>documenti_di_gara_link</code>, quindi l'avviso non porta ai documenti di gara (art. 85 c.4).</li>
</ul>
<p><b>Perché le esenzioni.</b> Sono le due assenze più facili da misurare e anche le più facili da contestare:
molti contratti non devono avere un avviso, o un avviso con link. Un numero grezzo di {it(total)} casi
sarebbe fuorviante. Per questo ogni CIG riceve una sola famiglia e ogni famiglia uno stato di esenzione con il suo
motivo; tra le non conformità candidate restano solo le famiglie per cui non troviamo nessuna ragione legittima.
Il numero che ne esce è <b>per difetto</b>.</p>

<h2 id="fonte">Fonte dei dati</h2>
<p>Gli open data di ANAC, copiati in un mirror sul server del progetto: i file dei CIG della BDNCP (file mensili
dal gennaio 2024 e lotti di aggiornamento del 2026, di cui per ogni CIG vale la versione più recente) e
l'estrazione degli avvisi PVL, una riga per avviso e CIG con la scheda (<code>codice_scheda</code>) e il campo
<code>documenti_di_gara_link</code>. Nessuna richiesta di rete agli enti: tutto si ricava dai file.</p>
{l0}
<p>Totale della pagina: <b>{it(total)}</b> CIG = {it(c1bis)} C1-bis + {it(c1)} C1. Qui sono contate tutte le
stazioni appaltanti del mirror, anche quelle fuori da IndicePA; altre pagine del progetto, limitate al perimetro
IndicePA, riportano per questo numeri più bassi.</p>

<h2 id="metodo">Metodo</h2>
<p><b>Famiglie.</b> Ogni CIG entra in <b>una sola</b> famiglia: le regole si applicano nell'ordine della tabella
e vale la prima che corrisponde (B1-B7 per C1-bis, L1-L7 per C1). Le regole sono nel codice
(<code>visibilita_pa/products/pvl/exemptions.py</code>, <code>FAMILY_SQL</code> e <code>FAMILIES</code>); un test
verifica che ogni famiglia abbia uno stato. CIG senza famiglia: {e(summary.get('unassigned', 0))}.</p>
<div class="tbl"><table class="rt"><thead><tr><th>famiglia</th><th>cluster</th><th>come si riconosce</th>
<th class="num">CIG</th><th>stato proposto</th><th>ipotesi</th></tr></thead><tbody>{fam_rows}</tbody></table></div>
<p><b>Stati.</b> Lo stato è assegnato alla famiglia intera, in base alle ipotesi di esenzione E1-E15 che la
riguardano e alla forza delle loro fonti. Le proposte famiglia per famiglia sono motivate in
<code>decisions/pvl-0.2.md</code> (D1-D9).</p>
<div class="tbl"><table class="rt"><thead><tr><th>stato</th><th>significato</th><th class="num">CIG</th>
<th class="num">quota</th><th>si comunica come violazione?</th></tr></thead><tbody>{status_rows}</tbody></table></div>
<p class="small muted">Oggi nessuna famiglia è «esente [V]»: le esenzioni proposte poggiano tutte su un passaggio
interpretativo.</p>

<h3 id="ipotesi">Le ipotesi di esenzione E1-E15</h3>
<p class="small">Livelli delle affermazioni: <b>[V]</b> letto da noi nel testo ufficiale, archiviato con sha256 in
<code>normativa/prove/</code>; <b>[I]</b> nostra interpretazione di testi [V], da validare; <b>[R]</b> riferito da
una fonte secondaria o dedotto dai dati, non riscontrato in un testo ufficiale. Inventario completo, con le fonti:
<code>normativa/ESENZIONI-PVL.md</code>. «Allegato I» è l'Allegato I della del. ANAC 263/2023.</p>
<div class="tbl"><table class="rt"><thead><tr><th>codice</th><th>esenzione</th><th>che cosa esenterebbe</th>
<th>base giuridica</th><th>come si riconosce nei dati</th><th>livello</th><th>dove si applica</th></tr></thead>
<tbody>{hyp_rows}</tbody></table></div>
<p class="small muted">I comunicati ANAC citati regolano come si acquisisce il CIG e come si trasmettono i dati;
non esentano espressamente dalla pubblicità legale. Il com. 10/1/2024 afferma anzi che il codice «non prevede
ipotesi di deroga o di esenzione» dalla digitalizzazione per fattispecie o soglie. Le esenzioni proposte nascono
dall'elenco chiuso dell'Allegato I letto insieme alle norme del codice: è questa la nostra interpretazione [I].</p>

<h2 id="limiti">Limiti</h2>
<ul>
<li><b>Stati proposti.</b> Famiglie e stati sono proposte del progetto (<code>decisions/pvl-0.2.md</code>). La
validazione giuridica si farà in un unico passaggio con un giurista alla fine delle analisi (ROADMAP R2.5). La
pagina è pubblica per decisione del 18/11/2026, con gli stati dichiarati come proposti.</li>
<li><b>Un'interpretazione regge la gran parte delle esenzioni.</b> «Fuori dall'Allegato I, nessun obbligo di
avviso» sostiene {it(bys.get('exempt_interpretation', 0))} CIG ({pct(bys.get('exempt_interpretation', 0), total)}%).
Se il giurista non la confermasse, questi CIG tornerebbero in discussione.</li>
<li><b>Non decidibile dal mirror</b> ({it(bys.get('not_decidable', 0))} CIG) vuol dire che gli open data non
hanno il campo che servirebbe per decidere: non c'è un indicatore dei contratti esclusi (E4, E5), una procedura
senza esito può non essere ancora arrivata all'avviso dovuto (E7, E8), per i settori speciali i testi indicano
direzioni diverse (E9), per le modifiche non sappiamo se il link è richiesto (E12). Questi CIG non sono né esenti
né irregolari.</li>
<li><b>Difetto di sistema (avvio PCP)</b> ({it(bys.get('system_defect', 0))} CIG): nei mesi di gennaio e febbraio
2024 gli avvisi senza link sono il 55-58%; da marzo 2024 scendono all'1,5-4%. Un salto simile in un mese indica un
cambiamento della piattaforma al passaggio da SIMOG alla PCP, non il comportamento di migliaia di enti. Non è
un'esenzione (nessuna fonte esenta dal link) e non si attribuisce ai singoli enti. Il confine dell'1/3/2024 è
empirico. Anche la famiglia B4 (affidamenti diretti da 5.000 € senza avviso) cade al 99% tra gennaio e marzo 2024:
la proposta è di trattarla allo stesso modo, ma oggi la pagina la mostra ancora come candidata (si vede
scomponendo per mese).</li>
<li><b>Solo ciò che è negli open data.</b> Un CIG assente dal mirror non è misurabile; C1-bis significa che
<i>nel mirror</i> non c'è un avviso PVL per quel CIG, e va confermato sulla PVL prima di qualunque uso.</li>
<li>Il tipo di ente è dedotto dal nome della stazione appaltante (il mirror non ha un campo per la natura
giuridica) ed è indicativo.</li>
</ul>

<h2 id="non-significa">Che cosa NON significa</h2>
<ul>
<li>Una <b>non conformità candidata non è una violazione accertata.</b> Vuol dire che nei dati non abbiamo trovato
nessuna ragione legittima dell'assenza. Prima di ogni uso serve la verifica a campione sulla PVL e sugli atti
(almeno un CIG per mese) e la validazione giuridica. Per esempio, il 99,6% della famiglia B6 non ha un esito: può
trattarsi di procedure mai avviate o di appalti specifici di un sistema dinamico, il cui bando è sull'istitutivo
(E15).</li>
<li>«Esente per nostra interpretazione» non vuol dire che la legge esenti con certezza: è la lettura che
proponiamo al giurista.</li>
<li>La pagina non giudica singoli enti, non contiene nomi di enti o di persone e non è stata usata per
comunicazioni agli enti.</li>
</ul>

<h2 id="scarica">Scarica i dati</h2>
<p>Cubo aggregato <b>famiglia × stato × mese di pubblicazione</b> (con il cluster), somma del cubo della
dashboard su procedura, classe d'importo, tipo di ente e regione. Colonne: <code>outcome</code>,
<code>family</code>, <code>status</code>, <code>pub_month</code>, <code>cigs</code>, <code>awarded</code>,
<code>no_result</code>. Nessun nome di ente. Il JSON ha le stesse righe più metadati (run, metodo, licenza,
sha256 dell'ingresso).</p>
<div class="tbl"><table class="rt"><thead><tr><th>file</th><th class="num">righe</th><th class="num">byte</th>
<th>sha256</th></tr></thead><tbody>{dl_rows}</tbody></table></div>
<p class="small muted">Verifica: <code>sha256sum {DOWNLOAD_STEM}.csv {DOWNLOAD_STEM}.json</code>.</p>

<h2 id="riprodurre">Come riprodurre</h2>
<ul>
<li>Metodo <code>{e(method)}</code> · schema <code>{e(summary.get('schema', ''))}</code> · run
<code>{RUN_ID}</code> · codice della pagina <code>{e(commit)}</code> (repo <code>{CODE_REPO}</code>).</li>
<li>Ingresso: <code>cube.csv</code> sha256 <code>{e(cube_sha)}</code>; parquet del livello 0 sha256
<code>{e(inputs.get('level0', {}).get('sha256', ''))}</code>; {e(inputs.get('cig_files', ''))} file CIG.</li>{man}
<li>Il run <code>{RUN_ID}</code> (cubo completo, scomposizioni, query eseguite in <code>queries.sql</code>,
manifest con gli sha256) è destinato al repo dati <code>{DATA_REPO}</code>, cartella
<code>runs/{RUN_ID}/</code>, che diventa pubblico a fine della controprova in corso (decisione del 24/11/2026).</li>
</ul>
<pre>.venv/bin/python -m visibilita_pa.products.pvl.level0
.venv/bin/python -m visibilita_pa.products.pvl.exemptions
.venv/bin/python -m visibilita_pa.dashboards.exemptions --data lavoro/pvl-exemptions --out build/exemptions.html \\
    --commit {e(commit)} --generated {e(generated)}
.venv/bin/python tools/release/export_runs.py --only {RUN_ID}</pre>
<p class="small muted">Stessi ingressi, stesso commit e stessa data producono la stessa pagina e gli stessi file
scaricabili, byte per byte (un test lo verifica).</p>

<h2 id="licenza">Licenza</h2>
<p>Dati e testi di questa pagina: <b>CC BY 4.0</b>, citando «Transparency Monitor». Dati di origine: open data
ANAC. Pagina generata il <b>{e(gen_it)}</b>; dati del run elaborati il 5/11/2026.</p>
</section>"""
    return intro, after


PAGE = r"""<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Esenzioni PVL</title>
<link rel="icon" href="data:,">
<style>
:root{--bg:#f7f6f2;--fg:#1d1c19;--muted:#615f57;--card:#fff;--line:#e2dfd6;--accent:#1f5fa8;--chip:#eceae3;
--notice:#f1ead8;--notice-line:#b9a36a;color-scheme:light;
--s-exempt_verified:#2e7d4f;--s-exempt_interpretation:#7fae8f;--s-system_defect:#8c7ab8;--s-not_decidable:#b9a36a;
--s-candidate_non_compliance:#b8432f}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#171613;--fg:#ecebe6;--muted:#a7a49a;
--card:#211f1c;--line:#3a3833;--accent:#82b4ec;--chip:#2c2a26;--notice:#2a261c;--notice-line:#8a7a4c;
--s-exempt_verified:#5cbf86;--s-exempt_interpretation:#8fc3a0;
--s-system_defect:#a796d6;--s-not_decidable:#d2bd7f;--s-candidate_non_compliance:#e8775f;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#171613;--fg:#ecebe6;--muted:#a7a49a;--card:#211f1c;--line:#3a3833;--accent:#82b4ec;
--chip:#2c2a26;--notice:#2a261c;--notice-line:#8a7a4c;--s-exempt_verified:#5cbf86;--s-exempt_interpretation:#8fc3a0;
--s-system_defect:#a796d6;--s-not_decidable:#d2bd7f;--s-candidate_non_compliance:#e8775f;color-scheme:dark}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 "IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:var(--accent)}
.wrap{max-width:1120px;margin:0 auto;padding-block:20px 48px;padding-left:max(16px,env(safe-area-inset-left,0px));
padding-right:max(16px,env(safe-area-inset-right,0px))}
h1{font-size:24px;margin:0 0 4px;text-wrap:balance}h2{font-size:18px;margin:30px 0 8px}h3{font-size:16px;margin:22px 0 6px}
.muted{color:var(--muted)}.small{font-size:13px}
.notice{background:var(--notice);border:1px solid var(--notice-line);border-radius:8px;padding:10px 12px;margin:12px 0;font-size:14px}
.toc{display:flex;flex-wrap:wrap;gap:4px 14px;margin:6px 0 4px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:14px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;cursor:pointer;min-width:0}
.card .n{font-size:22px;font-weight:700;font-variant-numeric:tabular-nums}.card .l{font-size:13px;color:var(--muted)}
.card i,.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:middle;flex:none}
.controls{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0}
select,button{font:inherit;padding:4px 8px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--fg);max-width:100%}
.crumbs{display:flex;flex-wrap:wrap;gap:6px}
.crumb{background:var(--chip);border-radius:999px;padding:2px 10px;font-size:13px;cursor:pointer;border:0;color:var(--fg)}
.crumb::after{content:" ×";color:var(--muted)}
.tbl{overflow-x:auto;max-width:100%}table{border-collapse:collapse;width:100%;background:var(--card);font-size:14px}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
#tbody td{vertical-align:middle}
th{font-weight:600;color:var(--muted);font-size:12.5px;letter-spacing:.03em;text-transform:uppercase}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tr.row{cursor:pointer}tr.row:hover td{background:var(--chip)}
.stack{display:flex;height:12px;min-width:120px;border-radius:3px;overflow:hidden;background:var(--chip)}
.stack span{display:block;height:100%}
.months{display:flex;align-items:flex-end;gap:2px;height:110px;margin:8px 0 2px;overflow-x:auto}
.months div{flex:1 0 12px;display:flex;flex-direction:column-reverse;cursor:pointer}
.months span{display:block}
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:13px;color:var(--muted)}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:middle}
code,pre{font-family:"IBM Plex Mono",ui-monospace,Consolas,monospace;font-size:12.5px}
code{overflow-wrap:anywhere}
pre{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px;overflow-x:auto}
.doc{border-top:1px solid var(--line);margin-top:36px}
.doc p,.doc li{max-width:80ch}.doc ul{padding-left:20px}.doc li{margin:4px 0}
.doc table{font-size:13.5px}.rt td{overflow-wrap:anywhere}
@media (max-width:700px){
 .rt thead{display:none}.rt,.rt tbody,.rt tr,.rt td{display:block;width:100%}
 .rt tr{border-bottom:2px solid var(--line);padding:6px 0}
 .rt td{border:0;padding:3px 8px;text-align:left}
 .rt td.num{text-align:left;white-space:normal}
 .rt td[data-l]::before{content:attr(data-l);display:block;font-size:11.5px;color:var(--muted);text-transform:uppercase;letter-spacing:.03em}
 #thead th:nth-child(n+2),#tbody td:nth-child(n+2){padding-left:4px;padding-right:4px}
 .stack{min-width:70px}
}
</style>
</head>
<body>
<div class="wrap">
<h1>Esenzioni PVL: perché mancano avviso o link</h1>
<p class="muted">CIG pubblicati dal 2024 senza avviso di pubblicità legale (C1-bis) o con avviso ma senza link ai
documenti di gara (C1), divisi in famiglie, ognuna con lo stato di esenzione proposto. Clicca una riga, una scheda o
un mese per filtrare; clicca un filtro per toglierlo.</p>
__INTRO__
<div class="cards" id="cards"></div>
<div class="legend" id="legend"></div>
<h2>Andamento per mese di pubblicazione</h2>
<div class="months" id="months"></div><div class="small muted" id="monthsAxis"></div>
<h2>Scomposizione</h2>
<div class="controls"><label>raggruppa per <select id="dim"></select></label>
<label>misura <select id="measure"><option value="cigs">CIG</option><option value="awarded">di cui aggiudicati</option>
<option value="no_result">di cui senza esito</option></select></label>
<div class="crumbs" id="crumbs"></div></div>
<div class="tbl"><table><thead><tr id="thead"></tr></thead><tbody id="tbody"></tbody></table></div>
__SECTIONS__
</div>
<script>
const D = __DATA__;
const L = D.labels, DI = Object.fromEntries(D.dims.map((d,i)=>[d,i])), MI = Object.fromEntries(D.measures.map((m,i)=>[m,D.dims.length+i]));
const STATUS_ORDER = ["exempt_verified","exempt_interpretation","system_defect","not_decidable","candidate_non_compliance"];
let filters = {}, groupBy = "family", measure = "cigs";
const fmt = n => n.toLocaleString("it-IT", {useGrouping: "always"});
const pct = (a, b) => (b ? 100 * a / b : 0).toLocaleString("it-IT", {minimumFractionDigits: 1, maximumFractionDigits: 1});
const lab = (d,v) => (L[d] && L[d][v]) || v || "(vuoto)";
const val = (r,d) => D.dict[d][r[DI[d]]];
function rows(){ return D.rows.filter(r => Object.entries(filters).every(([d,v]) => val(r,d) === v)); }
function sumBy(rs, d){ const m = new Map(); for (const r of rs){ const k = val(r,d); const s = m.get(k) || {t:0, st:{}};
  const x = r[MI[measure]]; s.t += x; const st = val(r,"status"); s.st[st] = (s.st[st]||0) + x; m.set(k,s);} return m; }
function stack(st, t){ return '<div class="stack">' + STATUS_ORDER.filter(s=>st[s]).map(s =>
  `<span style="width:${100*st[s]/t}%;background:var(--s-${s})" title="${lab("status",s)}: ${fmt(st[s])}"></span>`).join("") + "</div>"; }
function setFilter(d,v){ filters[d] = v; if (groupBy === d){ const nx = D.dims.find(x => !(x in filters)); if (nx) groupBy = nx; } render(); }
function render(){
  const rs = rows(), tot = rs.reduce((a,r)=>a+r[MI[measure]],0);
  const bys = sumBy(rs,"status");
  document.getElementById("cards").innerHTML = `<div class="card" onclick="filters={};render()"><div class="n">${fmt(tot)}</div><div class="l">totale nella selezione</div></div>` +
    STATUS_ORDER.map(s => { const x = (bys.get(s)||{t:0}).t; return `<div class="card" onclick='setFilter("status","${s}")'><div class="n">${fmt(x)}</div>
    <div class="l"><i style="background:var(--s-${s})"></i>${lab("status",s)} · ${pct(x,tot)}%</div></div>`; }).join("");
  document.getElementById("legend").innerHTML = STATUS_ORDER.map(s => `<span><i style="background:var(--s-${s})"></i>${lab("status",s)}</span>`).join("");
  const bm = sumBy(rs,"pub_month"), months = [...bm.keys()].sort(), mx = Math.max(1,...[...bm.values()].map(x=>x.t));
  document.getElementById("months").innerHTML = months.map(m => { const s = bm.get(m); return `<div title="${m}: ${fmt(s.t)}" onclick='setFilter("pub_month","${m}")'>` +
    STATUS_ORDER.filter(k=>s.st[k]).map(k => `<span style="height:${100*s.st[k]/mx}px;background:var(--s-${k})"></span>`).join("") + "</div>"; }).join("");
  document.getElementById("monthsAxis").textContent = months.length ? `${months[0]} … ${months[months.length-1]} (${months.length} mesi)` : "";
  const sel = document.getElementById("dim");
  sel.innerHTML = D.dims.filter(d => !(d in filters)).map(d => `<option value="${d}" ${d===groupBy?"selected":""}>${L.dims[d]}</option>`).join("");
  document.getElementById("crumbs").innerHTML = Object.entries(filters).map(([d,v]) =>
    `<button class="crumb" onclick='delete filters["${d}"];render()'>${L.dims[d]}: ${lab(d,v)}</button>`).join("");
  const g = sumBy(rs, groupBy), keys = [...g.keys()].sort((a,b) => groupBy==="pub_month" ? a.localeCompare(b) : g.get(b).t - g.get(a).t);
  const basis = groupBy === "family";
  document.getElementById("thead").innerHTML = `<th>${L.dims[groupBy]}</th>${basis?"<th>ipotesi</th>":""}<th class="num">${document.getElementById("measure").selectedOptions[0].text}</th><th class="num">%</th><th>composizione per stato</th>`;
  document.getElementById("tbody").innerHTML = keys.map(k => { const s = g.get(k); return `<tr class="row" onclick='setFilter("${groupBy}",${JSON.stringify(k)})'>
    <td>${lab(groupBy,k)}</td>${basis?`<td class="small muted">${L.basis[k]||""}</td>`:""}<td class="num">${fmt(s.t)}</td><td class="num">${pct(s.t,tot)}</td><td>${stack(s.st,s.t)}</td></tr>`; }).join("");
}
document.getElementById("dim").onchange = e => { groupBy = e.target.value; render(); };
document.getElementById("measure").onchange = e => { measure = e.target.value; render(); };
render();
</script>
</body>
</html>
"""


def build(data: Path, out: Path, commit: str, generated: str = "", manifest: Path | None = None,
          level0: Path | None = None) -> Path:
    d = load(data)
    cube_sha = sha256_file(data / "cube.csv")
    files = write_downloads(data, out.parent, d["summary"].get("method_version", ""), cube_sha)
    intro, sections = doc_sections(d["summary"], cube_sha, files, commit, generated, read_json(manifest),
                                   read_json(level0), month_span(d["dict"]["pub_month"]))
    blob = json.dumps(d, ensure_ascii=False, separators=(",", ":"), sort_keys=True).replace("</", "<\\/")
    out.parent.mkdir(parents=True, exist_ok=True)
    page = PAGE.replace("__INTRO__", intro).replace("__SECTIONS__", sections).replace("__DATA__", blob)
    out.write_text(page, encoding="utf-8")
    return out


def main(argv=None) -> int:
    root = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=root / "lavoro" / "pvl-exemptions")
    ap.add_argument("--out", type=Path, default=root / "build" / "exemptions.html")
    ap.add_argument("--commit", default="unknown")
    ap.add_argument("--generated", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                    help="date shown as page generation date (default: today, UTC)")
    ap.add_argument("--manifest", type=Path,
                    default=root / "lavoro" / "release" / "2026-11" / "runs" / RUN_ID / "manifest.json")
    ap.add_argument("--level0", type=Path, default=root / "lavoro" / "pvl-level0" / "summary.json",
                    help="summary.json of the level 0 run (what is already excluded before the exemptions)")
    a = ap.parse_args(argv)
    print(build(a.data, a.out, a.commit, a.generated, a.manifest, a.level0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
