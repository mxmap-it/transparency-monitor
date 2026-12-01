# PVL: stato di esenzione per CIG e verifica A4 (1/12/2026; A4 rifatta il 2/12)

**Stato: stati proposti, non validati.** Famiglie e stati sono quelli del 5/11. Sono proposte in attesa di decisione
([`decisions/pvl-0.2.md`](../../../decisions/pvl-0.2.md)) e di validazione giuridica (R2.5): non sono accertamenti di
violazione. Nessun nome di ente. I codici fiscali di persone fisiche sono oscurati (`redacted_natural_person`).

**Pubblicazione.** Questa cartella è nel repository pubblico dal commit `b14e48c` (1/12), compresi i file per CIG con
il codice fiscale dell'ente (`cig_status.parquet`, `a4_sample.csv`). STATE del 6/11 diceva «dati per ente/CIG solo sul
server» fino alla validazione di R1-R8; la decisione del 1/12 sera (`decisions/publication-2026-12-01.md`) riguarda le
pagine di `build/`, non questi file. La storia git non è stata riscritta: se tenerli pubblici o toglierli dal ramo lo
decide Fabio (scheda D2, `decisions/pending-2026-12/d02-c1-totals.md`).

- **Codice:** `visibilita_pa/products/pvl/exemptions.py` (stato per CIG con il metodo `pvl-0.1+exemptions-0.2`) e
  `tools/pvl/a4_sample.py` (verifica A4 rifatta il 2/12 con `exemptions-0.2.1`: nessuno stato cambia).
- **Test:** `tests/test_pvl_exemptions.py`, `tests/test_pvl_a4.py`.
- **Metodo:** METODO.md, sezione «Esenzioni per CIG, verifica A4, C7 e C9, versione exemptions-0.2».
- **Rete:** nessuna. A4 usa solo il mirror locale: niente API della scheda CIG, niente Superset.
- **Data della cartella:** è quella di generazione (1/12, 23:25-23:42 ora di Roma). Il piano indicava `2026-12-02`.
  La verifica A4 è stata rifatta qui il 2/12 (esiti rinominati e tassi corretti, stesso campione): la versione del 1/12
  (`exemptions-0.2`, esito `confirmed`, tasso grezzo 64,9%) è nel commit `b14e48c`.

## Rigenerare (sul server, come mxmap.it)
```
nice .venv/bin/python -m visibilita_pa.products.pvl.exemptions --level0 lavoro/pvl-level0/cig_level0.parquet \
  --out esiti/pvl-exemptions/2026-12-01 --threads 2 --memory 4GB \
  --compare-level0 lavoro/release/2026-11/runs/pvl-level0-2026-11/cig_level0.parquet \
  --expect esiti/pvl-exemptions/2026-11-05/summary.json
nice .venv/bin/python tools/pvl/a4_sample.py --cig-status esiti/pvl-exemptions/2026-12-01/cig_status.parquet \
  --out esiti/pvl-exemptions/2026-12-01 --level0-summary lavoro/pvl-level0/2026-11-r1/summary.json
```
Durata: circa 4 minuti per le esenzioni con il confronto, 3-4 minuti per A4, che rilegge 4,9 GB di risposte archiviate.

## File
| file | in git | contenuto |
|---|---|---|
| `cig_status.parquet` | sì | una riga per CIG C1-bis o C1 (796.826): `cig`, `entity_cf` (CF grezzo della stazione appaltante), `entity_id` (ente aggregato, office-aggregation-0.4), `entity_relation` (`self`, `office`, `office_parent_outside`, `autonomous`), `in_perimeter` (perimetro del Monitor), `outcome`, `family`, `status`, `hypothesis` (ipotesi E1-E15 di `normativa/ESENZIONI-PVL.md`), `pub_month` |
| `summary.json` | sì | totali, conteggi per famiglia e per stato, blocco `cig_status`, sha256 degli ingressi, esito di `--expect` (`reproduces`) |
| `level0_difference.json` | sì | differenza dichiarata fra i due parquet del livello 0 (d64078b3 e 760adca4) e fra i due `cig_status` |
| `a4_sample.csv`, `a4_summary.json` | sì | verifica A4 (schema `visibilita-pa.pvl.a4/0.2`): 97 CIG, esito e prove per CIG; tassi per famiglia con limite basso e alto e intervallo di Wilson; stima stratificata sull'universo; conteggi del mirror su tutti i candidati; sha256 degli ingressi |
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

## Verifica A4 (campione di 97 CIG, seme `a4-2026-12`; rifatta il 2/12)
Il campione prende un CIG per famiglia candidata e per mese di pubblicazione: 97 celle. Le prove vengono solo dal
mirror locale (dati al 1/10/2026):
- tutte le versioni del CIG;
- le aggiudicazioni;
- l'estratto `link_cig.csv`;
- le 3.121 risposte grezze dell'API PVL archiviate (4,9 GB), con lo sha256 ricalcolato su ognuna: nessuna difforme,
  nessuna mancante.

**Esiti.** `unexplained_in_mirror` vuol dire «nessuna spiegazione nel mirror locale». Non è il «confirmed» della
scala di confidenza del Monitor, che richiede una controprova: nel 1/12 si chiamava `confirmed`, nome cambiato per non
confonderli. `unresolved_*` sono casi che il mirror non decide.

**Tassi per famiglia.** Limite basso: solo `unexplained_in_mirror`. Limite alto: anche gli `unresolved_*`.

| famiglia | candidati | campione | senza spiegazione | limite basso (Wilson 95%) | limite alto (Wilson 95%) | altri esiti |
|---|---:|---:|---:|---|---|---|
| B4 affidamento diretto ≥ 5.000 € | 14.159 | 8 | 8 | 100% (67,6-100%) | 100% (67,6-100%) | — |
| B6 procedura con bando | 46.626 | 31 | 1 | 3,2% (0,6-16,2%) | 71,0% (53,4-83,9%) | 9 SDA (8 `CONSIP_FARMACI`), 21 `unresolved_no_outcome` (7 RdO del MePA) |
| L5 scheda AD senza link | 4.256 | 29 | 29 | 100% (88,3-100%) | 100% (88,3-100%) | — |
| L6 solo esito sotto soglia | 49.263 | 29 | 25 | 86,2% (69,4-94,5%) | 86,2% (69,4-94,5%) | 4 SDA (`CONSIP_FARMACI`) |

**Nessun tasso complessivo grezzo.** Il campione ha un CIG per cella famiglia × mese e non è proporzionale alla
popolazione: B6 pesa 31 casi su 97 ma 46.626 CIG su 114.304. La quota grezza (63 su 97, 64,9%, data il 1/12) non
stima l'universo. La stima sull'universo delle 114.304 candidate pesa le famiglie per popolazione, con l'intervallo
MOVER dai Wilson per famiglia:
- **limite basso: 54,6%** (46,2-61,0%);
- **limite alto: 82,2%** (71,3-88,6%);
- pesando anche i mesi (un CIG per cella, nessun intervallo): 50,0% e 76,6%.

**B6 senza esito: le prove del mirror.** I 21 CIG B6 `unresolved_no_outcome` del campione sono tutti perfezionati
(`perfected_on`) e hanno la scadenza delle offerte già passata alla data del mirror (`offer_deadline_passed`): la
procedura risulta avviata, quindi «mai partita» non è l'unica lettura. Il mirror però non dice se la gara è deserta,
revocata, non ancora aggiudicata o se l'avviso manca davvero. Per questo la regola è prudente e non neutrale, e i due
limiti la rendono visibile. 7 dei 21 sono RdO del MePA (`CONSIP_RDO_*`). Su tutti i 46.626 B6 (`mirror_population`):
- 46.626 perfezionati, cioè tutti: il perfezionamento non distingue le procedure;
- 46.446 senza esito né aggiudicazione (99,6%), di cui 45.724 con la scadenza delle offerte passata;
- per gruppo di gara: 20.624 RdO del MePA (44%), 10.206 SDAPA farmaci (22%, E15), 74 altre gare Consip, 15.722 altre.

**Estrazione.** Nessun CIG del campione è sfuggito all'estrazione: nessun C1-bis compare come lotto di un avviso
archiviato, e nessun C1 ha il link in un avviso grezzo.

**Lettura.** Per B4 e L5 il mirror non spiega nessun caso; per L6 spiega solo 4 casi su 29 (SDA). Per B6 il solo
mirror non decide:
fra il 3% e il 71% del campione resta senza spiegazione, e il peso delle RdO del MePA e delle SDAPA farmaci va
chiarito in D5 (`decisions/pvl-0.2.md`) prima di usare B6 verso un ente.
