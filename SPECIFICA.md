# Specifica 1.0 (5/11/2026) — Monitoraggio PVL e Amministrazione trasparente

Sostituisce la bozza 0.3 (impianto R1/R2/R3, nella storia git). Recepisce le direttive di Fabio del 5/11/2026
(terzo giro, conversazione serale). Gli obiettivi sono i 4 del [`README.md`](README.md); architettura e
motivazioni in [`ANALISI-ARCHITETTURA.md`](ANALISI-ARCHITETTURA.md); i passi in [`ROADMAP.md`](ROADMAP.md).
Le decisioni sono di Fabio: questa specifica è **approvata nei principi, da rivedere nei dettagli segnati [?]**.

## 0. Lingue e convenzioni (Fabio, 5/11)

- **Codice in inglese**: nomi di pacchetti, moduli, directory, file, variabili, funzioni, comandi CLI, tabelle
  e colonne, chiavi JSON degli schemi. Esempio: `core/`, `registry/`, `products/pvl/`, `scan`, `export`,
  `entity_id`, non `nucleo/`, `sonde/`, `esporta`.
- **Documentazione, commit, cruscotti, articoli e comunicazioni in italiano** (il pubblico è italiano).
- Il codice attuale (1.2.0, nomi italiani) migra all'inglese durante la ristrutturazione a pacchetti (R2 della
  roadmap): il codice nuovo nasce in inglese; i moduli esistenti si rinominano al momento dello spostamento
  nel pacchetto di destinazione, mai con un rinomina-tutto cieco.
- **Stato al 6/11/2026 (R0.5):** fatto lo spostamento di tutti i moduli nei percorsi inglesi (`core/`,
  `core/probes/`, `registry/`, `products/at/`), con alias nei vecchi percorsi `nucleo/` e `profili/` per
  comandi, cron e script; fatte anche le costanti e le funzioni di `core/common`. **Restano in italiano, per
  scelta:**
  1. i nomi interni dei moduli della 1.2.x (funzioni, variabili locali): si traducono quando il modulo
     viene riscritto sul nucleo nuovo (R3 per le sonde, R4 per l'AT), con le fixture di invarianza a fare
     da rete;
  2. **chiavi dei dati e colonne** (`esito`, `dettaglio`, tabelle `enti`/`misure` di `stato.sqlite`, colonne
     del CSV pubblicato): sono un formato pubblicato. Si passa all'inglese solo con un cambio dichiarato di
     schema (major), una tabella di corrispondenza in METODO.md e una migrazione del database; mai in
     silenzio;
  3. i valori della tassonomia (`accessibile`, `tls invalido`, …): sono testi per il pubblico italiano;
     nello schema 1.0 avranno un codice inglese stabile accanto all'etichetta italiana.
- **User-Agent:** dichiarano ancora `visibilita-pa/1.2` e la pagina di analisi-spesa-ict. Cambiarli è una
  decisione di comunicazione verso i siti misurati, quindi spetta a Fabio (§7).

## 0-bis. Il metodo è documentato, sempre (Fabio, 5/11)

Tutta la metodologia è **documentata religiosamente e tenuta aggiornata**, per rigorosa valenza scientifica e
amministrativa: ogni stakeholder (ente, ANAC, gestore di piattaforma, pubblico, un giudice) deve poter vedere
**quale controllo è stato fatto** per dimostrare l'eventuale incoerenza. Attuazione:

- [`METODO.md`](METODO.md) è la fonte canonica, **versionata** (Registro delle revisioni): ogni cambiamento di
  misura o di classificazione arriva nello stesso commit con l'aggiornamento del metodo; la versione viaggia
  in ogni esito e in ogni export; le fixture di invarianza bloccano i cambi silenziosi.
- Ogni run cita versione del metodo e commit del codice (`git tag run/<run_id>`); ogni numero pubblicato è
  rigenerabile (§1).
- Il sito pubblico ha una pagina **«Metodo»** generata da METODO.md, e ogni pagina di violazione (§2.5) spiega
  definizione, norma, **come si misura e con quali prove**; ogni esito in pagina linka le sue prove (sha256,
  tracce, origine, client, data).
- Le schede normative (PVL in R2, AT in R4) distinguono sempre **[V] verificato** da **[R] riferito**.

## 1. Open data: criteri di erogazione e versionamento

I dati di output sono **feed open data versionati**, pensati per le analisi longitudinali.

- **Un dataset per giro**: `runs/<run_id>/` (es. `runs/2026-12/`), **immutabile** una volta chiuso. Correzioni
  = nuova directory `runs/2026-12r1/` con nota; mai riscrittura.
- **Formati**: CSV (consumo semplice) + NDJSON (dettaglio con prove) + Parquet (serie lunghe); ogni directory
  ha `manifest.json` con sha256 di ogni file, versione dello schema, data di generazione, conteggi di
  controllo.
- **Schemi versionati** (semver, `schemas/<name>/<major.minor>.schema.json`): un campo si aggiunge con minor,
  si cambia o si toglie solo con major; ogni riga porta `schema_version`. Chiavi stabili per il longitudinale:
  `entity_id` (codice fiscale dell'ente), `cig`, `site_id` (host normalizzato), `url_id` (sha256 dell'URL
  normalizzato), `run_id`.
- **Serie storiche**: `series/by-entity.parquet` e `series/by-cig.parquet`, ricostruibili dai run (il run è la
  fonte di verità); `changes/<run_id>.csv` = diff rispetto al run precedente (il «registro dei cambiamenti»).
- **Pubblicazione**: repository dati separato su GitHub (nome da decidere, §7), GitHub Pages quando Fabio
  rende pubblico; licenza **CC BY 4.0**; `latest` è un puntatore (file `LATEST` con il run_id), mai una copia.
- Ogni numero pubblicato è rigenerabile da `runs/` + codice taggato (`git tag run/<run_id>`).

## 2. Cruscotti esterni: prima il disegno, con dati finti

Le **dashboard esterne si definiscono subito con dati dummy** e si rivedono con Fabio prima di costruire la
pipeline vera. Sito statico (generatore nostro, HTML+CSS+JS senza backend), pagine:

1. **Panoramica nazionale**: contatori (enti, CIG, violazioni per classe), ripartizione per regione e
   categoria di ente, trend mensile.
2. **Pagina ente** (una per ente, la «bella pagina web per ente»): anagrafica e siti; mappa delle risorse AT
   (quali host ospitano che cosa, §5); esiti PVL per CIG con prove; esiti AT per sezione; storico dei
   cambiamenti dell'ente; stato delle notifiche (preparata il, inviata il, esito, ri-notificata il).
3. **Pagina RUP** (nome e iniziale del cognome): CIG seguiti e loro stato. Non pubblica finché Fabio non
   decide (ANALISI A4).
4. **Pagina piattaforma/hoster**: enti e CIG serviti, violazioni proprie della piattaforma, «quanto si
   sistemerebbe in un colpo solo».
5. **Pagina violazione** (una per classe della tassonomia): definizione, norma, come si misura, enti
   coinvolti, andamento.
6. **Registro dei cambiamenti** e trend per ente e per categoria di ente.
7. **Articoli** (§6): analisi generate dal software.
8. **Pagina «Metodo»**: generata da METODO.md, con il registro delle revisioni e la versione usata da ogni run (§0-bis).

Dati finti: `tools/make_dummy_data.py` genera un run sintetico realistico (distribuzioni prese dal pilota);
le pagine si costruiscono su quello. Revisione con Fabio → poi si collega la pipeline vera.

## 3. Prodotto PVL: norma e pipeline a livelli

### 3.1 Scheda normativa (verificata in `analisi-spesa-ict/docs/progetto/normativa-documenti-gara/`; [R] = riferito, da verificare)

**Da quando c'è l'obbligo.** Nel regime nuovo decorre dal **1/1/2024**: pubblicità legale tramite BDNCP per le
procedure avviate da quella data (d.lgs. 36/2023 artt. 27 e 225 c.2; del. ANAC 263/2023; trasmissione tramite
le piattaforme certificate, del. 264/2023 art. 3 come modificata dalla 601/2023). Prima del 1/1/2024: regime
GURI/albo, fuori perimetro.

**Su quali contratti.** Tutte le procedure del codice (lavori, servizi, forniture), **affidamenti diretti
compresi**; soggetti dell'art. 2-bis d.lgs. 33/2013 (del. 264 art. 2.2). Nota: alcune **schede ANAC non
prevedono il campo link** (adesioni, in house): lì il destinatario della raccomandazione è ANAC, non l'ente
(raccomandazione R30). L'art. 88 c.1 per gli AD è di applicazione incerta; restano vincolanti l'art. 27 c.3 e
la del. 263 art. 6.2 (scheda normativa, obiezioni).

**Le caratteristiche che il link PVL deve avere** (da rilevare e riscontrare *religiosamente*, una misura per
ciascuna):

| # | caratteristica | norma | misura |
|---|---|---|---|
| C1 | il campo `documenti_di_gara_link` **esiste** nell'avviso | art. 85 c.4 (art. 50 c.8-9 sotto soglia; AD [I]); art. 88 c.1; del. 263 art. 6.2; del. 264 All. 1 | dal mirror BDNCP/PVL, senza rete (livello 0) |
| C1-bis | la **procedura è pubblicata** in BDNCP (CIG perfezionato) | art. 27 c.1-2; artt. 84-85; precedente **del. ANAC 529/2025** (CIG non perfezionato, Telese Terme) [V] | dal mirror (CIG senza pubblicazione) |
| C2 | l'URL è **valido, https, pubblico**: niente credenziali, login, registrazione, CAPTCHA | **art. 85 c.4** (art. 50 c.8-9 sotto soglia); del. 263 art. 6.2 [V]; «senza credenziali» [I]; https buona pratica, non obbligo | sintassi + scansione |
| C3 | è **raggiungibile**: DNS, TLS, HTTP 200 reale (non soft-404) | art. 27 c.3 («costantemente accessibile attraverso il collegamento») | scansione multi-origine |
| C4 | è **stabile nel tempo** (permalink) | art. 85 c.4 («disponibilità fino a…»); art. 27 c.3 [V]; «permalink» [I] | stesso URL rimisurato ogni mese; redirect e cambi registrati |
| C5 | porta **all'atto della specifica procedura**, non a una home o a un elenco generico | art. 85 c.4 (documenti accessibili «attraverso il collegamento») **[I]**; art. 88 c.1. «Pubblicità solo apparente» è di dsgaonline [R], NON della del. 529 | classificatore: regole (CIG/oggetto in pagina, PDF presenti) + LLM sul residuo + campione umano |
| C6 | i **documenti ci sono e sono completi** (per gli AD: gli atti dell'All. 1, delibera a contrarre compresa) | art. 88 c.1; del. 264 All. 1; d.lgs. 33/2013 art. 6 | documenti scaricabili; sha256 e WARC |
| C7 | resta disponibile **fino al completamento della procedura e all'esecuzione del contratto** (e 5 anni ex art. 8 c.3 d.lgs. 33/2013) | **art. 85 c.4** [V]; del. 263 art. 6.2 [V] | finestra di obbligo per CIG; fuori finestra = dato, non violazione |
| C8 | la pagina è **indicizzabile** (robots, meta, X-Robots-Tag) e, come esito, **indicizzata** | art. 9 d.lgs. 33/2013 (sezioni AT); per la PVL è **indicatore** finché la qualificazione non è verificata | profilo robots + verifica di indicizzazione effettiva |
| C9 | gli **effetti legali decorrono dalla pubblicazione in BDNCP**: un link rotto mina la decorrenza | art. 27 c.1-2 | derivata da C1-C7 per CIG con le date |

**Verifica del 6/11 (R2.1):** base di ogni riga, livelli [V]/[I]/[R] e prove in [`normativa/PVL.md`](normativa/PVL.md). La del. ANAC 529/2025 **non** parla del link: è un caso di CIG mai pubblicato (C1-bis); la norma primaria sul link è l'**art. 85 c.4** (e art. 50 c.8-9 per il sotto soglia). Le righe [I] vanno validate da un giurista prima delle PEC.

### 3.2 Pipeline a livelli (dal mirror alla scansione)

- **Livello 0 — dal mirror ANAC, senza rete** (`analisi-spesa-ict`, `lavoro/pvl/*.csv` + mirror BDNCP): **due** irregolarità: C1-bis (procedura con CIG mai pubblicata, il caso della del. 529) e C1 (link assente);
  perimetro esatto dell'obbligo (procedure dal 1/1/2024, per tipo di scheda); **prima irregolarità: i CIG che
  dovevano avere il link e non lo hanno** (campo vuoto, o procedura senza avviso PVL), con la riserva R30 per
  le schede senza campo. Base esistente: 2.786.223 CIG con avviso PVL, 174.834 non riconciliati in BDNCP 2024
  (`esiti/pvl-link-cig/2026-11-04/`), copertura del link per scheda (AD3 96,1 %, A2_29 48,7 %, …). **Da
  riscontrare con certezza**: regole di riconciliazione documentate, conteggio per scheda/anno/ente, e lista
  esplicita dei casi non decidibili dal solo mirror.
- **Livello 1 — raggiungibilità** (C2-C4): scansione dei CIG **con** link, deduplicata per URL e per modello
  di URL di piattaforma, multi-origine (§4).
- **Livello 2 — qualità** (C5-C6): diretto all'atto, documenti presenti; regole + LLM + campione umano.
- **Livello 3 — indicizzabilità e indicizzazione** (C8).

Ogni livello produce il suo feed (§1) e alimenta le pagine ente/piattaforma/violazione.

## 4. Origini di misura e anti-blacklist

- **Base**: il server attuale (51.158.36.151, account attuale), `nice`, ritmo **per IP di destinazione**
  (≥ 5 s, un filo per IP), budget di richieste per host e per giorno.
- **Verifica blacklist** (prima del prossimo giro): rimisurare dal portatile e da Tor i casi «TCP accettato,
  nessuna risposta» (Boxxapps/Halley, 15 nel pilota) e i 509 Spaggiari, per stabilire se l'IP del server è già
  in lista nera; esito scritto in DIAGNOSI-BETA.md.
- **Exit alternativi**: **Tor** (scelta del paese di uscita) e **VPNGate**, integrati nel nucleo come
  `origins`: ogni misura registra `origin_id` (`server` / `tor-<exit>` / `vpngate-<id>` / `fabio-browser`);
  rotazione per non insistere dallo stesso exit; stessa disciplina di ritmo da ogni origine.
- **Browser/computer di Fabio** (origine residenziale, solo AT): notturno 01-06, un host alla volta, lista
  firmata dal server, risultati con sha256 (PIANO §3). Misure TLS escluse (Bitdefender).
- **Prove**: la regola del 5/11 resta — le prove delle violazioni vengono **solo da origini controllate**
  (server, portatile/browser di Fabio); Tor e VPNGate servono a misurare e diagnosticare. [? confermare]

## 5. Prodotto AT: osservatorio autonomo, integrato con la PVL

L'osservatorio AT è **integrato con la PVL ma autonomo nella sua vita e nel rapporto con gli enti** (Fabio,
5/11 sera): universo proprio (tutti gli enti, anche quelli senza CIG recenti), norma propria, ciclo di
notifica proprio, metriche proprie. Con la PVL condivide il nucleo tecnico, il registro degli enti, la
pagina ente e il sito.

### 5.1 Autonomia: norma, universo, ciclo

- **Norma propria**: d.lgs. 33/2013 — art. 9 c.1 (vietati «filtri e altre soluzioni tecniche» che impediscono
  ai motori di indicizzare e cercare nella sezione), artt. 6-8 (qualità, completezza, aggiornamento), art. 8
  c.3 (durata), art. 5 (accesso civico come leva), art. 43 (RPCT); Allegato A (struttura delle sottosezioni);
  delibera ANAC 1310/2016 e griglie OIV [R, da schedare in R4]; linee guida AgID per i siti PA. La scheda
  normativa AT è un deliverable di R4, come quella PVL lo è di R2.
- **Universo proprio**: tutti gli ~30.700 enti (IndicePA + L.190 + anagrafica ANAC), vivano o no appalti
  recenti; portali regionali di acquisto compresi.
- **Ciclo proprio con l'ente**: scansione mensile → esiti per risorsa → casi → **PEC AT** (la seconda delle
  due per ente per ciclo, separata da quella PVL) → scansione successiva → verifica del cambiamento →
  ri-notifica. Un ente può essere perfettamente in regola sulla PVL e gravemente fuori sull'AT, o viceversa:
  le due vite non si mescolano mai negli esiti, nelle PEC e nelle metriche.
- **Punti di integrazione con la PVL** (soli): registro enti comune; `at_map` incrocia gli host dei PDF con i
  domini dei link PVL (§5.2); pagina ente unica con le due viste; rendiconto ANAC unico per ciclo con le due
  sezioni.

### 5.2 `at_map`: la base dati delle risorse AT per ente

Per ogni ente, **tutte le risorse che ospitano l'Amministrazione trasparente**, ciascuna con i propri esiti
(perché **non tutte sono accessibili allo stesso modo**):

- `entity_id`; elenco di `resource` con: `resource_id`, `kind` (`institutional_site` | `at_section` |
  `at_subsection` | `doc_host` | `procurement_platform` | `regional_portal` | `albo` [solo rilevazione, mai
  re-esposto]), `host`, `url`, `relation` (stesso dominio / sottodominio / dominio terzo),
  `discovered_via` (link dalla home | ricerca interna | URL L.190/ANAC | link PVL | redirect), `platform`
  (famiglia di piattaforma), `first_seen`, `last_seen`.
- **Sottosezioni**: almeno «Bandi di gara e contratti» (All. A) mappata sempre; le altre a campione finché il
  costo non è noto. Se la sottosezione vive su un **host diverso** dalla sezione (frequente: trasparenza su
  dominio terzo, PDF su un altro), ogni host è una risorsa con i suoi esiti.
- **Host dei documenti**: dove stanno fisicamente i **PDF di bandi e affidamenti**, scoperti sia dai link
  della sezione sia dai domini dei link PVL dell'ente: l'incrocio dice se le **fonti multiple** (sezione AT,
  piattaforma e-procurement, portale regionale, albo) pubblicano le stesse cose e se sono accessibili allo
  stesso modo.
- Lo schema JSON (`at_map`) si aggiunge ai contratti di R0.6.

### 5.3 Misure: tre accessi, scala di client, tre origini

- **Tre accessi** per ogni sezione: dalla **home cliccando i link** (testo, alt/title/aria, menu JS, DOM
  renderizzato), dalla **ricerca interna** (presenza e funzionamento, con un CIG o un oggetto campione),
  dagli **URL diretti** (L.190/ANAC). Il confronto delle vie (coincidono / stessa sezione / diverse) è un
  esito, come nel 1.2.0.
- **Scala di client** (si sale solo se il precedente è respinto; il costo si ferma al primo accettato):
  bot dichiarato → curl con UA browser → Playwright headless → **Chrome reale (Selenium/
  undetected-chromedriver) con mitigazioni anti-scraping**, su Xvfb. Mai CAPTCHA risolti, mai login, UA
  sostituito solo manualmente per sito (AGENTS §3). La ricerca interna si valuta **solo su pagine accettate**
  (lezione del pilota).
- **Tre origini**: server (base) → Tor/VPNGate (conferma e diagnosi, `origin_id` registrato) → **browser di
  Fabio** (residenziale, notturno, solo per ciò che dalle altre due resta inaccessibile). La matrice
  risorsa × origine × client è il dato; le prove da origini controllate.

### 5.4 Tassonomia delle condizioni effettive (riproducibile)

Due livelli, entrambi deterministici (`core/outcomes`, evoluzione di `diagnosi/esito.py`):

1. **Per risorsa**: esito tecnico (accessibile / irraggiungibile / tls invalido / accesso negato a tutti /
   WAF-anti-bot / bloccato da robots / noindex / sezione non individuata / url non valido / limite di
   traffico), con meccanismo, segnali, prove (sha256, tracce), origine e client; più gli attributi
   di indicizzabilità (robots, meta, header) e, come esito, l'indicizzazione effettiva.
2. **Per ente** (aggregato per la pagina e per le PEC): pienamente accessibile e indicizzabile ·
   accessibile ma non indicizzabile (motori esclusi: violazione art. 9) · accessibile solo a browser
   (bot e crawler respinti) · bloccato dal datacenter (accessibile solo da residenziale) · sezione
   introvabile dalla home (navigabilità) · sezione assente o irraggiungibile · fonti discordanti (le
   fonti multiple non pubblicano le stesse cose). Ogni classe ha definizione, norma e misura nella pagina
   violazione (§2.5); le soglie di persistenza (≥ 3 misure, giorni diversi) valgono per tutte.

### 5.5 Pagina ente, cambiamenti, vigilanza AT

- **Pagina ente** (§2.2): la vista AT mostra `at_map` (che cosa è ospitato dove), la matrice degli esiti, lo
  stato aggregato, le prove, e lo **storico**: ogni run successivo produce il diff per risorsa e per ente
  (migliorato / peggiorato / invariato), alimenta il registro dei cambiamenti e il trend.
- **Vigilanza AT**: i casi AT generano la PEC AT del ciclo (§6); al ciclo successivo la scansione verifica il
  cambiamento: migliorato → registrato con merito in pagina; invariato → **ri-notifica** che cita la
  precedente. Metriche proprie: tasso di correzione AT per ente, categoria, hoster e classe di violazione.

## 6. Vigilanza proattiva e articoli

- **Ciclo mensile**: scansione → casi → notifiche preparate (PEC: due per ente per ciclo, PVL e AT; **le
  invia solo Fabio**) → scansione successiva → verifica dei miglioramenti → **ri-notifica di ciò che resta
  sbagliato quel mese**, guidata dal registro invii/risposte (mai due notifiche identiche senza menzione della
  precedente). Rendiconto per ANAC a ogni ciclo: vigilanza proattiva rivolta agli enti, con piena cognizione e
  visibilità di ANAC.
- **Articoli generati dal software** nelle dashboard: «i principali hoster di PVL invalide», «gli hoster AT
  che in un colpo solo rimetterebbero visibili e accessibili N enti» (ai motori, alle IA, dagli IP datacenter,
  agli UA di crawler e automatismi), «le violazioni più diffuse del mese». Template + dati del run; ogni
  numero linka la misura. Pubblicazione solo dopo revisione di Fabio. [? flusso di approvazione]

## 7. Decisioni aperte (Fabio)

1. Nome e organizzazione del **repo dati** (§1).
2. Pagina RUP pubblica sì/no (§2.3).
3. Conferma della regola sulle prove con Tor/VPNGate (§4).
4. Flusso di approvazione degli articoli (§6).
5. Dominio e server del re-indicizzatore, testi PEC, nomi pubblici dei prodotti (PIANO §5).
6. Commento su #61 con i numeri del pilota.
7. User-Agent dei client (oggi `visibilita-pa/1.2` + pagina di analisi-spesa-ict): nuovo nome e nuova pagina del progetto (§0).
8. Macro-blocchi accesso civico e whistleblowing (§8): approvazione del perimetro; per il whistleblowing,
   accessibilità d'uso, web o entrambe.

### 5.6 Non trovati, pagina dell'ente SEO e verifica partecipata (5/12/2026, decisione di Fabio)

- **Non trovati = possibili errori nostri.** Un ente senza sezione AT o senza pagina dell'accesso civico trovata non
  è una non conformità: prima si cercano i nostri difetti per gruppi di firma tecnica, poi si verifica a mano un
  campione stratificato. Solo il residuo diventa «non conformità candidata».
- **Pagina dell'ente.** Una per ente, pubblica e molto SEO friendly: che cosa è stato testato e misurato, esiti per
  pilastro con doppia statistica, cambiamenti, come verificare, modulo per suggerire l'indirizzo giusto (verificato
  dal software). Title, description, canonical, JSON-LD, sitemap con `lastmod`, testo leggibile senza JavaScript.
- **Verifica partecipata.** In ultima istanza, una campagna per volta (AT, accesso civico o whistleblowing): messaggio
  al protocollo dell'ente, all'attenzione RPCT/RT. Il messaggio spiega gli scopi della misura e dice che il rilievo
  è probabilmente un limite tecnico nostro. Rimanda alla pagina dell'ente e chiede l'indirizzo della sezione, via
  modulo o risposta email. Ringrazia e invita alla chat di collaborazione del progetto. La non conformità si valida
  solo dopo lo scambio. Oggi **nessun invio** (§6, regola «nessuna comunicazione» finché Fabio non decide).
  Dettagli: `decisions/verification-campaign-2026-12-05.md`, ROADMAP R13.

## 8. Macro-blocchi futuri: accesso civico e whistleblowing (3/12/2026, proposta da approvare)

Richiesta di Fabio del 3/12: lo stesso quadro di AT e PVL vale per altre regole di trasparenza. I due blocchi qui
sotto sono **definiti, non sviluppati**; si sviluppano dopo la pulizia del ciclo continuo di AT e PVL (ROADMAP R10).
Condividono con AT e PVL l'imbuto di scoperta a livelli (statico, JavaScript, interazione, Chrome, linea di casa,
modello linguistico solo sul residuo), il modello di stato (tentativi e rilievi, `measured` → `confirmed` /
`candidate` / `not_decidable`), le prove (WARC, sha256, marca temporale, pacchetto «perizia») e le istantanee
longitudinali con la versione del metodo. Confronto completo: `docs/PERCORSI-PROBATORI.md` §9.

- **Accesso civico (pilota).** Per ogni ente, nella sezione AT «Altri contenuti – Accesso civico»: ufficio competente,
  modalità e recapiti (art. 5 c.3 d.lgs. 33/2013, del. ANAC 1310/2016 all. 1); titolare del potere sostitutivo (art. 2
  c.9-bis l. 241/1990); registro degli accessi, che è una raccomandazione (LG ANAC 1309/2016), mai una violazione.
  Norme in `normativa/FOIA-ACCESSO-CIVICO.md`; pilota in `docs/FOIA-PILOT.md`; scelte aperte nella scheda D12.
- **Whistleblowing (in progettazione).** Per ogni ente: pagina dedicata e informazioni sul canale interno (d.lgs.
  24/2023 [R]); canale utilizzabile e aperto a segnalanti esterni; software della piattaforma con versione; canali
  (piattaforma, email/PEC, telefono, orale, canale esterno ANAC); accessibilità d'uso (nessun login da dipendente,
  anonimato, SPID/CIE) e, se Fabio lo conferma, accessibilità web; piano anticorruzione (PIAO o PTPCT) pubblicato e
  coerente con il PNA [R]. Mai una segnalazione di prova né un account. Definizioni importate dal progetto
  Whistleblowing Monitor Italia: `docs/WHISTLEBLOWING-DEFINIZIONI.md`. Le norme [R] vanno verificate e archiviate in
  `normativa/` prima di diventare regole.
- **Stadio attivo finale (ultima fase, non implementata).** Dopo tutta la misura passiva dei quattro blocchi, per i
  soli rilievi confermati di un obbligo di pubblicazione: una richiesta di accesso civico semplice (art. 5 c.1 d.lgs.
  33/2013) come sonda. La risposta dice se il documento c'era (nostro falso negativo), se l'ente lo pubblica
  (correzione) o se tace. Si innesta sulla piattaforma di accesso civico massivo di analisi-spesa-ict (#58) e parte
  solo con una decisione di Fabio che sciolga la regola «nessuna comunicazione». Analisi:
  `docs/PERCORSI-PROBATORI.md` §5.6 e Appendice; ROADMAP R12.
