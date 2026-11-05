# PVL — analisi delle esenzioni di C1-bis e C1 (5/11/2026)

**Stato: uso interno, non validato.** Gli stati di esenzione per famiglia sono proposte in attesa di decisione:
[`decisions/pvl-0.2.md`](../../../decisions/pvl-0.2.md). Ipotesi e fonti:
[`normativa/ESENZIONI-PVL.md`](../../../normativa/ESENZIONI-PVL.md). Nessun nome di ente.

Codice: `visibilita_pa/products/pvl/exemptions.py` (metodo `pvl-0.1+exemptions-0.1`). Test:
`tests/test_pvl_exemptions.py`. Nessuna richiesta di rete; circa 25 secondi sul server.

Rigenerare, sul server:
```
.venv/bin/python -m visibilita_pa.products.pvl.exemptions          # -> lavoro/pvl-exemptions/
.venv/bin/python -m visibilita_pa.dashboards.exemptions --commit $(git rev-parse --short HEAD)   # -> build/exemptions.html
```
Ingresso del livello 0: sha256 in `summary.json`. Tutte le query, nell'ordine, in `queries.sql`.

## File
| file | contenuto |
|---|---|
| `summary.json` | totali, CIG per famiglia e per stato, sha256 dell'ingresso, CIG senza famiglia (0) |
| `cube.csv` | cubo per la dashboard: cluster × famiglia × stato × procedura × classe d'importo × mese × tipo di ente × regione → CIG, aggiudicati, senza esito (72.375 celle) |
| `families.csv` | per famiglia: CIG, aggiudicati, senza esito, da 40.000 €, importo in milioni (gonfiato dagli accordi quadro: non è spesa) |
| `signals.csv` | conteggi dei singoli segnali di esenzione |
| `dim_*.csv` | scomposizioni a una dimensione per cluster |

## Numeri
| stato proposto | CIG |
|---|---:|
| esente per nostra interpretazione [I] (B1, B2, L2) | 487.084 |
| non decidibile (B3, B5, B7, L3, L4, L7) | 119.374 |
| difetto di sistema, avvio PCP (L1) | 76.064 |
| **non conformità candidata (B4, B6, L5, L6)** | **114.304** |
| totale (C1-bis 649.925 + C1 146.901) | 796.826 |

Per famiglia: B1 468.980 · B2 5.101 · B3 4.227 · B4 14.159 · B5 72.782 · B6 46.626 · B7 38.050 · L1 76.064 ·
L2 13.003 · L3 111 · L4 2.173 · L5 4.256 · L6 49.263 · L7 2.031. Coincidono con la prima analisi di A2 dello
stesso giorno, fatta con uno script poi sostituito da questo modulo.

## Controlli
- Ogni CIG dei due cluster è in una sola famiglia; 0 CIG senza famiglia; le famiglie sommano ai totali del livello 0.
- Due build della dashboard con gli stessi ingressi sono identiche byte per byte (verificato sul server; test
  `test_dashboard_riproducibile`).
- La dashboard è stata controllata con Chromium headless: nessun errore in console, drilldown funzionante,
  nessuno scorrimento orizzontale a 390 px.
