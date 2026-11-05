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
| C1 | il campo `documenti_di_gara_link` **esiste** nell'avviso | art. 88 c.1; art. 27 c.3; del. 263 art. 6.2; del. 264 All. 1 | dal mirror BDNCP/PVL, senza rete (livello 0) |
| C2 | l'URL è **valido, https, pubblico**: niente credenziali, login, registrazione, CAPTCHA | del. 263 art. 6.2 («rendono accessibili»); del. 529/2025 [R] | sintassi + scansione |
| C3 | è **raggiungibile**: DNS, TLS, HTTP 200 reale (non soft-404) | art. 27 c.3 («costantemente accessibile attraverso il collegamento») | scansione multi-origine |
| C4 | è **stabile nel tempo** (permalink) | art. 27 c.3 («costantemente»); del. 529/2025 [R] | stesso URL rimisurato ogni mese; redirect e cambi registrati |
| C5 | porta **all'atto della specifica procedura**, non a una home o a un elenco generico (altrimenti pubblicità «solo apparente») | del. 529/2025 [R]; art. 88 c.1 | classificatore: regole (CIG/oggetto in pagina, PDF presenti) + LLM sul residuo + campione umano |
| C6 | i **documenti ci sono e sono completi** (per gli AD: gli atti dell'All. 1, delibera a contrarre compresa) | art. 88 c.1; del. 264 All. 1; d.lgs. 33/2013 art. 6 | documenti scaricabili; sha256 e WARC |
| C7 | resta disponibile **fino al completamento della procedura e all'esecuzione del contratto** (e 5 anni ex art. 8 c.3 d.lgs. 33/2013) | del. 263 art. 6.2 | finestra di obbligo per CIG; fuori finestra = dato, non violazione |
| C8 | la pagina è **indicizzabile** (robots, meta, X-Robots-Tag) e, come esito, **indicizzata** | art. 9 d.lgs. 33/2013 (sezioni AT); per la PVL è **indicatore** finché la qualificazione non è verificata | profilo robots + verifica di indicizzazione effettiva |
| C9 | gli **effetti legali decorrono dalla pubblicazione in BDNCP**: un link rotto mina la decorrenza | art. 27 c.1-2 | derivata da C1-C7 per CIG con le date |

Compiti normativi aperti (livello 0): scaricare e verificare la **del. ANAC 529/2025** e gli **artt. 83-85**
citati da dsgaonline (14/2/2026, <https://dsgaonline.it/2026/02/14/pubblicita-legale-bdncp-link-anac-form-scuole/>),
oggi [R]; aggiornare la scheda normativa in analisi-spesa-ict.

### 3.2 Pipeline a livelli (dal mirror alla scansione)

- **Livello 0 — dal mirror ANAC, senza rete** (`analisi-spesa-ict`, `lavoro/pvl/*.csv` + mirror BDNCP):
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

## 5. Prodotto AT: base dati per ente, tassonomia, pagina e cambiamenti

- **Base dati per ente** (`at_map`, nel registro): per ogni ente, **tutte le risorse che ospitano
  l'Amministrazione trasparente**: sito istituzionale; sezione AT (stesso dominio / sottodominio / dominio
  terzo); host terzi che servono i **PDF** di bandi e affidamenti (incrociati con i domini dei link PVL); le
  **fonti multiple** in cui compaiono bandi e affidamenti (sezione AT, albo [solo rilevazione], piattaforma di
  e-procurement, portale regionale), con l'annotazione che **non tutte sono accessibili allo stesso modo**:
  ogni risorsa ha i propri esiti.
- **Tre accessi misurati**: dalla home cliccando i link, dalla ricerca interna, dagli URL diretti (L.190/
  ANAC). Motore: Playwright per la massa + **Chrome reale (Selenium/undetected-chromedriver) con mitigazioni
  anti-scraping** per i casi respinti; tre origini: server, Tor/VPNGate, browser di Fabio per ciò che resta
  inaccessibile.
- **Tassonomia delle condizioni effettive**: riproducibile e deterministica (`core/outcomes`), un esito per
  risorsa × origine × client, con meccanismo, prove (sha256, tracce) e norma collegata. È l'evoluzione di
  `diagnosi/esito.py` della 1.2.0.
- **Pagina ente** (§2.2) e **cambiamenti**: ogni run produce il diff per ente rispetto al precedente
  (migliorato / peggiorato / invariato), mostrato nella pagina e nel registro dei cambiamenti.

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
