# indicepa-expand: sfoltimento con regole riproducibili (metodo indicepa-expand-extension-0.5, correzioni 0.5.1)

**Stato:** decisione presa dall'agente su delega di Fabio, 1-2/12/2026. Run pubblicato
`indicepa-expand-extension-2026-12`; il run 0.4 (`indicepa-expand-extension-2026-11`) resta pubblicato, immutabile, ed
è il run di confronto. Classificazione **proposta**: la validazione giuridica (R2.5) non è fatta.

## Richiesta

Fabio, 1/12/2026 sera:
> indicepa-expand richiede altri cicli di iterazione per sfoltire gli enti che sono riconducibili a polizia, esercito o
> sono scuole a ministero istruzione […] ci devi lavorare con una certa autonomia per raggiungere qualche decisione per
> sfoltire e per la UI renderla più ricercabile, con qualche grafico e aggregazione di approfondimento e navigazione dei
> dati.

Decisioni di Fabio già prese, non ridiscusse:
- le articolazioni con CF proprio di un ente già in IPA sono aggregate al padre (`office_of_ipa_entity`);
- gli enti con autonomia propria sono enti a sé (corpi, forze armate, musei autonomi, AID, uffici con AT su dominio
  proprio), e le loro unità sono `office_of_autonomous_entity`;
- ogni regola cita la fonte ufficiale (URL, data, sha256 della copia congelata) ed è riproducibile;
- fonti ammesse: IndicePA, MIM, ANAC, MEF, ISTAT, Gazzetta Ufficiale e Normattiva; nessun crawling dei siti degli enti.

## Come si è lavorato

1. Sei famiglie di regole proposte in parallelo (Interno, Difesa, scuole e MIM, Giustizia e altri uffici statali, enti
   cessati, enti non PA), ciascuna con evidenza per riga e script riproducibile.
2. Una verifica indipendente per famiglia: ricalcolo con script propri, controllo a mano (tutte le righe per le regole
   piccole, campioni da 20 a 60 righe per le grandi), verdetto per regola (`accept`, `accept_with_changes`, `reject`).
3. Applicate solo le regole accettate, con le correzioni chieste dai verificatori; le respinte non si applicano.
4. Le regole sono diventate codice nel repository (`tools/indicepa_expand/pruning/`), le fonti nuove sono congelate in
   `lavoro/release/2026-12/inputs/` con `SHA256SUMS` e `SOURCES.md`, le decisioni stanno in due tabelle del registro:
   `visibilita_pa/registry/office_rules.csv` (articolazioni) e `visibilita_pa/registry/entity_status.csv` (altri motivi
   e segnalazioni). Le tabelle per nome riviste, con la fonte per riga, sono in `visibilita_pa/registry/pruning/`.

## Effetto

| motivo | run 0.4 | run 0.5 |
|---|---:|---:|
| **incluse** | **2.768** | **982** |
| `public_control_mef` | 770 | 732 |
| `public_administration_category` | 1.912 | 208 |
| `public_economic_entity_category` | 86 | 42 |
| **articolazioni** | **2.127** | **2.485** |
| `office_of_ipa_entity` | 1.704 | 1.923 |
| `office_of_autonomous_entity` | 423 | 562 |
| **altre non incluse** | **2.037** | **3.465** |
| `already_in_ipa` | 3 | 80 |
| `merged_into_ipa_entity` (nuovo) | — | 1.718 |
| `ceased` | 146 | 403 |
| `listed_company` | 5 | 10 |
| `minority_stake` | 85 | 85 |
| `private_law_body` (nuovo) | — | 32 |
| `no_public_control_evidence` | 938 | 656 |
| `undetermined_category` | 860 | 481 |

2.504 organizzazioni cambiano motivo, 1.788 cambiano esito (1.787 escono dalle incluse, 1 entra). Delle 982 incluse,
161 hanno almeno una segnalazione da verificare. Elenco per CF: `changes-from-2026-11.csv` del run.

## Regole applicate

Righe = CF decisi dalla regola nel run 0.5; «escono» = erano incluse nel run 0.4 e non lo sono più.

| regola | famiglia | verdetto | righe | escono | esito |
|---|---|---|---:|---:|---|
| `police_l190_host` | Interno | accept_with_changes | 64 | 32 | articolazione della Polizia di Stato (XZR4RNHR) |
| `fire_brigade_l190_host` | Interno | accept_with_changes | 57 | 34 | unità del Corpo nazionale dei vigili del fuoco |
| `armed_forces_l190_host` | Difesa | accept_with_changes | 63 | 29 | unità di Esercito, Marina, Aeronautica |
| `armed_forces_unit_at_ministry` | Difesa | accept | 1 | 0 | Nave Alpino: dal Ministero alla Marina |
| `defence_joint_l190` | Difesa | accept_with_changes | 6 | 3 | ufficio interforze → m_d |
| `carabinieri_l190_host` | Difesa | accept_with_changes | 1 | 1 | → cc |
| `finance_guard_l190_host` | Difesa | accept_with_changes | 1 | 0 | → gdf |
| `coast_guard_l190_host` | Difesa, Giustizia | accept_with_changes | 2 | 1 | unità della Guardia costiera |
| `defence_industries_site` | Difesa | accept_with_changes | 1 | 1 | unità dell'AID (padre da confermare) |
| `justice_office` | Giustizia | accept_with_changes | 74 | 42 | m_dg (UEPE, carceri, PRAP, CISIA, minori, OPG, archivi notarili, UNEP, giudici di pace), cds |
| `culture_office` | Giustizia e altri | accept_with_changes | 25 | 17 | m_bac o istituto MiC autonomo |
| `health_office` | Giustizia e altri | accept | 11 | 9 | m_sa |
| `transport_office` | Giustizia e altri | accept_with_changes | 7 | 4 | m_inf |
| `ministry_office_other` | Giustizia e altri | accept | 7 | 6 | INL, m_paf, m_amte |
| `school_annexed_to_boarding` | Scuole | accept_with_changes | 3 | 3 | articolazione del convitto |
| `school_office_mim` | Scuole | accept_with_changes | 36 | 30 | m_pi o ufficio scolastico autonomo |
| `municipality_other_cf` | Cessati | accept | 17 | 17 | comune già in IPA con altro CF |
| `professional_order_in_ipa` | Non PA | accept | 1 | 0 | ordine già in IPA |
| `chamber_of_commerce_merged` | Giustizia e altri, Cessati | accept_with_changes | 71 | 60 | camera accorpata |
| `port_authority_merged` | Giustizia e altri, Cessati | accept_with_changes | 11 | 9 | AdSP |
| `state_body_suppressed` | Giustizia e altri | accept_with_changes | 6 | 6 | AdB distrettuali, CREA, ANSFISA, m_sa |
| `health_reform` | Cessati | accept_with_changes | 87 | 87 | azienda sanitaria successore (2 senza successore unico) |
| `local_body_suppressed` | Cessati | accept | 27 | 27 | comunità montane e province soppresse |
| `municipality_merged` | Cessati | accept | 216 | 216 | comune fuso, successore ISTAT/IPA |
| `professional_order_merged` | Non PA | accept_with_changes | 2 | 2 | OPI interprovinciale Firenze Pistoia |
| `student_aid_merged` | Scuole | accept_with_changes | 10 | 8 | ADISURC, ERDIS, ALiSEO |
| `school_ipa_history` | Scuole | accept_with_changes | 827 | 563 | scuola cancellata da IPA: successore o cessata |
| `school_mim_website` | Scuole | accept_with_changes | 354 | 216 | scuola riconosciuta dal sito MIM |
| `school_mim_name` | Scuole | accept_with_changes | 175 | 121 | nome+comune MIM (candidato) |
| `school_type_only` | Scuole | accept_with_changes | 251 | 142 | solo tipologia (candidato) |
| `ipa_cancelled_body` | Cessati | accept_with_changes | 64 | 64 | ente pubblico cancellato da IPA senza CIG dopo |
| `listed_instruments` | Non PA | accept_with_changes | 5 | 5 | quotata per strumenti finanziari |
| `private_law_body_mef` | Non PA | accept_with_changes | 32 | 32 | fondazione o associazione |
| `professional_order_include` | Non PA | accept_with_changes | 1 | 0 | ordine di Parma: entra tra le incluse |

Fonti per regola (URL, data, sha256): manifest del run, chiave `rules`; pagina pubblica, sezione «Regole applicate e
fonti»; `tools/indicepa_expand/pruning/sources.py`.

### Correzioni dei verificatori applicate
- **Interno.** «9 Reparto volo» (93034910724): la riga `separate` di `office_overrides.csv` è tolta e sostituita dalla
  regola (file L.190 su poliziadistato.it). Nomi leggibili per le righe senza nome (XIII Reparto mobile di Cagliari,
  Polstrada di Biella, Comando VVF di Ferrara); «celere» = «mobile» nella corroborazione; due UO di corroborazione
  deboli tolte; note su Ferrara (CF probabilmente scritto male in L.190) e Rimini (AUSA cessato). Correzione del
  codice: la lista di esclusione (polizia locale, volontari…) ora prevale davvero su tutto.
- **Difesa.** Ogni percorso di www.difesa.it tranne `/aid/` è del Ministero; note su Poligono di Foce Reno e Scuola
  di aerocooperazione (forza dall'host, appartenenza da confermare), sul refuso `eserctio`, sul QGI (la prova è il
  percorso SMD) e su Capua (AID per indirizzo, padre da confermare: livello candidato).
- **Giustizia e uffici statali.** Regex più larghe (archivi notarili al plurale e con refusi, UNEP, giudici di pace,
  PRAP abbreviati, «prima accoglienza» solo con «giustizia/minori» o file L.190 su giustizia.it, polizia
  penitenziaria, «sovrintendenza», direzioni del MIT). Rocca di Gradara alla Direzione regionale Musei nazionali
  Marche (sito ANAC); Grotte di Catullo alla Direzione regionale Musei nazionali Lombardia (albero UO IPA). Un solo
  criterio per i predecessori senza decreto congelato: tutti al Ministero della cultura (Pigorini, GNAM, Museo d'arte
  orientale). DG Turismo ex MiBACT **non** applicata (DL 22/2021 non congelato). R-GA08 (cancellati da IPA) solo come
  segnalazione dove nessuna altra fonte prova la cessazione; Piceno Promozione in revisione.
- **Scuole.** Risoluzione in IPA anche per sede dell'omnicomprensivo e per scuola annessa a un convitto (nuova regola
  `school_annexed_to_boarding`); gruppo delle province sarde con il codice 119; host MIM normalizzati; successore
  «incerto» segnalato (voto sotto il 50%, più fusioni in fila, dal sito, tipo incompatibile); stesso codice attivo con
  altro CF = `already_in_ipa`; candidati per nome deduplicati per linea di successione (R04 con padre se unico);
  refusi frequenti nei nomi (comprnsivo, comrensivo, «Stituto», «Polo artistico», «SCARL» a parola intera).
  Uffici scolastici (R05): vedi «Scelte dell'agente».
- **Cessati.** AC Asti e ASBUC Acquavella in revisione; IPAB con la nota «forse trasformata»; tre aziende sanitarie
  aggiunte (USL 2 Lucca, USL 8 Arezzo, ASS 6 Friuli occidentale); AAS2 senza successore unico (ASUGI e ASUFC);
  la citazione della riforma ligure è un disegno di legge, segnalato; CIG contati per codice distinto.
- **Non PA.** Restano incluse e segnalate le quotate che gestiscono servizi pubblici (SEA, AGSM AIM, TEA, Dolomiti
  Energia Holding) e le fondazioni con servizi alla persona (6); `private_law_body` vale solo per questo export, non per
  il perimetro AT del Monitor.

### Regole respinte (non applicate)
- **Controllate da quotate** (non PA, R01, 27 CF): il CAD lett. c esclude solo le quotate, non le loro controllate.
- **Enti «dormienti»** (cessati, R07, 605 CF): assenza di segnali, non prova di cessazione.
- **Scuole attive tenute** (scuole, R00): 14 su 15 erano componenti di omnicomprensivi o scuole annesse; con la
  risoluzione corretta finiscono nelle regole di sopra, le altre restano com'erano con la segnalazione
  `school_active_not_in_ipa`.


## Correzioni 0.5.1 (2/12/2026, verifiche indipendenti del run 0.5)

Tre verifiche indipendenti (dati, riproduzione, pagina) hanno trovato errori nel run `indicepa-expand-extension-2026-12`.
Il run 0.5 resta pubblicato e immutabile; il run `indicepa-expand-extension-2026-12r1` (metodo
`indicepa-expand-extension-0.5.1`) lo sostituisce. Le righe che cambiano rispetto al run 0.5 sono in
`changes-from-2026-12.csv`: 43, di cui 15 escono dalle incluse (982 → 967), nessuna entra.

**Dati (corretti).**
1. Sei scuole statali incluse. Due annesse a un convitto con la sede MIM «convitto nazionale» (BNIC85800N, CEIS001003):
   ora `school_annexed_to_boarding` anche con sede «convitto» o plessi «annesso a convitto» → articolazioni dei convitti
   in IPA. Quattro non riconosciute come scuole: riconoscimento anche dal sito (scuola MIM o ente IPA L33 con lo stesso
   host o etichetta, piattaforme escluse) e dalle abbreviazioni `ISTIT.TEC`, `ISTIT.PROF`, `IPSSS`, `S.S.S.`;
   `AZIENDA` solo a parola intera. Tradate → `itemt` (stesso sito e codice MIM VATD22000N attivo), Milano → `iissgr`,
   Roma → `idac`; Acquaviva (BAMM25500P, divisa tra due istituti) → `ceased` senza successore unico, come la regola
   `school_type_only` prevede quando i candidati sono più di uno.
2. Due uffici scolastici inclusi: «AMBITO TERRITORIALE» senza preposizione (esclusi «ottimale», «sociale»,
   «integrato»). Potenza → articolazione dell'USR Basilicata (stessa sezione AT); Monza → `m_pi` (nessuna sezione AT).
3. Padre degli uffici scolastici del Piemonte: Alessandria, Novara e Biella → USR Piemonte (SFE: le UO «Ambito
   Territoriale di …» fatturano con il CF 97613140017). Tolta la convenzione del «CF più basso». Con lo stesso criterio
   SFE 4 righe riviste a mano di `office_overrides.csv` passano dal Ministero all'ufficio regionale autonomo: Asti,
   Cuneo, Torino (97613140017) e Modena (80062970373); fonte per riga: UO SFE e CF di fatturazione. Gli uffici del
   Ministero restano a `m_pi` dove SFE fattura con un CF non autonomo (Lombardia, Sicilia).
4. Nomi del padre fuorvianti (descrizione di una UO SFE): nomi canonici degli enti autonomi in `office_overrides.csv`
   (USR Emilia-Romagna, Veneto, Sardegna, Piemonte…, Agenzia Industrie Difesa).
5. Sette incluse già in IPA nel dump del 1/12: regola `ipa_registered_after_reconcile` → `already_in_ipa` con fonte
   `ipa_enti_20261201` (9 righe in tutto).
6. `SHA256SUMS` non aggiornato: rigenerato da `pruning/sources.py` (`--write`, controllo `--check`), con i 14 file MIM
   reali.
7. Nocera Inferiore IV: `ordinal()` legge il numero romano in fondo ai nomi MIM delle direzioni didattiche →
   `merged_into_ipa_entity` (anche Nocera Inferiore III, Sarno III e il 2° circolo «Cavour» di Marsala, prima `ceased`).

**Dati (non corretto).** 7b, ex Soprintendenza speciale GNAM (`80218230581`) a `m_bac`: il DPCM 57/2024 art. 24, ora
congelato, prova che la Galleria nazionale d'arte moderna e contemporanea è un istituto autonomo, non che la
Soprintendenza sia confluita in quell'istituto (serve il decreto di riorganizzazione del 2014). Resta il criterio unico
dei predecessori (anche Pigorini e Museo d'arte orientale); l'esito (non inclusa) non cambia.

**Riproduzione (corretti).** 1. Id `ipa_ou` con due file: le regole leggono `ipa_ou_20261201` (`ou-reduced.csv`) e
l'export si ferma se un id indica due file diversi (test). 2. Fonti con più file: elenco esplicito di nome, URL, data e
sha256 in `sources.py`, errore se un file manca o ce n'è uno in più (test), elenco nel manifest. 3. sha256 di
`office_map` ed `entity_status` dal file passato all'export (test). 4. `laws.csv`: sha256 reali, percorso ISTAT
corretto, due file per `dlgs_2016_219_dm_2018`, test contro il disco. 5. Fonti congelate senza URL registrate in
`sources.py` (estrazione di `s13-2026.txt` con `pdftotext -layout`). 6. DPCM 57/2024 art. 24 congelato da Normattiva
e citato da `culture_office`. 7. `school_office_mim` cita `at_map` e `base_run`. Nota: i comandi usano `python3`.

**Pagina (corretti).** Stato nel link con le ancore interne e il pulsante «Copia»; ricerca a inizio parola, con le
abbreviazioni anche nella query (anche «I.C.» e «dd») e i codici IPA come codice dell'ente; grafico «prima e dopo» con
legenda, etichette per serie e tabella scorrevole sotto 761 px; filtro «uscite dalle incluse» e «Da classificare» con
gli 8 motivi; attesa di 150 ms tra i tasti; contrasto delle voci attenuate; didascalia della mappa valida nei due temi;
«Mostra altre» a blocchi di 300; pannello dei filtri modale sul telefono (`inert`); suggerimenti visibili e non
deformati; un solo ordine degli esiti; ARIA (imbuto, albero, tabelle scorrevoli, frecce nella scelta dell'esito);
filtro «Autonomia» distinto da «Legame con l'ente di riferimento»; numeri a destra; regioni tutte visibili; CSV della
vista con `mef_public_share` come in `extension.csv` e nome senza prefisso ripetuto; `page.json` 257 KB compressi
(sito, sezione AT e AUSA in `links.json`); legenda in ogni grafico e livello della prova senza verde; plurali.

## Scelte dell'agente (da rivedere se Fabio non concorda)
1. **Uffici scolastici con sezione AT su un dominio proprio.** Il verificatore proponeva: prima la mappa AT
   (autonomi), poi il dominio di un ufficio già autonomo (articolazione). Ho invertito l'ordine, seguendo il criterio
   prudente della 0.2 («una sezione AT sul dominio dell'ente è la sezione dell'ente, non prova di autonomia»): AT sul
   dominio di un ufficio autonomo → articolazione di quell'ufficio; AT su un dominio davvero proprio trovata dalla
   mappa AT → ente autonomo (Foggia, Bari); AT candidata non confermata → nessun cambio, segnalata (9). Dalla 0.5.1 il
   padre si sceglie da SFE, poi dalla sezione AT identica, poi dall'ufficio regionale (la convenzione del «CF più
   basso» della 0.5 dava Vercelli come padre di Alessandria, Novara e Biella: errore, sezione «Correzioni 0.5.1»).
   **Da decidere:** un ente autonomo per USR, come per i corpi (oggi Vercelli resta autonomo con la sua sezione AT
   sul dominio dell'USR Piemonte).
2. **80003690924 «DEMANIO DELLO STATO ROMA DIFESA».** Due verificatori in disaccordo: la Difesa lo voleva lasciare fuori
   (nome che contraddice l'host), l'Interno lo ha attribuito al XIII Reparto mobile di Cagliari con l'indirizzo AUSA
   uguale alla UO IPA. Ho seguito la prova più specifica (indirizzo e file L.190). Era già non incluso.
3. **Camere di commercio di Teramo, Isernia e Grosseto.** I decreti istitutivi non sono congelati: escono comunque, a
   livello `candidate`, perché la camera accorpata in IPA nomina le province.
4. **Leggi regionali non congelate** (riforme sanitarie, comunità montane, diritto allo studio): le righe escono a
   livello `candidate`, con la citazione per riga; il testo va congelato (elenco «Da verificare» della pagina).
5. **Monitor.** La mappa degli uffici del Monitor (`lavoro/ipa/office-map-2026-12-01.csv`) non cambia: le
   articolazioni nuove entrano solo con `tools/build_office_map.py --rules`. Adottarle nel Monitor è una decisione
   separata.

## Casi incerti da rivedere a mano
- 282 successori di scuole segnalati come incerti (`successor_uncertain`) e 56 trovati per nome nello stesso comune
  invece che dal sito: l'esclusione regge, il successore può essere un altro istituto vicino.
- 251 scuole riconosciute solo dal nome (`school_type_only`), livello candidato.
- 32 incluse cancellate da IPA senza seconda fonte (`removed_from_ipa`), 64 società in liquidazione senza CIG, 46 con
  controllo dichiarato da una minoranza delle PA: restano incluse, segnalate.
- Fondo edifici di culto e Fondo di assistenza per il personale della PS (oggi articolazioni via SFE): possibili enti
  autonomi.
- Proposte delle famiglie non ancora applicate (nessun verdetto): partite IVA di enti già in IPA (232, di cui 14 incluse), comuni fusi prima del 2023 non nello storico
  (≈200 candidati per nome, serve l'elenco ISTAT completo), enti S13 oggi non inclusi (Fondazione Ugo Bordoni, Institut
  Agricole Régional, BBT SE…), ENIT.

## Riproducibilità
- Regole: `cd tools/indicepa_expand && ../../.venv/bin/python -m pruning.run --check` rifà le regole dalle fonti
  congelate e confronta le due tabelle del registro byte per byte (≈60 s; test lento `VPA_SLOW=1`).
- Run: comandi in `data/indicepa-expand.md` («Come riprodurre») e nel README del run; due esecuzioni danno gli stessi
  sha256; prova da clone pulito registrata lì.
- Verifiche delle famiglie (script e tabelle di revisione): cartella di lavoro della sessione, `ipaexp05/`, non
  versionata; i loro esiti sono riassunti qui.
