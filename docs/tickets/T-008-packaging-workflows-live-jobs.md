# T-008 · Impacchettare il Transparency Monitor: esiti, workflow visuali, cruscotto live dei lavori

- **Aperto:** 14/12/2026, richiesta di Fabio: «Dobbiamo impacchettare al meglio il transparency monitor, rivediamo i
  rendiconti di outcome e statistiche, introduciamo workflow visuali che spiegano come funziona ovunque e una
  dashboard live che mostra job schedulati di controllo, ricontrollo o che devono partire o sono finiti».
- **Ticket GitHub:** da aprire quando mxmap.it avrà l'accesso a `gh` (regola «un ticket per lavoro», 13/12); fino ad
  allora vale questo file, e ogni commit cita `T-008`.
- **Collegati:** `tools/build_status.py`, `visibilita_pa/dashboards/portal.py` (pagina «Lavori in corso»),
  `scripts/jobs_watchdog.sh`, `pipeline/stages.json`, `visibilita_pa/dashboards/violation_diagrams.py`.

## Perché

- **Lavori in corso è scollegata dalla realtà.** I lotti sono scritti a mano in `build_status.py`, e oggi la controprova
  da casa di dicembre (in corso dal 12/12) risulta «conclusa» perché la scheda guarda ancora il marcatore di novembre.
- **Mancano diversi lavori:** le righe del watchdog, i cron (sito, stato, backup, snapshot, OONI, fine finestra) e le
  dipendenze («parte dopo X», «aspetta il tunnel», «solo di notte»).
- **Non si vede come funziona il Monitor:** ci sono diagrammi per le violazioni e per il perimetro, ma non per il
  flusso di misura (imbuto AT, regola dei 3 giorni PVL, controprova da casa, conferma dei negativi, rilascio).

## Piano

### Fase 1 — un solo registro dei lavori e un cruscotto live

- [x] `pipeline/jobs.json`: ogni lavoro (watchdog, cron, a mano) con id, titolo, pilastro, tipo (misura,
      ricontrollo, controprova, scoperta, pubblicazione, manutenzione), che cosa fa, innesco (watchdog o cron),
      condizioni (notte, tunnel, dopo un altro lavoro), log, lock, marcatore, file di stop e avanzamento.
- [x] `tools/build_status.py` legge il registro e calcola lo stato: in corso, pronto, in attesa (con il motivo),
      pianificato (prossima esecuzione del cron), fermo, concluso (con la data).
- [x] Test: ogni riga `job`/`script_job` del watchdog ha una voce nel registro; parser cron; stati.
- [x] Pagina «Lavori in corso»: contatori per stato, filtri per pilastro e tipo, le prossime 24 ore, le catene di
      dipendenza, il tunnel e la finestra.

### Fase 2 — workflow visuali ovunque

- [x] Generatore SVG dei flussi (stesso stile dei diagrammi delle violazioni: colori fissi su fondo chiaro, validi anche per le slide, scaricabili).
- [x] Flussi: pipeline complessiva; AT (imbuto L0-L5, mappa, ricontrollo, conferma dei negativi); PVL (livello 1,
      regola dei 3 giorni, controprova da casa); FOIA; rilascio e snapshot.
- [x] Nelle pagine: pagina nuova «Come funziona» (menu e piè di pagina), home, metodo, PVL, gruppi AT e PVL di
      Violazioni; ogni lavoro di «Lavori in corso» rimanda al suo flusso.

### Fase 3 — revisione dei rendiconti di esito e delle statistiche

- [ ] Rileggere statistiche, violazioni e pagine dei pilastri: denominatori espliciti, stessi numeri tra le pagine,
      stato della misura (provvisorio o confermato) e data di ogni cifra.
- [ ] Un «rendiconto di esito» per ogni giro: universo, misurati, esiti per classe, confermati, in attesa.
- [ ] Integrare il giro PVL di dicembre quando la controprova da casa finisce (STATE.md, punto di ripresa).

### Fase 3 — rilievi della revisione del 14/12 (run.json del 12/12, da verificare uno per uno prima di correggere)

- [x] R1 · pvl.html, passo «Link raggiungibile»: 0 candidati perché `unreachable_candidate` (103.391 CIG) non è letto
      (`PVL_STEPS`, un codice per passo). Ogni passo deve sommare più codici.
- [x] R2 · pvl.html, passo «Link scritto bene»: solo `link_malformed`; anche refuso dell'host, .gov.it scaduto, host
      interno (25.163 in tutto).
- [x] R3 · candidati PVL diversi tra le pagine: 237.487 (home, pvl: `confidence.split`, «misurato» conta come
      candidato) e 103.391 (approfondimento: solo candidato + ignoto).
- [x] R4 · candidati AT diversi: 1.290 in home e 940 + 1.490 in approfondimento; «19.222 confermati» mescola i
      conformi confermati (15.511) con le violazioni confermate (3.711).
- [x] R5 · (15/12: classe con i suoi numeri, 1.034 candidati = `not_found_from_home` senza sezione da altre vie; confermati solo dopo D7; riga at-confirm-0.1.4 in METODO, attesi rigenerati) `at_missing` «non misurato» (testo fisso in make_real_data e build) mentre l'imbuto ha 1.331
      `not_found_from_home`.
- [x] R6 · (15/12: run_id `<mese>-review` e `months` dal giro del livello 1 PVL, ora 2026-12-review) run etichettato novembre (`run_id` 2026-11-review, `months` fissi) con misure di dicembre.
- [x] R7 · (15/12: blocco `foia` in run.json con giri, date, esiti e stato `experimental`; anche la classe in Violazioni dice «Sperimentale») FOIA fuori da run.json (letto dai manifest di lavoro/), senza run né data; stato contraddittorio
      (sperimentale in statistiche, classe di violazione in Violazioni).
- [ ] R8 · AT: 21.080 sezioni trovate contro 21.652 misurate; universi diversi (24.514 contro 24.771) mai spiegati.
- [x] R9 · home «24.771 enti nel perimetro IPA»: comprende 876 enti fuori IndicePA e 125 autonomi.
- [ ] R10 · «senza sito»: tre cifre (842, 488, 487) con definizioni diverse.
- [ ] R11 · 7 enti `at_compliant` con verdetto `violation_art9`; 128 `not_decidable` dentro `at_not_measured`.
- [ ] R12 · schede della home senza denominatore («su N misurati»; PVL: CIG con link, URL campionati).
- [x] R13 · statistiche PVL per regione: denominatore = tutti i CIG anche non campionati; nota R2.5 fuori luogo.
- [x] R14 · statistiche AT per regione e categoria: confermati + candidati sommati senza dirlo.
- [x] R15 · (15/12, decisione di Fabio: confermati, confidence-0.3; PVL confermati 89.581 → 114.598 CIG) difetti del link PVL (lettura deterministica) mostrati come «candidati»: decidere il livello.
      Proposta del 15/12 (Fabio ha deciso: confermati, il tipo è la motivazione). Oggi sono di livello «misurato», che la scala pubblica mostra come
      «candidato»: link scritto male 18.753 CIG, refuso dell'host 3.614, host interno 2.437, .gov.it scaduto 213.
      **A.** Confermati: il difetto si legge dal testo del link pubblicato nella PVL, senza rete, e non può
      cambiare finché ANAC non corregge l'avviso. **B.** Restano candidati fino alla verifica partecipata.
      **C.** (proposta) Confermati link scritto male e host interno (deterministici); refuso e .gov.it scaduto
      confermati solo con la prova DNS dell'host sbagliato (NXDOMAIN) registrata, altrimenti candidati.
- [ ] R16 · quantità PVL mai mostrate: in attesa 25.948, bloccati ai datacenter 93.022, non campionati 254.412, non
      decidibili 390.231; manca l'imbuto PVL dall'universo all'esito.
- [x] R17 · tabelle «Enti con più casi» delle classi AT ordinate per CIG dell'ente: titolo da chiarire.
- [x] R18 · hero: «quattro obblighi» verificati ogni mese, ma WB è in preparazione e FOIA è sperimentale.
- [ ] R19 · (controprova fatta il 15/12: run_id e «finita/IN CORSO» ora dai dati; resta «R4.5») testi vecchi: «giro AT completo (R4.5) non ancora fatto», «controprova IN CORSO → 03/12».
- [ ] R20 · note sugli uffici con CF proprio: tre sottoinsiemi (1.942 CF/73 enti, 2.976 CF/113 enti, 2.349+627) non
      spiegati.
- [x] R21 · approfondimento: coda non ordinata per il valore mostrato; esito `unstructured` senza etichetta.
- [x] R22 · statistiche, imbuto: «L5» senza etichetta, etichette diverse dalla home (usare `discovery.LABELS`).
- Nota: R5, R6, R7, R15 e i testi di R19 dentro `tools/make_real_data.py` cambiano run.json, quindi anche gli
  attesi di invarianza (`tests/test_invariance.py`, freeze con riga nel Registro di METODO). Si fanno insieme
  all'integrazione del giro PVL di dicembre, che rigenera comunque run.json.
- [ ] Rendiconto di esito per giro, un solo renderer usato in home, PVL, statistiche e approfondimento: intestazione
      (run, date min-max delle misure, versioni), universo, una riga per pilastro (universo → misurati → esiti per
      classe → confermati → in attesa), WB «non misurato».

## Fatto quando

La pagina «Lavori in corso» mostra ogni lavoro reale con lo stato vero, i diagrammi dei flussi sono nelle pagine,
le cifre delle statistiche tornano tra le pagine, i test passano e la CI è verde.

## Registro

- 14/12: fase 1 e 2. Registro `pipeline/jobs.json` (34 lavori: 27 del watchdog o a mano, 7 cron), stato con motivi
  e prossima esecuzione, pagina «Lavori in corso» rifatta (contatori per stato cliccabili, filtri per pilastro e tipo,
  prossime 24 ore, «parte dopo»), 5 flussi SVG e pagina «Come funziona». Corretto: la controprova da casa di dicembre
  risultava «conclusa» (la scheda guardava il marcatore di novembre).
- 14/12: fase 3, prima parte (lato pagine). PVL: i passi della catena sommano più classi (scritto bene: 25.163
  candidati; raggiungibile: 92.476 confermati e 103.391 candidati, prima 0). Approfondimento con le stesse due cifre
  della Panoramica; schede per livello etichettate «conformi e non». Home: perimetro scomposto (23.770 IndicePA,
  876 fuori, 125 articolazioni autonome), denominatore delle sezioni misurate. Hero senza «quattro obblighi».
  Etichette dell'imbuto uguali in home e statistiche. Diagramma AT corretto: L1 indirizzi noti, L2-L3 headless e
  interazione, L4 Chrome desktop (prima L1-L2 e L3-L4 erano sbagliati).
- 14/12: R13 (denominatore PVL per regione = CIG con link campionato, nota corretta), R14 (note «confermate e
  candidate insieme»), R17 (titolo della tabella degli enti nelle classi AT).
