# indicepa-expand — enti che dovrebbero stare in IndicePA

Stazioni appaltanti presenti nel registro ANAC (dati L. 190/2012) ma assenti da IndicePA. Per ciascuna il dataset
dice se, secondo il criterio del metodo `indicepa-expand-extension-0.5`, dovrebbe essere iscritta in IndicePA e
perché, oppure perché no: articolazione di un ente (ricondotta all'ente di appartenenza), soppressa o accorpata (con
il successore in IndicePA), cessata, già in IndicePA con un altro codice, quotata, di diritto privato. Pagina pubblica
con ricerca, filtri, grafici e scheda per organizzazione:
https://visibilita.51-158-36-151.sslip.io/public/indicepa-expand/

Classificazione **proposta**, in attesa della validazione giuridica: non è un accertamento di violazione.

## Dati

Run corrente [`runs/indicepa-expand-extension-2026-12/`](runs/indicepa-expand-extension-2026-12/) (metodo 0.5,
2/12/2026); il run precedente [`runs/indicepa-expand-extension-2026-11/`](runs/indicepa-expand-extension-2026-11/)
(metodo 0.4) resta pubblicato e immutabile ed è il run di confronto.

| file | contenuto |
|---|---|
| `extension.csv` | enti inclusi (dovrebbero stare in IndicePA), con motivo, regola, prova, livello e basi normative |
| `not-included.csv` | organizzazioni non incluse, con il motivo, la regola, la prova e l'ente di riferimento |
| `changes-from-2026-11.csv` | CF il cui motivo cambia rispetto al run 0.4 (motivo vecchio e nuovo, regola) |
| `extension.json` | tutte le righe, conteggi, etichette italiane dei codici, registro dei motivi |
| `manifest.json` | sha256 di ogni file e degli ingressi, commit del codice, registri dei motivi e delle regole con le fonti |
| `README.md` | conteggi, regole, colonne, fonti, sha256 |

Solo organizzazioni: le persone fisiche sono escluse; nessuna PEC, email o nome di persona.

Conteggi del run 0.5: 6.932 organizzazioni; **982 incluse** (controllo pubblico MEF 732, categoria di PA 208, ente
pubblico economico 42); 2.485 articolazioni (di un ente IPA 1.923, di un ente autonomo 562); 3.465 altre non incluse
(soppresse o accorpate con successore in IPA 1.718, cessate 403, già in IPA 80, quotate 10, partecipazioni di minoranza
85, enti di diritto privato 32, nessuna prova di controllo pubblico 656, natura non determinabile 481). Rispetto al run
0.4: 2.504 motivi cambiati, 1.788 esiti (incluse 2.768 → 982).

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

- `indicepa-expand-extension-0.5` (2/12/2026, decisione dell'agente su delega di Fabio, richiesta del 1/12 sera):
  sfoltimento con regole riproducibili per famiglia, motivi `merged_into_ipa_entity` e `private_law_body`, colonne
  `rule_id`, `rule_evidence`, `parent_relation`, `flags`, file dei cambiamenti. Effetto: incluse 2.768 → 982,
  articolazioni 2.127 → 2.485, altre non incluse 2.037 → 3.465. Run `indicepa-expand-extension-2026-12`.
- Correzione del 1/12/2026 sera, stesso metodo `indicepa-expand-extension-0.4` (pubblicazione senza password,
  `decisions/publication-2026-12-01.md`): denominazioni non pubblicate 1 → 11. Oltre a quella tolta a mano, si
  toglie la denominazione di società di persone (s.n.c., s.a.s., s.d.f., «& C.»), imprese di famiglia («e figli»,
  «F.lli») e condomini fuori dalle categorie pubbliche (`visibilita_pa/core/privacy.py`); per 3 di queste righe si
  toglie anche il sito candidato, che ripeteva il cognome nel dominio. Classificazione e conteggi invariati;
  `extension.csv` identico. Cambiano `not-included.csv`, `extension.json`, `README.md` e `manifest.json` (commit
  `b4c474c`). Le versioni precedenti dei file restano nella storia git.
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

Le fonti del run 0.5 (comprese quelle nuove delle regole: storici IndicePA, anagrafi MIM, CIG ANAC 2024-2025, ISTAT,
Gazzetta Ufficiale e Normattiva) sono nel README e nel manifest del run, chiave `sources`; le copie nuove stanno in
`lavoro/release/2026-12/inputs/` con `SHA256SUMS` e `SOURCES.md`. La tabella qui sotto è quella del run 0.4.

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

### Run 0.5 (`indicepa-expand-extension-2026-12`)

Servono un checkout pulito al commit del manifest (`code.commit` = `8b5e17a`) e la cartella `DATA` con le copie locali
delle fonti (sha256 nel README del run; le copie nuove in `lavoro/release/2026-12/inputs/` con `SHA256SUMS`).

```
git clone https://github.com/mxmap-it/transparency-monitor && cd transparency-monitor
git checkout 8b5e17a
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
| `not-included.csv` | `2606cbf5ca67f0e7816a364111dd7b2c512b621c470b5ad91af0d11112bd9add` |
| `extension.json` | `1f6f364903dd809387dafe24a6f38a2f3d0c0d6a2741e449332d7c86e2e62bc4` |
| `changes-from-2026-11.csv` | `d0c3564ccdeda13d4cb2603f6fe61aa8055fa11b73c8e62dc8f1b37b13d5a311` |
| `README.md` | `74cccb8cffb0fbb420310abc646577937fcf174f56c25811e5cdf8f9ab3a9b34` |
| `manifest.json` | `75a24cc55338c54bc7fafa2231fe99455973aac312ab08e91dbee255b48af521` |

**Prova del 2/12/2026 notte.** Clone pulito del repository nella cartella di lavoro temporanea della sessione, al
commit `8b5e17a`, con `DATA` = la cartella del server, comandi qui sopra così come sono: le regole coincidono con il
registro («registro coerente con le regole»), e mappa degli uffici, `extension.csv`, `not-included.csv`,
`extension.json`, `changes-from-2026-11.csv`, `README.md` e `manifest.json` sono **identici byte per byte** a quelli
pubblicati (confronto con `cmp`). Due esecuzioni consecutive dell'export danno gli stessi sha256.

### Run 0.4 (`indicepa-expand-extension-2026-11`)


Il codice è in questo stesso repository (`mxmap-it/transparency-monitor`), un livello sopra `data/`. Servono un
checkout pulito al commit del manifest (`code.commit` = `b4c474c`) e la cartella `DATA` con le copie
locali delle fonti (sha256 nella tabella sopra). I due database di ingresso sono copie congelate del 1/12/2026 in
`lavoro/release/2026-11/inputs/`.

```
git clone https://github.com/mxmap-it/transparency-monitor && cd transparency-monitor
git checkout b4c474c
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
| `not-included.csv` | `81ded2c2a1d37f43928fa632efec92aae2169b9c48854071b1efd9ecd2d7dd66` |
| `extension.json` | `e2541feae1b92ccc82b7d395bff3f5e8f01fb1367b3297748f3b5f871275726c` |
| `README.md` | `8e9ec5bffc180e51330b8cc3cef427ba1474884663dcfbfd31f279a1fab72edb` |
| `manifest.json` | `73b00c8529b1c288824dd7e8528bad2979fd4c031d2490baf6d5b79ee73cc541` |

I file non contengono la data di esecuzione né percorsi locali: con gli stessi ingressi coincidono byte per byte.

**Prova del 1/12/2026 sera (correzione delle denominazioni).** Clone pulito al commit `b4c474c` nella cartella di
lavoro temporanea della sessione, `export_extension.py` con gli argomenti qui sopra e la mappa delle articolazioni
già costruita (sha256 come nella tabella): `extension.csv`, `not-included.csv`, `extension.json`, `README.md` e
`manifest.json` identici byte per byte a quelli pubblicati.

**Prova del 1/12/2026 (versione precedente, commit `1b7aaa4`).**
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
