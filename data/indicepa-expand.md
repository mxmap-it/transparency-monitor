# indicepa-expand — enti che dovrebbero stare in IndicePA

Stazioni appaltanti presenti nel registro ANAC (dati L. 190/2012) ma assenti da IndicePA. Per ciascuna il dataset
dice se, secondo il criterio del metodo `indicepa-expand-extension-0.5.2`, dovrebbe essere iscritta in IndicePA e
perché, oppure perché no: articolazione di un ente (ricondotta all'ente di appartenenza), soppressa o accorpata (con
il successore in IndicePA), cessata, già in IndicePA con un altro codice, quotata, di diritto privato. Pagina pubblica
con ricerca, filtri, grafici e scheda per organizzazione:
https://visibilita.51-158-36-151.sslip.io/public/indicepa-expand/

Classificazione **proposta**, in attesa della validazione giuridica: non è un accertamento di violazione.

## Dati

Run corrente [`runs/indicepa-expand-extension-2026-12r2/`](runs/indicepa-expand-extension-2026-12r2/) (metodo
0.5.2, 2/12/2026): toglie le esclusioni del 1/12 e decide i casi particolari (decisione di Fabio del 2/12). Sostituisce
il run [`runs/indicepa-expand-extension-2026-12r1/`](runs/indicepa-expand-extension-2026-12r1/) (metodo 0.5.1), che a
sua volta correggeva [`runs/indicepa-expand-extension-2026-12/`](runs/indicepa-expand-extension-2026-12/) (metodo
0.5): entrambi restano pubblicati e immutabili. Il run [`runs/indicepa-expand-extension-2026-11/`](runs/indicepa-expand-extension-2026-11/)
(metodo 0.4) resta pubblicato e immutabile ed è il run di confronto.

| file | contenuto |
|---|---|
| `extension.csv` | enti inclusi (dovrebbero stare in IndicePA), con motivo, regola, prova, livello e basi normative |
| `not-included.csv` | organizzazioni non incluse, con il motivo, la regola, la prova e l'ente di riferimento |
| `changes-from-2026-11.csv` | CF il cui motivo cambia rispetto al run 0.4 (motivo vecchio e nuovo, regola) |
| `changes-from-2026-12r1.csv` | righe che cambiano rispetto al run 0.5.1: CF con motivo o ente di riferimento diverso, prima e dopo |
| `extension.json` | tutte le righe, conteggi, etichette italiane dei codici, registro dei motivi |
| `manifest.json` | sha256 di ogni file e degli ingressi, commit del codice, registri dei motivi e delle regole con le fonti |
| `README.md` | conteggi, regole, colonne, fonti, sha256 |

Dati delle fonti pubbliche come sono (dalla 0.5.2): nessuna riga tolta, nessuna denominazione o colonna di fonte
mascherata. Persone fisiche e imprese individuali non sono amministrazioni: stanno tra le non incluse con i motivi
`natural_person` e `individual_enterprise` e fuori dal conteggio delle organizzazioni.

Conteggi del run 0.5.2: 6.933 righe, 6.932 organizzazioni (più 1 impresa individuale); **966 incluse** (controllo
pubblico MEF 725, categoria di PA 199, ente pubblico economico 42); 2.494 articolazioni (di un ente IPA 1.873, di un
ente autonomo 621); 3.473 altre non incluse (successore in IPA 1.736, cessate 400, già in IPA 89, quotate 10,
minoranza 84, diritto privato 32, nessuna prova di controllo pubblico 652, natura non determinabile 469, impresa
individuale 1). Rispetto al run 0.5.1: 61 righe cambiano; escono dalle incluse 10 ambiti territoriali scolastici
(articolazioni del loro ufficio scolastico regionale), entrano 7 uffici scolastici regionali, il Fondo edifici di culto
e il Fondo di assistenza per il personale della Polizia di Stato.

Conteggi del run 0.5.1 (sostituito): 6.932 organizzazioni; **967 incluse** (controllo pubblico MEF 725, categoria di PA 200, ente
pubblico economico 42); 2.489 articolazioni (di un ente IPA 1.919, di un ente autonomo 570); 3.476 altre non incluse
(soppresse o accorpate con successore in IPA 1.736, cessate 400, già in IPA 89, quotate 10, partecipazioni di minoranza
84, enti di diritto privato 32, nessuna prova di controllo pubblico 653, natura non determinabile 472). Rispetto al run
0.4: 2.536 motivi cambiati, 1.803 esiti (incluse 2.768 → 967). Rispetto al run 0.5: 43 righe corrette, 15 escono dalle
incluse (982 → 967: 6 scuole statali, 2 uffici scolastici, 7 enti iscritti in IndicePA dopo l'11/11), nessuna entra.

Conteggi del run 0.5 (sostituito): 982 incluse; 2.485 articolazioni; 3.465 altre non incluse; rispetto al run 0.4
2.504 motivi cambiati, 1.788 esiti.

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

Prima di ogni altro criterio (dalla versione 0.2): le **articolazioni di enti già in IPA** non sono enti a sé.
Reparti delle Forze armate, comandi dei Carabinieri, Questure, Prefetture, comandi dei Vigili del fuoco, uffici
giudiziari, soprintendenze… fanno gare con un codice fiscale proprio, ma gli obblighi di trasparenza e
l'iscrizione in IPA sono dell'ente di cui fanno parte. Escono con il motivo `office_of_ipa_entity` («articolazione
di un ente già in IPA») e l'ente nelle colonne `parent_ipa_code`, `parent_cf`, `parent_name`. Fonte: il dataset
IndicePA [«Unità organizzative che ricevono fatture elettroniche»](https://indicepa.gov.it/ipa-dati/dataset/unita-organizzative-che-ricevono-fatture-elettroniche)
(SFE: codice fiscale dell'ufficio ed ente IPA di appartenenza; `office_match = ipa_sfe`, livello «misurato»), più
poche eccezioni riviste a mano per i codici fiscali che SFE non conosce (`office_match = override`, livello
«candidato»; elenco con i motivi in `visibilita_pa/registry/office_overrides.csv`).

Non inclusi: articolazioni di enti già in IPA, società quotate, partecipazioni pubbliche di minoranza (art. 2-bis
c.3), soggetti di diritto privato senza prova di controllo pubblico, natura giuridica non determinabile, enti
cessati, enti già in IPA.

Dalla versione 0.3 l'**autonomia prevale**: un ufficio con sito istituzionale e sezione «Amministrazione
trasparente» propri, o che per legge dovrebbe averli (musei e istituti del Ministero della cultura con autonomia
speciale, Agenzia Industrie Difesa, Guardia costiera, Vigili del fuoco, commissari straordinari con sito proprio…),
è un ente a sé e segue i criteri normali. Le colonne `autonomy` e `autonomy_basis` dicono l'ente collegato e la base.

Dalla versione 0.5 lo **sfoltimento è fatto da regole riproducibili**, ciascuna con le fonti ufficiali congelate
(URL, data, sha256) e la prova per riga (colonne `rule_id`, `rule_evidence`): uffici della Polizia di Stato e
comandi dei Vigili del fuoco riconosciuti dal sito del file L.190; reparti delle Forze armate, uffici interforze,
Carabinieri, Guardia di Finanza e Guardia costiera; uffici di Giustizia, Cultura, Salute, MIT e altri ministeri;
scuole statali cessate o accorpate (storico IndicePA e anagrafi MIM 2015/16-2026/27), scuole annesse ai convitti e
uffici scolastici; camere di commercio accorpate, comuni fusi, aziende sanitarie riordinate, autorità portuali e altri
enti soppressi con il successore in IndicePA; quotate per strumenti finanziari, fondazioni e associazioni, ordini
professionali. Decisione: `decisions/indicepa-expand-pruning-2026-12-01.md` del repository del codice.

### Versioni

- `indicepa-expand-extension-0.5.2` (2/12/2026, decisione di Fabio «dobbiamo solo creare cose utili, non cose
  inutili»; decisione `decisions/indicepa-expand-pruning-2026-12-01.md`, sezione «Versione 0.5.2»): nome di
  01467250245 come nella fonte, persone fisiche e imprese individuali tra le non incluse (motivi `natural_person`,
  `individual_enterprise`), colonne delle fonti senza sostituzioni; un ente autonomo per ufficio scolastico regionale
  (d.lgs. 300/1999 art. 75) con gli ambiti territoriali come articolazioni; Fondo edifici di culto e Fondo di
  assistenza per il personale della Polizia di Stato enti autonomi per legge. Effetto: incluse 967 → 966. Run
  `indicepa-expand-extension-2026-12r2`, con `changes-from-2026-12r1.csv`.
- `indicepa-expand-extension-0.5.1` (2/12/2026, correzioni delle verifiche indipendenti di dati, riproduzione e
  pagina; decisione `decisions/indicepa-expand-pruning-2026-12-01.md`, sezione «Correzioni 0.5.1»): scuole annesse ai
  convitti anche con la sede «convitto nazionale», scuole riconosciute dal sito e da altre abbreviazioni, ambiti
  territoriali senza preposizione, padre degli uffici scolastici da SFE (niente «CF più basso»), nomi canonici degli
  enti autonomi, CF iscritti in IndicePA dopo l'11/11 (`already_in_ipa`), elenco esplicito dei file delle fonti con più
  file, fonti citate con il file giusto. Effetto: incluse 982 → 967. Run `indicepa-expand-extension-2026-12r1`, con
  `changes-from-2026-12.csv`.
- `indicepa-expand-extension-0.5` (2/12/2026, decisione dell'agente su delega di Fabio, richiesta del 1/12 sera):
  sfoltimento con regole riproducibili per famiglia, motivi `merged_into_ipa_entity` e `private_law_body`, colonne
  `rule_id`, `rule_evidence`, `parent_relation`, `flags`, file dei cambiamenti. Effetto: incluse 2.768 → 982,
  articolazioni 2.127 → 2.485, altre non incluse 2.037 → 3.465. Run `indicepa-expand-extension-2026-12`.
- 2/12/2026, denominazioni come nelle fonti (Fabio: i dati pubblici restano originali, senza alterazioni;
  `decisions/publication-2026-12-01.md`, «Revoca del 2/12»): il run `indicepa-expand-extension-2026-11` è di nuovo
  quello originale (commit `1b7aaa4`), il run `indicepa-expand-extension-2026-12` è rigenerato con lo stesso metodo
  0.5 senza la regola dei nomi del 1/12 sera (commit `0909d60`). Denominazioni non pubblicate: 1 (CF rivisto a mano).
- `indicepa-expand-extension-0.4` (1/12/2026 sera, decisione di Fabio): un ente autonomo per corpo (Guardia
  costiera, Vigili del fuoco); Esercito, Marina e Aeronautica autonomi dal Ministero della Difesa; le loro unità
  escono con il motivo `office_of_autonomous_entity` («articolazione di un ente autonomo»); gli uffici con sito e
  sezione AT propri sono enti autonomi. Effetto: inclusi 2.790 → 2.747, non inclusi 4.142 → 4.185
  (`office_of_ipa_entity` 1.729, `office_of_autonomous_entity` 421).
  Rigenerato il 1/12 con l'elenco MiC verificato sul DPCM 57/2024 art. 24 e i reparti incerti assegnati: inclusi
  2.768, non inclusi 4.164 (`office_of_ipa_entity` 1.704, `office_of_autonomous_entity` 423).
- `indicepa-expand-extension-0.3` (1/12/2026, decisione di Fabio): enti autonomi collegati classificati come ogni
  altro ente; colonne `autonomy`, `autonomy_basis`. Effetto: inclusi 2.677 → 2.790, non inclusi 4.255 → 4.142
  (`office_of_ipa_entity` 2.231 → 2.094); 137 enti autonomi tornano alla classificazione normale, 113 inclusi.
- `indicepa-expand-extension-0.2` (1/12/2026, decisione di Fabio): nuovo motivo `office_of_ipa_entity`, prima di
  ogni altro; colonne `parent_ipa_code`, `parent_cf`, `parent_name`, `office_match`; la mappa delle articolazioni è
  un ingresso del manifest. Effetto sul run di novembre: inclusi da 4.376 a 2.677, non inclusi da 2.556 a 4.255,
  di cui 2.231 articolazioni (Giustizia 954, Difesa 382, Cultura 281, Interno 138, Infrastrutture 137, Polizia di
  Stato 69, Carabinieri 39…).
- `indicepa-expand-extension-0.1` (1/12/2026): prima versione.

Il metodo completo è in `METODO.md` del repository del codice, sezione «Estensione di IndicePA».

## Fonti

Le fonti del run 0.5.2 (come la 0.5.1, più d.lgs. 300/1999 art. 75, L. 222/1985 artt. 55-56 e d.P.R. 244/2010 da
Normattiva, in `lavoro/release/2026-12/inputs-r2/`) e quelle del run 0.5.1 (comprese quelle nuove delle regole: storici IndicePA, anagrafi MIM, CIG ANAC 2024-2025, ISTAT,
Gazzetta Ufficiale e Normattiva) sono nel README e nel manifest del run, chiave `sources`; per le fonti con più file
(anagrafi MIM, CIG) il manifest elenca ogni file con nome, URL, data e sha256. Le copie nuove stanno in
`lavoro/release/2026-12/inputs/` con `SHA256SUMS` e `SOURCES.md`, scritti da `tools/indicepa_expand/pruning/sources.py`. La tabella qui sotto è quella del run 0.4.

Ogni fonte ha URL, data di download o di lettura, copia locale e sha256 della copia. Le copie stanno in `lavoro/`,
fuori da git. La provenienza di ogni colonna è nel README del run, tabella «Provenienza delle colonne», e in
`manifest.json`, chiave `column_provenance`.

| fonte | URL | scaricata o letta | copia locale | sha256 | uso |
|---|---|---|---|---|---|
| ANAC, registro delle comunicazioni art. 1 c.32 L. 190/2012 (anni 2015-2023) | https://dati.anticorruzione.it/rest/legge190/ricerca | 2026-11-03 | `lavoro/beta/enti.csv.gz` | `3e7d04cd6acfdbcb44ce5b2f9f0ac86ff62f0ce5424cce41261819264d038efe` | universo (CF delle stazioni appaltanti), denominazione, categoria, regione, host del file L.190 |
| IndicePA, dataset «enti» | https://indicepa.gov.it/ipa-dati/dataset/enti | 2026-11-11 | `lavoro/ipa/enti-2026-11-11.csv` | `41669c38a9cc02c79b2ee8d69f538257d25bb11631cd3b6b798dc75ff2b0fc19` | riconciliazione (assenti da IPA, già in IPA), enti di appartenenza delle articolazioni |
| IndicePA, dataset «Unità organizzative che ricevono fatture elettroniche» (SFE) | https://indicepa.gov.it/ipa-dati/dataset/unita-organizzative-che-ricevono-fatture-elettroniche | 2026-12-01 | `lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv` | `f4234784a52c3e7a4182fbb2c01d387d66d385fa8d8c08dcb516d1d182a2eb03` | articolazioni di enti IPA (mappa degli uffici) |
| IndicePA, dataset «Unità organizzative» (solo codici e padre, senza responsabili) | https://indicepa.gov.it/ipa-dati/dataset/unita-organizzative | 2026-12-01 | `lavoro/ipa/ou-2026-12-01/ou-ministries.json` | `700fac4b4d5340cfcd5bd575b56e21e3767353207e85b70743b78d3a06766273` | assegnazione dei reparti alle Forze armate (eccezioni riviste a mano) |
| ANAC, Anagrafe unica delle stazioni appaltanti (AUSA), dataset «stazioni appaltanti» | https://dati.anticorruzione.it/opendata/dataset/stazioni-appaltanti | 2026-11-03 | `lavoro/ausa/stazioni-appaltanti_csv.csv` | `e6d95eb19ed7165d5a6770101f5014bf84f065192e906560fad56379ae3a19f2` | codice AUSA, natura giuridica, stato (attivo/cessato), indirizzo (comune, provincia) |
| MEF, Dipartimento del Tesoro, censimento delle partecipazioni pubbliche, anno 2023 | https://www.dt.mef.gov.it/it/attivita_istituzionali/partecipazioni_pubbliche/ (open data; URL del file non annotato al download) | 2026-11-11 | `lavoro/mef/dati_partecipazioni_anno_2023.csv` | `c3c29c9d982879248e5f8dfa49b5cf6b63f6703e8839245ed017afe2dd278d2b` | classe di obbligo (controllo pubblico, minoranza, quotata), quota pubblica, tipo di controllo, stato giuridico |
| Crawl dei siti dal server e controprova da casa (indicepa-expand, ≥5 s per host) | — | 2026-11-11/2026-11-26 | `—` | `—` | conferma del sito, seconda validazione del controllo pubblico (registrati in expand.sqlite) |
| indicepa-expand, database dei fatti (copia congelata del 1/12/2026) | — | 2026-12-01 | `lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite` | `79156fde17f7e6fe1bbbf697b409a13edc735611d4cc35c5b6ae46387fb76213` | ingresso diretto dell'export: tutti i fatti sopra, con fonte e livello per fatto |
| Mappa AT dai link PVL, run cross-pvl-2026-11 (copia congelata del 1/12/2026) | — | 2026-12-01 | `lavoro/release/2026-11/inputs/cross-pvl-2026-11.snapshot-2026-12-01.sqlite` | `92b79be22118eeb3fdc1f8f40357568bb6e8102edcb3b8a93752e0895b5fb04e` | sezione «Amministrazione trasparente» trovata dai link PVL |
| DPCM 15 marzo 2024, n. 57, art. 24 (istituti MiC dotati di autonomia speciale) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:presidente.consiglio.ministri:decreto:2024-03-15;57 | 2026-12-01 (letto) | `—` | `—` | enti autonomi del Ministero della cultura (base nelle eccezioni) |
| Eccezioni riviste a mano (articolazioni, enti autonomi, reparti) | https://github.com/mxmap-it/transparency-monitor/blob/main/visibilita_pa/registry/office_overrides.csv | — | `visibilita_pa/registry/office_overrides.csv` | `b8f4e8d60494000b569c5aca1a2ae9e66da8fe18c0b2c282a9f00e7a3e7e98dc` | articolazioni non in SFE, enti autonomi (con base e fonte per riga), reparti di corpi e forze |
| Mappa articolazione → ente (tools/build_office_map.py da ipa_sfe, ipa_enti, office_overrides) | — | 2026-12-01 | `lavoro/ipa/office-map-2026-12-01.csv` | `6d75adaafa4a8d9efce6d95532066bdb5ee538b203bfe039c79e75dbefc8cdf4` | motivi office_of_ipa_entity e office_of_autonomous_entity, colonne parent_*, autonomy |
| MIM, anagrafe delle scuole statali a.s. 2025/26 | https://dati.istruzione.it/opendata/opendata/catalogo/elements1/SCUANAGRAFESTAT20252620250901.csv | 2026-12-01 | `lavoro/mim/SCUANAGRAFESTAT20252620250901.csv` | `15cc3040ecdb004794a1e35e161784c924355d67294c750bd614e9176b92a42d` | non usato da questo export (sostituti dei siti .gov.it scaduti nel Monitor) |
| Siti IPA .gov.it scaduti e loro sostituti (tools/legacy_govit.py) | — | 2026-12-01 | `lavoro/ipa/legacy-govit-2026-12-01.csv` | `50e38e09f0404b12156df9d023ab4a69a2bb65c737bf2d0fce4eadf452dd7f36` | non usato da questo export (Monitor) |

## Come riprodurre

### Run 0.5.2 (`indicepa-expand-extension-2026-12r2`)

Come per la 0.5.1 (sotto), al commit del manifest (`code.commit` = `cf9ddf6`); le fonti aggiunte dalla 0.5.2 stanno in
`lavoro/release/2026-12/inputs-r2/` (SHA256SUMS e SOURCES.md propri), la cartella della 0.5.1 non cambia.

```
git clone https://github.com/mxmap-it/transparency-monitor && cd transparency-monitor
git checkout cf9ddf6
DATA=/percorso/della/cartella/con/lavoro
OUT=/percorso/di/uscita
(cd tools/indicepa_expand && python3 -m pruning.sources --data-root $DATA --check \
    && python3 -m pruning.run --data-root $DATA --check)
python3 tools/build_office_map.py --sfe $DATA/lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv \
    --ipa $DATA/lavoro/ipa/enti-2026-11-11.csv --rules visibilita_pa/registry/office_rules.csv \
    --out $OUT/office-map-2026-12r2.csv
python3 tools/indicepa_expand/export_extension.py --data-root $DATA \
    --db $DATA/lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite \
    --at-db $DATA/lavoro/release/2026-11/inputs/cross-pvl-2026-11.snapshot-2026-12-01.sqlite \
    --office-map $OUT/office-map-2026-12r2.csv --out $OUT/run
sha256sum $OUT/office-map-2026-12r2.csv $OUT/run/*
```

| file | sha256 |
|---|---|
| `office-map-2026-12r2.csv` | `108924b5614e095b31b1f43dfe302496ce67fce8dc6d8df1c5fbd434ccc03dca` |
| `extension.csv` | `88269daf8ef27df2266f8b2f3579e54001d1bc4ce5069615af8659292391167e` |
| `not-included.csv` | `1f3f1fcc5dc50c569dd60d1e997a21748c97845406e51e43aba2661a8df878ab` |
| `extension.json` | `428dbe57b5064b95ba58348a2c43f2f48a7908fb20e9a2760ee04d8fd30c75f5` |
| `changes-from-2026-11.csv` | `c55bb0c76d22e27ab42536ff3fd6fa8c9e99283df0244f95f1b34609e46b59d8` |
| `changes-from-2026-12r1.csv` | `d4a74feee185e81a6d16643e88dc2b44841d57f61023c431e46b597b6549b4fc` |
| `README.md` | `552dee98e7e666b17ed6ed40aec3c5d46437018ac77cd097724dc4bf74a893a4` |
| `manifest.json` | `5c6cbe059a7e4afc2e961e2a7ed5b7bb0a2870405ffe381fef6545f18ef95a58` |

**Prova del 2/12/2026.** Clone pulito al commit `cf9ddf6` in `lavoro/` del server, `DATA` = la cartella del server,
comandi qui sopra così come sono: fonti e registro coerenti, mappa degli uffici e tutti i file del run **identici byte
per byte** a quelli pubblicati (`cmp`). Con la stessa `DATA`, un clone al commit `59df498` passa ancora i controlli del
run 0.5.1 (`pruning.sources --check`, `pruning.run --check`).

### Run 0.5.1 (`indicepa-expand-extension-2026-12r1`)

Servono `python3` (3.11 o successivo, solo libreria standard: nessuna `.venv`), un checkout pulito al commit del
manifest (`code.commit` = `59df498`) e la cartella `DATA` con le copie locali delle fonti elencate nel manifest
(chiave `sources`, percorsi sotto `lavoro/`).

```
git clone https://github.com/mxmap-it/transparency-monitor && cd transparency-monitor
git checkout 59df498
DATA=/percorso/della/cartella/con/lavoro
OUT=/percorso/di/uscita
(cd tools/indicepa_expand && python3 -m pruning.sources --data-root $DATA --check \
    && python3 -m pruning.run --data-root $DATA --check)
python3 tools/build_office_map.py --sfe $DATA/lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv \
    --ipa $DATA/lavoro/ipa/enti-2026-11-11.csv --rules visibilita_pa/registry/office_rules.csv \
    --out $OUT/office-map-2026-12r1.csv
python3 tools/indicepa_expand/export_extension.py --data-root $DATA \
    --db $DATA/lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite \
    --at-db $DATA/lavoro/release/2026-11/inputs/cross-pvl-2026-11.snapshot-2026-12-01.sqlite \
    --office-map $OUT/office-map-2026-12r1.csv --out $OUT/run
sha256sum $OUT/office-map-2026-12r1.csv $OUT/run/*
```

Il primo comando controlla che i file congelati siano quelli dell'elenco (nessuno mancante, nessuno in più, sha256
attesi) e rifà le regole di sfoltimento confrontandole con le tabelle del registro. sha256 attesi:

| file | sha256 |
|---|---|
| `office-map-2026-12r1.csv` | `532e5548178ccab0f749aa98d2b02a8056d0245a0e2567e32abdf04f9d57a2a5` |
| `extension.csv` | `c5831e588170cade13c2132ace856d58a9cea3928c593373371c6f5b53a60ec5` |
| `not-included.csv` | `3f02fb6dfdb229e2140c511de989769516823a1aae43aded2958010df3b07c26` |
| `extension.json` | `ce39508a52930d8969ce67354680f1f0341fe5b3c48533813e50d8e48a20b441` |
| `changes-from-2026-11.csv` | `5b9b3cd642963f6ae447dbbd207dfe02fb8b05c7d362196c44d0c5fe205450a3` |
| `changes-from-2026-12.csv` | `3a3672e80086e10d9761c8c1dd1e48de647a5ede5d1e52d1e1b15b2335d41678` |
| `README.md` | `037454e5070b419219f417277832abef7a0ca03afd1833ed4ef725b0075f9032` |
| `manifest.json` | `71a08f545946362e4c42fde49abbd7f3b6917eb9983596435cf0ccdb9a96a35f` |

**Prova del 2/12/2026.** Clone pulito al commit `59df498` nella cartella di lavoro temporanea della sessione, comandi
qui sopra così come sono, due volte: con `DATA` = la cartella del server e con una `DATA` che contiene **solo** i file
delle fonti elencate nel manifest (collegamenti ai file, 84 in tutto, più `SHA256SUMS` e `SOURCES.md`). In entrambi i
casi i controlli passano («SHA256SUMS e SOURCES.md coerenti con sources.py», «registro coerente con le regole») e
mappa degli uffici e i 7 file del run sono **identici byte per byte** a quelli pubblicati (`cmp`).

### Run 0.5 (`indicepa-expand-extension-2026-12`, sostituito)

Run lasciato com'è. Il suo `manifest.json` cita la fonte `ipa_ou` con il file `ou-ministries.json`, ma le regole sugli
uffici statali leggevano `lavoro/release/2026-12/inputs/ipa/ou-reduced.csv` (sha256
`20f3db37…`, oggi fonte `ipa_ou_20261201`): per riprodurlo serve anche quel file. La riproduzione richiede inoltre il
codice al commit `0909d60` e la cartella `mim/` senza la copia dell'a.s. 2025/26 (nota qui sotto).

Servono un checkout pulito al commit del manifest (`code.commit` = `8b5e17a`) e la cartella `DATA` con le copie locali
delle fonti (sha256 nel README del run; le copie nuove in `lavoro/release/2026-12/inputs/` con `SHA256SUMS`).

```
git clone https://github.com/mxmap-it/transparency-monitor && cd transparency-monitor
git checkout 0909d60
DATA=/percorso/della/cartella/con/lavoro
OUT=/percorso/di/uscita
(cd tools/indicepa_expand && ../../.venv/bin/python -m pruning.run --data-root $DATA --check)
.venv/bin/python tools/build_office_map.py --sfe $DATA/lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv \
    --ipa $DATA/lavoro/ipa/enti-2026-11-11.csv --rules visibilita_pa/registry/office_rules.csv \
    --perimeter $DATA/lavoro/at-map/ipa-reconcile-2026-11-11/perimeter.csv \
    --level0-entities $DATA/lavoro/pvl-level0/by_entity.csv --out $OUT/office-map-2026-12-01.csv
.venv/bin/python tools/indicepa_expand/export_extension.py --data-root $DATA \
    --db $DATA/lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite \
    --at-db $DATA/lavoro/release/2026-11/inputs/cross-pvl-2026-11.snapshot-2026-12-01.sqlite \
    --office-map $OUT/office-map-2026-12-01.csv --out $OUT/run
sha256sum $OUT/office-map-2026-12-01.csv $OUT/run/*
```

Il primo comando rifà le regole di sfoltimento dalle fonti congelate e controlla che coincidano con le tabelle del
registro (`office_rules.csv`, `entity_status.csv`). sha256 attesi:

| file | sha256 |
|---|---|
| `office-map-2026-12-01.csv` | `d7f4e626f7d73b2d73fd8ab2d6b3aa3a87a5961ae51f3d5509fccfdaf6308864` |
| `extension.csv` | `9450a144474ff0ad3470edf2aa329367d586acdc9f59b754e82e023eb929ea51` |
| `not-included.csv` | `a7aa8460d98d69742651eb23f60339f7607505866ae09bc8391e94f0d590d953` |
| `extension.json` | `0cb37bfa6cef7fa25b6d37bb4fdd7a0cecfa4c3399d9e0fa31ecddf4e827d060` |
| `changes-from-2026-11.csv` | `d0c3564ccdeda13d4cb2603f6fe61aa8055fa11b73c8e62dc8f1b37b13d5a311` |
| `README.md` | `acde369015d73d1511e9a802df9c65727cb2b6af44ce2571b7d9b16fc27a2252` |
| `manifest.json` | `56590af674eb25d837d840bc212d0837e1557bc727b36c779f18fe8819c79916` |

**Prova del 2/12/2026 mattina (run rigenerato senza la regola dei nomi, commit `0909d60`).** Clone pulito al commit
`0909d60`, comandi qui sopra con `DATA` = la cartella del server com'era al run: le regole coincidono con il registro,
la mappa degli uffici è identica, `extension.csv` e `changes-from-2026-11.csv` sono identici a quelli del run del
2/12 notte (commit `8b5e17a`); cambiano solo le 10 denominazioni e i 3 siti candidati ripristinati in
`not-included.csv` ed `extension.json`, il conteggio `names_withheld` (11 → 1), la derivazione di `name`, il commit,
README e manifest. Attenzione: alle 00:54 del 2/12 un altro lavoro (0.5.1) ha copiato
`SCUANAGRAFESTAT20252620250901.csv` anche in `lavoro/release/2026-12/inputs/mim/`; per riprodurre il run 0.5 la
cartella `mim/` deve avere i 13 file di prima (la copia dell'a.s. 2025/26 resta in `lavoro/mim/`), altrimenti lo
sha256 della fonte `mim_school_registry` e il controllo del registro cambiano.

**Prova del 2/12/2026 notte (versione precedente, commit `8b5e17a`).** Clone pulito del repository nella cartella di
lavoro temporanea della sessione, al commit `8b5e17a`, con `DATA` = la cartella del server, comandi qui sopra così come sono: le regole coincidono con il
registro («registro coerente con le regole»), e mappa degli uffici, `extension.csv`, `not-included.csv`,
`extension.json`, `changes-from-2026-11.csv`, `README.md` e `manifest.json` sono **identici byte per byte** a quelli
pubblicati (confronto con `cmp`). Due esecuzioni consecutive dell'export danno gli stessi sha256.

### Run 0.4 (`indicepa-expand-extension-2026-11`)


Il codice è in questo stesso repository (`mxmap-it/transparency-monitor`), un livello sopra `data/`. Servono un
checkout pulito al commit del manifest (`code.commit` = `1b7aaa4`) e la cartella `DATA` con le copie
locali delle fonti (sha256 nella tabella sopra). I due database di ingresso sono copie congelate del 1/12/2026 in
`lavoro/release/2026-11/inputs/`.

```
git clone https://github.com/mxmap-it/transparency-monitor && cd transparency-monitor
git checkout 1b7aaa4
DATA=/percorso/della/cartella/con/lavoro   # copie locali delle fonti
OUT=/percorso/di/uscita
.venv/bin/python tools/build_office_map.py --sfe $DATA/lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv \
    --ipa $DATA/lavoro/ipa/enti-2026-11-11.csv --perimeter $DATA/lavoro/at-map/ipa-reconcile-2026-11-11/perimeter.csv \
    --level0-entities $DATA/lavoro/pvl-level0/by_entity.csv --out $OUT/office-map-2026-12-01.csv
.venv/bin/python tools/indicepa_expand/export_extension.py --data-root $DATA \
    --db $DATA/lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite \
    --at-db $DATA/lavoro/release/2026-11/inputs/cross-pvl-2026-11.snapshot-2026-12-01.sqlite \
    --office-map $OUT/office-map-2026-12-01.csv --out $OUT/run
sha256sum $OUT/office-map-2026-12-01.csv $OUT/run/*
```

sha256 attesi:

| file | sha256 |
|---|---|
| `office-map-2026-12-01.csv` | `6d75adaafa4a8d9efce6d95532066bdb5ee538b203bfe039c79e75dbefc8cdf4` |
| `extension.csv` | `f8fc5db91d839efbdb37102f635767196f044b01b6bfa05528663da360d2c07d` |
| `not-included.csv` | `ac616ddcfe1225229c31bc8805ee7bbdff11f2cfa0d06af4f2e1cbb3931c1307` |
| `extension.json` | `6ca29220dd1a1ce0f0efba52453ef06e1f4294758ab25d73428f1c96fa251944` |
| `README.md` | `c19c21f35718759a4d6dea638ff2b7d4ab6bb54f4a2c13c9121d2eb1b3a3c16b` |
| `manifest.json` | `88651822589018de4dbcf9fa9aaa8eb30c096a3d80219850b1930e11b142af6d` |

I file non contengono la data di esecuzione né percorsi locali: con gli stessi ingressi coincidono byte per byte.

**Prova del 1/12/2026.**
- Clone pulito del repository nella cartella di lavoro temporanea della sessione, al commit `1b7aaa4`,
  con `DATA` = la cartella del server.
- Comandi qui sopra eseguiti così come sono.
- Esito: `office-map-2026-12-01.csv`, `extension.csv`, `not-included.csv`, `extension.json`, `manifest.json` e
  `README.md` sono **identici byte per byte** a quelli pubblicati (confronto con `cmp`).

**Limiti.**
- `expand.sqlite` è il database dei fatti costruito dalle fonti e dai crawl del 3-26/11 (`tools/indicepa_expand/`:
  `build_db.py`, `ausa_match.py`, `mef_obligations.py`, `confirm_sites.py`, `validate_control.py`). I crawl
  dipendono dallo stato dei siti in quei giorni e non si rifanno byte per byte: per questo il database entra come
  copia congelata, con il suo sha256.
- La mappa AT dal vivo cambia con le rimisure: anche lei entra come copia congelata.

## Licenza

CC BY 4.0 — citare «Transparency Monitor».
