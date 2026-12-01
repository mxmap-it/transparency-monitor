# indicepa-expand — enti che dovrebbero stare in IndicePA

Stazioni appaltanti presenti nel registro ANAC (dati L. 190/2012) ma assenti da IndicePA. Per ciascuna il dataset
dice se, secondo il criterio del metodo `indicepa-expand-extension-0.1`, dovrebbe essere iscritta in IndicePA e
perché, oppure perché no. Pagina pubblica con elenco ricercabile:
https://visibilita.51-158-36-151.sslip.io/public/indicepa-expand/

Classificazione **proposta**, in attesa della validazione giuridica: non è un accertamento di violazione.

## Dati

Run [`runs/indicepa-expand-extension-2026-11/`](runs/indicepa-expand-extension-2026-11/):

| file | contenuto |
|---|---|
| `extension.csv` | enti inclusi (dovrebbero stare in IndicePA), con motivo, livello e basi normative |
| `not-included.csv` | organizzazioni non incluse, con il motivo |
| `extension.json` | entrambi gli elenchi, conteggi, etichette italiane dei codici |
| `manifest.json` | sha256 di ogni file e dei database di ingresso, comando di generazione, commit del codice |
| `README.md` | conteggi, colonne, sha256 |

Solo organizzazioni: le persone fisiche sono escluse; nessuna PEC, email o nome di persona.

## Criterio (in breve)

Inclusi, in quest'ordine di prova:

1. **controllo pubblico** dal censimento MEF delle partecipazioni 2023 (tipo di controllo dichiarato o quote
   dirette pubbliche oltre il 50%, quotate escluse): d.lgs. 33/2013 art. 2-bis c.2 lett. b; per le società,
   iscrizione in IPA ai sensi dell'art. 2 c.2 lett. c del CAD. Livello «confermato» se il sito dell'ente
   conferma il controllo pubblico, altrimenti «misurato»;
2. **amministrazione pubblica per categoria** (enti pubblici non economici, amministrazioni pubbliche, comuni,
   unioni di comuni, scuole, enti ospedalieri): d.lgs. 33/2013 art. 2-bis c.1, art. 1 c.2 d.lgs. 165/2001,
   iscrizione in IPA obbligatoria (art. 6-ter e art. 2 c.2 lett. a CAD). Inferenza dalla categoria: «candidato»;
3. **ente pubblico economico**: d.lgs. 33/2013 art. 2-bis c.2 lett. a; base dell'iscrizione in IPA da verificare.

Non inclusi: società quotate, partecipazioni pubbliche di minoranza (art. 2-bis c.3), soggetti di diritto privato
senza prova di controllo pubblico, natura giuridica non determinabile, enti cessati, enti già in IPA.

Il metodo completo è in `METODO.md` del repository del codice, sezione «Estensione di IndicePA».

## Come riprodurre

Il codice è in questo stesso repository (`mxmap-it/transparency-monitor`), un livello sopra `data/`.

1. Fare il checkout del commit indicato in `manifest.json` (`code.commit`).
2. Mettere i due database di ingresso ai percorsi elencati in `manifest.json` (`generation.inputs`) e
   controllarne lo sha256:
   - `lavoro/indicepa-expand/expand.sqlite` (anagrafe ricostruita degli enti fuori IPA);
   - `lavoro/at-map/cross-pvl-2026-11.sqlite` (mappa delle sezioni AT dai link PVL).
3. Eseguire, dalla radice del repository del codice:

   ```
   .venv/bin/python tools/indicepa_expand/export_extension.py
   ```

   oppure, per scrivere altrove: `--out <cartella>` (e `--db`, `--at-db` per altri percorsi degli ingressi).
4. Confrontare gli sha256 dei file prodotti con quelli di `manifest.json`: con gli stessi ingressi coincidono,
   perché i file non contengono la data di esecuzione (`generated` è l'ultima osservazione del database).

## Licenza

CC BY 4.0 — citare «Transparency Monitor».
