# PVL: stato di esenzione per CIG e verifica A4 (1/12/2026)

**Stato: uso interno, non validato.** Famiglie e stati sono quelli del 5/11. Sono proposte in attesa di decisione
([`decisions/pvl-0.2.md`](../../../decisions/pvl-0.2.md)) e di validazione giuridica (R2.5): non sono accertamenti di
violazione. Nessun nome di ente. I codici fiscali di persone fisiche sono oscurati (`redacted_natural_person`).

- **Codice:** `visibilita_pa/products/pvl/exemptions.py` (metodo `pvl-0.1+exemptions-0.2`) e `tools/pvl/a4_sample.py`.
- **Test:** `tests/test_pvl_exemptions.py`, `tests/test_pvl_a4.py`.
- **Metodo:** METODO.md, sezione «Esenzioni per CIG, verifica A4, C7 e C9, versione exemptions-0.2».
- **Rete:** nessuna. A4 usa solo il mirror locale: niente API della scheda CIG, niente Superset.
- **Data della cartella:** è quella di generazione (1/12, 23:25-23:42 ora di Roma). Il piano indicava `2026-12-02`.

## Rigenerare (sul server, come mxmap.it)
```
nice .venv/bin/python -m visibilita_pa.products.pvl.exemptions --level0 lavoro/pvl-level0/cig_level0.parquet \
  --out esiti/pvl-exemptions/2026-12-01 --threads 2 --memory 4GB \
  --compare-level0 lavoro/release/2026-11/runs/pvl-level0-2026-11/cig_level0.parquet \
  --expect esiti/pvl-exemptions/2026-11-05/summary.json
nice .venv/bin/python tools/pvl/a4_sample.py --cig-status esiti/pvl-exemptions/2026-12-01/cig_status.parquet \
  --out esiti/pvl-exemptions/2026-12-01 --level0-summary lavoro/pvl-level0/2026-11-r1/summary.json
```
Durata: circa 4 minuti per le esenzioni con il confronto, 2-3 minuti per A4, che rilegge 4,9 GB di risposte archiviate.

## File
| file | in git | contenuto |
|---|---|---|
| `cig_status.parquet` | sì | una riga per CIG C1-bis o C1 (796.826): `cig`, `entity_cf` (CF grezzo della stazione appaltante), `entity_id` (ente aggregato, office-aggregation-0.4), `entity_relation` (`self`, `office`, `office_parent_outside`, `autonomous`), `in_perimeter` (perimetro del Monitor), `outcome`, `family`, `status`, `hypothesis` (ipotesi E1-E15 di `normativa/ESENZIONI-PVL.md`), `pub_month` |
| `summary.json` | sì | totali, conteggi per famiglia e per stato, blocco `cig_status`, sha256 degli ingressi, esito di `--expect` (`reproduces`) |
| `level0_difference.json` | sì | differenza dichiarata fra i due parquet del livello 0 (d64078b3 e 760adca4) e fra i due `cig_status` |
| `a4_sample.csv`, `a4_summary.json` | sì | verifica A4: 97 CIG, esito e prove per CIG; tassi di conferma con intervallo di Wilson; sha256 degli ingressi |
| `families.csv`, `signals.csv`, `queries.sql` | sì | come il 5/11; `queries.sql` contiene anche le query di `cig_status` |
| `cube.csv`, `dim_*.csv` | no | identici al 5/11. `cube.csv` ha lo stesso sha256 `99b4383a…2365`. `dim_pvl_schemas.csv` ha le stesse righe, ma le righe a pari merito sono in un altro ordine |

## Numeri: uguali al cubo del 5/11 (parquet d64078b3)
| stato | CIG | di cui nel perimetro del Monitor |
|---|---:|---:|
| non conformità candidata (B4, B6, L5, L6) | 114.304 | 107.811 |
| difetto di sistema (L1) | 76.064 | 72.019 |
| esente per interpretazione [I] (B1, B2, L2) | 487.084 | 467.287 |
| non decidibile (B3, B5, B7, L3, L4, L7) | 119.374 | 109.051 |
| **totale** | **796.826** | **756.168** |

- **C1-bis:** 474.081 esenti (B1 + B2), 115.059 non decidibili (B3 + B5 + B7), 60.785 candidate.
- **C1:** 13.003 esenti, 4.315 non decidibili, 76.064 difetto di sistema, 53.519 candidate (L5 + L6).
- **Perimetro del Monitor.** C1-bis 619.241 e C1 136.927, come `build/real/run.json` del 1/12: gli enti aggregati
  riproducono il Monitor.
- **Aggregazione:** 55.037 CIG di uffici contati nell'ente padre, 2.787 CIG di enti autonomi, 739.002 CIG di enti a sé.
  Sono 19.379 codici fiscali, che diventano 17.767 enti aggregati. Le righe di persone fisiche sono 19.
- **Controllo `--expect`** contro `2026-11-05/summary.json`: totali, stati, famiglie e CIG senza famiglia sono uguali.

## Differenza dichiarata: parquet 760adca4
Il parquet pubblicabile (`lavoro/release/2026-11/runs/pvl-level0-2026-11/`, sha256 `760adca4…03ac`) ha gli stessi
3.734.844 CIG e le stesse colonne del file di lavoro d64078b3. Differiscono solo `entity_id` e `entity_name` in
38 righe: le stazioni appaltanti persone fisiche, oscurate nell'export. Ricalcolato sul 760adca4, `cig_status` è
identico, con lo stesso sha256 `e6d861bf…3505`. Nessun CIG cambia famiglia, stato o ente.

## Verifica A4 (campione di 97 CIG, seme `a4-2026-12`)
Il campione prende un CIG per famiglia candidata e per mese di pubblicazione: 97 celle. Le prove vengono solo dal
mirror locale:
- tutte le versioni del CIG;
- le aggiudicazioni;
- l'estratto `link_cig.csv`;
- le 3.121 risposte grezze dell'API PVL archiviate (4,9 GB), con lo sha256 ricalcolato su ognuna: nessuna difforme,
  nessuna mancante.

| famiglia | candidati | campione | confermati | tasso | Wilson 95% | altri esiti |
|---|---:|---:|---:|---:|---|---|
| B4 affidamento diretto ≥ 5.000 € | 14.159 | 8 | 8 | 100% | 67,6-100% | — |
| B6 procedura con bando | 46.626 | 31 | 1 | 3,2% | 0,6-16,2% | 9 SDA (8 `CONSIP_FARMACI`), 21 senza esito né aggiudicazione |
| L5 scheda AD senza link | 4.256 | 29 | 29 | 100% | 88,3-100% | — |
| L6 solo esito sotto soglia | 49.263 | 29 | 25 | 86,2% | 69,4-94,5% | 4 SDA (`CONSIP_FARMACI`) |
| **totale** | 114.304 | **97** | **63** | **64,9%** | 55,1-73,7% | 13 SDA, 21 senza esito |

- **Estrazione.** Nessun CIG del campione è sfuggito all'estrazione: nessun C1-bis compare come lotto di un avviso
  archiviato, e nessun C1 ha il link in un avviso grezzo.
- **B6 dal solo mirror non regge.** 30 casi su 31 sono appalti specifici di un sistema dinamico, oppure procedure
  senza esito e senza aggiudicazione, che potrebbero non essere mai partite. B6 resta candidata solo con una
  verifica che il mirror non permette (decisione D5).
- **Stima pesata per mese.** È indicativa, perché c'è un caso per strato: B4 14.159, B6 269, L5 4.256, L6 38.495 CIG
  confermabili.
