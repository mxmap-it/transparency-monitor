"""Coda di lavoro per i contributori, generata dai buchi nei dati (decisione di Fabio, 13/12/2026).

    python pipeline/queue.py --data build/real/run.json [--batch 25] [--out research/queue]

Oggi una sola famiglia di compiti, quella approvata per partire (D-A): **i negativi da ricontrollare**. Sono gli enti
per cui il Monitor non ha trovato la sezione «Amministrazione trasparente» (`at_not_measured`): un agente esterno la
cerca e riporta che cosa ha trovato, con le prove. Il risultato non diventa un verdetto da solo (D-B): è una
segnalazione che la pipeline riverifica.

Un file per compito, `research/queue/<task_id>.md`, con `--batch` enti per compito raggruppati per regione
(ordine stabile: stesso run, stessi compiti). La coda si rigenera a ogni esecuzione, tranne i compiti presi: finché il
claim in `research/claims/` vale (14 giorni dalla data scritta nel file, oppure risultati già consegnati in
`research/results/`) il file del compito resta com'è e i suoi enti non finiscono in altri compiti.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAMILY = "at-negative-recheck"
RESULT_COLUMNS = ("entity_id", "found", "at_url", "home_url", "how_found", "body_sha256", "checked_at", "agent",
                  "notes")
CLAIM_DAYS = 14  # research/README.md: un claim senza risultati dopo 14 giorni è libero


def slug(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
    return s[:40] or "na"


def negatives(run: dict) -> list[dict]:
    out = []
    for e in run.get("entities", []):
        at = e.get("at") or {}
        if at.get("status") == "at_not_measured":
            out.append({"entity_id": e["entity_id"], "name": e.get("name") or "", "region": e.get("region") or "",
                        "category": e.get("category") or "",
                        "why": ((at.get("discovery") or {}).get("outcome") or at.get("outcome") or "")})
    return sorted(out, key=lambda x: (x["region"], x["category"], x["entity_id"]))


def batches(rows: list[dict], size: int) -> list[tuple[str, list[dict]]]:
    groups: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        groups.setdefault(r["region"], []).append(r)
    out = []
    for region, members in groups.items():
        for i in range(0, len(members), size):
            chunk = members[i:i + size]
            h = hashlib.sha256("|".join(m["entity_id"] for m in chunk).encode()).hexdigest()[:8]
            out.append((f"{FAMILY}-{slug(region)}-{h}", chunk))
    return out


def claim_date(text: str) -> date | None:
    """La data più recente scritta nel claim (AAAA-MM-GG o GG/MM/AAAA)."""
    found = [(y, m, d) for y, m, d in re.findall(r"\b(\d{4})-(\d{1,2})-(\d{1,2})", text)]
    found += [(y, m, d) for d, m, y in re.findall(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", text)]
    dates = []
    for y, m, d in found:
        try:
            dates.append(date(int(y), int(m), int(d)))
        except ValueError:
            pass
    return max(dates, default=None)


def active_claims(claims: Path, results: Path, today: date) -> set[str]:
    """Compiti presi e non scaduti. Un claim senza data leggibile vale: lo si toglie a mano."""
    out = set()
    for p in sorted(claims.glob(f"{FAMILY}-*.md")):
        when = claim_date(p.read_text(encoding="utf-8", errors="replace"))
        if (results / f"{p.stem}.csv").exists() or when is None or today - when <= timedelta(days=CLAIM_DAYS):
            out.add(p.stem)
    return out


def task_entities(path: Path) -> set[str]:
    """Gli entity_id della tabella «Enti» di un compito già scritto."""
    table = path.read_text(encoding="utf-8").partition("\n## Enti\n")[2]
    return set(re.findall(r"^\| ([^|\s]+) \|", table, re.M))


def render(task_id: str, chunk: list[dict], run_id: str) -> str:
    rows = "\n".join(f"| {m['entity_id']} | {m['name']} | {m['category']} | `{m['why'] or '—'}` |" for m in chunk)
    cols = ",".join(RESULT_COLUMNS)
    return f"""# {task_id}

- **Famiglia:** ricontrollo dei negativi AT (`{FAMILY}`)
- **Run di origine:** `{run_id}`
- **Enti:** {len(chunk)}

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/{task_id}.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/{task_id}.csv` con le colonne `{cols}`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
{rows}
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=ROOT / "build" / "real" / "run.json")
    ap.add_argument("--batch", type=int, default=25)
    ap.add_argument("--out", type=Path, default=ROOT / "research" / "queue")
    a = ap.parse_args(argv)
    run = json.loads(a.data.read_text(encoding="utf-8"))
    a.out.mkdir(parents=True, exist_ok=True)
    claimed = active_claims(a.out.parent / "claims", a.out.parent / "results", date.today())
    kept, taken = 0, set()
    for old in a.out.glob(f"{FAMILY}-*.md"):
        if old.stem in claimed:
            kept += 1
            taken |= task_entities(old)
        else:
            old.unlink()
    tasks = batches([r for r in negatives(run) if r["entity_id"] not in taken], max(1, a.batch))
    for task_id, chunk in tasks:
        (a.out / f"{task_id}.md").write_text(render(task_id, chunk, run.get("run_id", "")), encoding="utf-8")
    print(f"{len(tasks)} compiti in {a.out} ({sum(len(c) for _, c in tasks)} enti)"
          + (f"; {kept} compiti presi lasciati com'erano ({len(taken)} enti)" if kept else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
