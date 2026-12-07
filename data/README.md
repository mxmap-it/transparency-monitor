# Transparency Monitor — open data

Feed open data dell**Osservatorio della Pubblicità a valore legale (PVL) e delle sezioni «Amministrazione
trasparente»** delle pubbliche amministrazioni italiane. Questo repository è **il riferimento**: ogni numero
pubblicato dagli osservatori è rigenerabile da qui.

Codice e metodo stanno nello stesso repository, un livello sopra questa cartella (`../METODO.md`,
versionato: ogni run cita la versione del metodo e il commit del codice). Fino al 1/12/2026 i dati stavano in un
repository separato, ora archiviato come `mxmap-it/transparency-monitor-archivio-pilota`.

Tutti i file di un run stanno in git. Un file che supererebbe i 50 MB è **diviso in parti** nell'ordine delle
righe: `level1-part001.csv.gz`, `level1-part002.csv.gz`, ... (ogni parte CSV ha la sua intestazione) oppure
`cig_level0-part001.parquet`, ... Il `manifest.json` riporta sha256, byte e righe di ogni parte e, in `parts`,
l'elenco ordinato delle parti per tabella (decisione del 7/12/2026: niente allegati di release).

## Importare un run

Con il repository clonato (solo libreria standard di Python, DuckDB per il parquet):

```sh
# 1. integrità: dimensione e sha256 di ogni file contro il manifest, nessun file in più
python tools/release/import_run.py verify data/runs/pvl-level1-2026-11
# 2. una tabella divisa in parti → un solo file (CSV con una sola intestazione); controlla le righe col manifest
python tools/release/import_run.py join data/runs/pvl-level1-2026-11 --table level1 --out level1.csv.gz
# 3. tutte le tabelle CSV/JSONL del run in SQLite (colonne come testo; tipi nello schema in schemas/)
python tools/release/import_run.py sqlite data/runs/at-map-2026-11 --out at-map.sqlite
```

Il parquet diviso si legge direttamente, senza ricomporlo:
`duckdb -c "SELECT count(*) FROM read_parquet('data/runs/pvl-level0-2026-11/cig_level0-part*.parquet')"`.
Senza Python, le parti CSV gzip si uniscono a mano tenendo l'intestazione solo della prima:
`(zcat level1-part001.csv.gz; zcat level1-part002.csv.gz | tail -n +2) > level1.csv`.

## Struttura

- `runs/<run_id>/` — un dataset per giro di misura, **immutabile** una volta chiuso; ogni directory ha
  `manifest.json` (sha256 di ogni file, versione dello schema e del metodo, conteggi). Correzioni = nuovo
  `run_id` (es. `2026-12r1`), mai riscrittura.
- `schemas/` — schemi JSON versionati (semver) dei dati pubblicati.
- `series/` — serie storiche longitudinali per ente e per CIG, ricostruibili dai run.
- `changes/` — registro dei cambiamenti: diff di ogni run rispetto al precedente.
- `LATEST` — run_id dell ultimo run pubblicato (puntatore, mai una copia).
- `releases/indicepa-arricchito/AAAA-MM/` — **IndicePA arricchito**, rilascio mensile che unisce i dati per ente dei
  progetti (ponte CF ↔ codice IPA, valori con provenienza, conflitti, discrepanze con IndicePA, indicatori; issue #4).
  Licenza **CC BY-SA 4.0** (`geo_osm.csv`: ODbL 1.0). In git i file piccoli, `manifest.json`, schema e `LEGGIMI.md`;
  i file grandi e `inputs.tar.gz` sono allegati alla release GitHub `indicepa-arricchito-AAAA-MM`.
- [`indicepa-expand.md`](indicepa-expand.md) — enti fuori IndicePA che dovrebbero esserci, e perché: dati in
  `runs/indicepa-expand-extension-2026-12r1/` (metodo 0.5.1, corrente: correzioni delle verifiche del run 0.5),
  `runs/indicepa-expand-extension-2026-12/` (metodo 0.5, sostituito, immutabile) e
  `runs/indicepa-expand-extension-2026-11/` (metodo 0.4, run di confronto), con le istruzioni di riproduzione.

## Licenza

Dati **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/deed.it, testo in `../LICENSE-DATI`) — citare
«Transparency Monitor». Il codice ha la licenza di `../LICENSE`.

## Avvertenza

`runs/2026-11-pilot` è il **pilota** del metodo 1.2.0 su un campione di 223 enti scelto per la diagnosi della
beta: serve a validare il metodo, **non** descrive l universo delle PA italiane.
