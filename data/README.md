# Transparency Monitor — open data

Feed open data dell**Osservatorio della Pubblicità a valore legale (PVL) e delle sezioni «Amministrazione
trasparente»** delle pubbliche amministrazioni italiane. Questo repository è **il riferimento**: ogni numero
pubblicato dagli osservatori è rigenerabile da qui.

Codice e metodo stanno nello stesso repository, un livello sopra questa cartella (`../METODO.md`,
versionato: ogni run cita la versione del metodo e il commit del codice). Fino al 1/12/2026 i dati stavano in un
repository separato, ora archiviato come `mxmap-it/transparency-monitor-archivio-pilota`.

I file più grandi di un run (sopra qualche decina di MB) non stanno in git: sono allegati alla release GitHub
con lo stesso nome del run, e il `manifest.json` nella cartella del run ne riporta lo sha256.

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
