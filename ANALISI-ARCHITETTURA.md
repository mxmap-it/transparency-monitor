# Analisi di architettura: quattro osservatori, un'officina comune (bozza 0.3, 5/11/2026)

Risponde alla richiesta di Fabio del 5/11/2026 (quattro obiettivi: PVL, AT, re-indicizzatore, robots UE) e
sostituisce l'impianto R1/R2/R3 di `SPECIFICA.md` 0.3 per quanto riguarda il **taglio dei progetti**. Stato:
**proposta da approvare**. Decisioni aperte in §9.

---

## 1. I quattro obiettivi, riletti

| # | prodotto | universo | domanda di misura | base normativa | destinatari delle azioni |
|---|---|---|---|---|---|
| **1** | **Osservatorio nazionale della PVL** | ogni CIG con avviso PVL dal 1/1/2024 (2,75 M avvisi, 2,43 M CIG con link) + i CIG senza link | il link pubblicato in BDNCP **c'è**? porta **all'atto** (non a una home)? è **accessibile** senza credenziali? è **indicizzabile**? per quanto tempo? | d.lgs. 36/2023 artt. 20, 25, 27 c.3, 28, 88; del. ANAC 261, 263 (art. 6.2), 264/601/2023; del. 529/2025 [R, da verificare]; d.lgs. 33/2013 artt. 6-9, 37 | ANAC (relazione + rendiconto), ente (RPCT/RT), **RUP** (§6.2), gestori delle piattaforme |
| **2** | **Osservatorio delle sezioni AT** (e portali regionali di acquisto) | tutti gli enti; per ciascuno **tutte** le sezioni AT, su dominio dell'ente, sottodominio o dominio terzo | raggiungibile dalla **home**? accessibile seguendo i link e dagli URL diretti? **indicizzata e indicizzabile** da motori (e IA)? | d.lgs. 33/2013 art. 9 c.1 (motori), artt. 6-8; linee guida AgID siti PA | ANAC, ente (RPCT/RT), gestori di piattaforma |
| **3** | **Re-indicizzatore** | ciò che 1 e 2 misurano come non accessibile/non indicizzabile; in modo generico, ciò che 4 configura | i contenuti tornano trovabili? chi li scansiona (UA, verificati)? quanto si rimanda alle origini? | ripristino della trasparenza; regole privacy (albo escluso) | — (servizio) |
| **4** | **Osservatorio robots/llms.txt PA UE** | **tutti** i siti di **tutte** le PA italiane, delle istituzioni UE, di ogni Stato membro e delle sue agenzie | quanto viene escluso da robots.txt/llms.txt/meta/header, per chi (motori, IA), come cambia nel tempo | nessun obbligo comune: **misura** | pubblico, ricerca |

**Osservazione chiave.** I quattro prodotti fanno **le stesse operazioni tecniche** su **universi diversi**, con
**interpretazioni giuridiche diverse**:

```
universo (fonti) → URL da misurare → sonde (HTTP/TLS/DNS/robots/browser/matrice UA) → evidenza (sha256, log grezzi)
                 → esito tecnico (tassonomia unica) → qualificazione (norma del prodotto) → azioni (PEC, rendiconti)
                 → serie storica e cambiamenti → cruscotti
```

Le prime cinque frecce sono **comuni**; la qualificazione, le azioni e i cruscotti sono **del prodotto**.

## 2. Revisione avversariale degli obiettivi (prima di disegnare)

| # | rischio | perché conta | risposta di progetto |
|---|---|---|---|
| A1 | **Misura falsata dall'origine** (beta: blocchi per IP del datacenter, 509 da sovraccarico, ~560 enti Boxxapps che non rispondono più al nostro IP) | un'accusa sbagliata a migliaia di enti brucia la credibilità dell'osservatorio | ritmo **per IP risolto** (non per nome host); **due origini** (datacenter + nodo residenziale); esito di violazione solo se persistente (≥ 3 misure, giorni diversi) e riprodotto da entrambe le origini o spiegato |
| A2 | **«Bloccato al datacenter» = violazione?** | i motori scansionano da datacenter: un blocco per IP di datacenter **impedisce** l'indicizzazione, salvo liste bianche per Googlebot | si registra l'esito tecnico; la violazione di indicizzabilità si qualifica con **prova d'esito**: la pagina **non risulta indicizzata** (verifica di indicizzazione effettiva, §5.4) |
| A3 | **IA/LLM come requisito normativo** | l'art. 9 c.1 parla di **motori di ricerca**; nessuna norma obbliga ad aprire ai crawler IA | l'accessibilità per IA è un **indicatore** pubblicato, **non** una violazione; nelle PEC solo i motori |
| A4 | **Dashboard «per RUP»** | il RUP è una persona: nome e cognome + «violazione» in pagina pubblica = dato personale, rischio diffamazione, contestazioni | pubblico: aggregati per ente e per **ufficio**; vista per RUP **non pubblica** (solo nella notifica all'ente); verificato 6/11: la BDNCP NON espone il RUP in open data (scheda CIG dietro CAPTCHA); fonti in PIANO.md §RUP, solo per i CIG da notificare |
| A5 | **PEC massive** | decine di migliaia di PEC per CIG o per RUP = rumore, rischio blocco del mittente, nessuna efficacia | **una PEC per ente per ciclo** (mensile/trimestrale) con allegato l'elenco dei CIG; per i RUP la notifica passa **tramite l'ente** (RPCT); per le piattaforme una per gestore; per ANAC un rendiconto per ciclo |
| A6 | **Link «generico»** (home AT, elenco) | [corretto 6/11: la del. 529/2025 NON lo dice; base = art. 85 c.4, interpretazione nostra, v. normativa/PVL.md] rende la pubblicità inefficace: è la violazione più diffusa e la più difficile da misurare in automatico | classificatore «il link porta all'atto?»: regole (pagina con CIG o oggetto, PDF) + LLM sul residuo + revisione a campione |
| A7 | **Durata** | un link morto dopo l'esecuzione del contratto non è violazione | finestra di obbligo per CIG (del. 263 art. 6.2; art. 8 c.3 d.lgs. 33/2013); fuori finestra = solo dato |
| A8 | **Scala** | 2,43 M link, 36.888 domini, concentrati su poche piattaforme | deduplicazione per URL e per **modello di URL** della piattaforma; censimento mensile degli URL distinti con ritmo per IP; browser solo sui casi dubbi |
| A9 | **Re-indicizzatore percepito come sito clone della PA** | rischio phishing/impersonazione, contestazioni, penalizzazione dei motori | dominio chiaramente **non** istituzionale, banner, `canonical` all'originale, nessun logo della PA, pagine di indice proprie (non copie) |
| A10 | **Privacy nel re-indicizzatore** | albo escluso per scelta; ma anche AT e atti di gara contengono dati personali | albo sempre escluso; regole di esclusione esplicite per sito; rimozione su richiesta; copia solo di ciò che è servito ai crawler |
| A11 | **Universo UE** | «tutti i siti di tutte le PA d'Europa» non ha un registro unico | adattatori di fonti per paese + CT logs + domini governativi; copertura **misurata e dichiarata** per paese |
| A12 | **Troppi repo troppo presto** | contratti non stabili (la beta lo dimostra) → modifiche incrociate su 5 repo | §7: officina unica con confini rigidi, split a criterio |

## 3. Componenti (che cosa si scrive una volta sola)

| componente | ruolo | usato da |
|---|---|---|
| **`nucleo`** (libreria) | coda dei giri, ritmo **per IP**, sonde HTTP/TLS/DNS, robots/llms (parser doppio), browser (Playwright, Chrome reale), **matrice UA**, due origini, archivio sha256, log grezzi, tassonomia tecnica, serie storica e **cambiamenti**, export | 1, 2, 3, 4 |
| **`registro-pa`** | anagrafe enti e siti: IndicePA, L.190, BDNCP stazioni appaltanti, PVL, CT logs, DNS; per l'UE adattatori per paese; appartenenza con evidenza | 1, 2, 4 |
| **`campagne`** | qualificazione → **casi** (violazione, ente, prove, norma), stato (aperto, notificato, risolto, ricaduto), modelli di PEC/email per destinatario, **registro invii** e risposte, rendiconti ANAC/ente/piattaforma | 1, 2 (4 solo come segnalazioni facoltative) |
| **`cruscotti`** | generatore di siti statici (Hugo o simile) che legge gli export: pagine per ente, per sito, per piattaforma, **per violazione**, ricerca, trend, registro cambiamenti | 1, 2, 3, 4 |
| **`reindicizzatore`** | reverse proxy + sito generato + sitemap/IndexNow + registro dei passaggi; **configurazione per sito** (perimetro, esclusioni, UA manuale) | 3 (alimentato da 1, 2, 4) |
| profili **`pvl`**, **`at`**, **`robots`** | universo del prodotto, sonde specifiche (es. «il link porta all'atto», CIG campione, ricerca interna), qualificazione normativa | rispettivamente 1, 2, 4 |

**Contratti fra componenti** (versionati, schema JSON): `ente`, `sito`, `url_da_misurare`, `misura` (evidenza
tecnica), `esito` (tassonomia), `caso` (qualificazione), `invio`, `export_giro`. Un prodotto non legge i
dati interni di un altro: legge gli **export** (file) dell'altro. Questo è ciò che permette di separare i
repo senza riscrivere.

## 4. Prodotto 1 – Osservatorio nazionale della PVL

### 4.1 Universo e dati per CIG
- Fonte: API PVL (`documenti_di_gara_link`, `indirizzo_internet_sa`), BDNCP (CIG, SA, procedura, importo,
  date; il RUP NON è esposto in open data: si ricava solo per i CIG da notificare, PIANO.md §RUP), CIG senza avviso (P18). Aggiornamento giornaliero incrementale (cron già da fare).
- Per CIG: presenza del link; **tipo di link** (atto/PDF, pagina della procedura, pagina generica, home);
  accessibilità (tassonomia tecnica); **indicizzabilità** (robots, meta, header, WAF per IP/UA); **indicizzazione
  effettiva** (campione); finestra di obbligo; piattaforma.

### 4.2 Misure (mensili + giornaliere sui nuovi CIG)
1. Link mancante (per tipo di procedura: adesioni, in house…).
2. Risoluzione e risposta (DNS, TLS, HTTP), due origini.
3. Contenuto: login/registrazione/pagamento; CAPTCHA/WAF; solo JS; pagina vuota; **pagina generica** (A6);
   documenti presenti (numero, formati, p7m/scansioni).
4. Indicizzabilità: verdetto robots per i motori; meta/header; matrice UA; indicatore IA (A3).
5. Persistenza e cambiamenti.

### 4.3 Analisi delle piattaforme
Per piattaforma (famiglie già 16 + attribuzione degli «ignoti»): enti, CIG, quota di link accessibili e
indicizzabili, **violazioni autonome della piattaforma** (stesse per tutti i tenant: es. robots.txt della
piattaforma, login obbligatorio), confronto fra piattaforme a parità di tipo di ente. Rendiconto per gestore.

### 4.4 Cruscotti e azioni
- **Pubblico**: Italia, per ente, per categoria di ente, per piattaforma, per **violazione** (pagina per caso con
  prove), ricerca per CIG/ente, trend, registro cambiamenti.
- **ANAC**: rendiconto per ciclo (formato del registro problemi), dataset completo.
- **Ente**: pagina dell'ente con i suoi casi + PEC all'RPCT/RT con l'elenco dei CIG e (non pubblico) dei RUP.
- **Gestori di piattaforma**: casi della piattaforma.
- **Scheda normativa PVL** dedicata, «molto ben fatta»: estende `accessibilita-documenti-normativa.md`
  (#63) con art. 27 c.1-2 (effetti dalla pubblicazione in BDNCP), artt. 83-85 [da verificare: citati da
  dsgaonline], **del. ANAC 529/2025** [R, da scaricare e verificare], obblighi per gli affidamenti diretti
  (decisione a contrarre in AT + permalink nell'ANAC Form), requisiti del link (stabile, https, senza
  credenziali, diretto all'atto), fonti secondarie (dsgaonline 14/2/2026) marcate [R].

## 5. Prodotto 2 – Osservatorio delle sezioni AT (e portali di acquisto)

### 5.1 Universo
Tutti gli enti (registro-pa) + **portali regionali e nazionali di acquisto** (Sintel, START, EmPULIA, SATER,
Soresa, MePA…, già nella mappa dei sistemi #57). Per ente l'insieme delle sezioni AT su qualunque dominio.

### 5.2 Misure
1. **Dalla home**: link «Amministrazione trasparente» presente e funzionante (navigazione, anche verso domini terzi).
2. **Seguendo il link** e dagli **URL diretti** (L.190, PVL): accessibilità con le due origini e i client.
3. **Indicizzabilità** della sezione e delle sottosezioni obbligatorie (robots, meta, header, WAF, JS).
4. **Indicizzazione effettiva** (§5.4).
5. Ricerca interna con CIG campione (indicatore).
Ogni impedimento = **non compliance registrata** con prova; la qualificazione distingue art. 9 (motori) dagli
indicatori (IA, ricerca interna).

### 5.3 Cruscotti e azioni
Come §4.4: per ente, categoria, piattaforma, regione; trend; registro cambiamenti; rendiconti ANAC e RPCT/RT;
PEC per ente (unite a quelle della PVL nello stesso ciclo: **una sola comunicazione per ente**).

### 5.4 Indicizzazione effettiva (comune a 1 e 2)
Verificare che un URL **sia** nell'indice, non solo che sia indicizzabile: interrogazioni puntuali ai motori
che lo consentono nei termini d'uso (API ufficiali dove esistono; Common Crawl index come seconda via; per il
dominio del re-indicizzatore, Search Console/Bing Webmaster). Su campione, con data. Nessuno scraping dei
risultati dei motori contro i loro termini.

## 6. Prodotto 3 – Re-indicizzatore

### 6.1 Perimetro (Fabio, 5/11)
- Re-espone **tutto ciò che 1 e 2 misurano come non accessibile o non indicizzabile**: sezioni AT e atti dei
  link PVL. **Albo pretorio sempre escluso.**
- Per tutte le altre risorse dei siti: **redirect** all'originale (i crawler tornano a scansionare la fonte).
- Configurazione generica per sito (riusabile per il prodotto 4): perimetro, esclusioni, header UA manuale
  solo su prova della matrice UA.

### 6.2 Sito generato
- Per ente: pagina «riaccessibilità» con **tutti i CIG con PVL non accessibile**: CIG, oggetto, data, link
  originale, link re-esposto, stato e prova della misura.
- Indici per sezione AT, per data, per piattaforma; pagine statiche leggere, testo pulito.
- **Orientamento IA**: `llms.txt` del dominio, versioni testuali/Markdown delle pagine indice, dati strutturati
  (schema.org `GovernmentService`/`Dataset` dove pertinente), sitemap per ente e per data, `lastmod` reali.
- **Sollecito continuo**: sitemap dinamiche, IndexNow (Bing, Yandex, Seznam, Naver…), Search Console, ping;
  Wayback (verifica e Save Page Now nei limiti); Common Crawl come indicatore. Gli LLM si raggiungono soprattutto
  tramite gli indici dei motori e i loro crawler: si misurano i passaggi di GPTBot, ClaudeBot, PerplexityBot,
  ecc. sul dominio.

### 6.3 Registro e cruscotto
Ogni richiesta: UA dichiarato, **verifica** (DNS inverso/IP pubblicati per Googlebot, Bingbot, crawler IA),
risorsa, esito (servita, redirect, esclusa). Cruscotto: cosa viene scansionato, quanto, da chi; quanto viene
**rimandato** alle origini; tempo fra pubblicazione nella sitemap e prima scansione; risorse ancora mai viste.

### 6.4 Esercizio
Server dedicato piccolo (non il server condiviso), cache content-addressed dei soli documenti serviti, regole
di rimozione, contatto pubblico, termini del servizio. Pilota su 20-50 enti prima dell'estensione.

## 7. Prodotto 4 – Osservatorio robots/llms.txt PA UE

Il più generale, «vive di vita propria»: universo per paese (registro-pa con adattatori), siti e sottositi
(CT logs, DNS, sitemap, link), robots/llms/meta/header, parser doppio, categorizzazione LLM di ciò che è
escluso, cruscotto per paese/ente/sito/piattaforma, serie longitudinale. Può alimentare il re-indicizzatore
con configurazione esplicita, ma non qualifica violazioni.

## 8. Uno o più repo? Analisi e proposta

| opzione | pro | contro |
|---|---|---|
| **A. Un repo unico, split più tardi** | modifiche trasversali facili mentre i contratti cambiano; un solo CI | rischio di accoppiamento; uno split tardivo costa se i confini non sono rigidi; identità pubblica confusa |
| **B. N repo subito** (nucleo, registro, campagne, cruscotti, pvl, at, reindicizzatore, robots) | identità e rilasci separati da subito | 8 repo con contratti instabili (la beta ha appena cambiato metà del nucleo); versionamento incrociato; molto overhead per una squadra minima |
| **C. Officina unica a pacchetti, dati separati, split a criterio** (proposta) | modifiche trasversali facili **e** confini rigidi (un pacchetto per componente, ognuno con `pyproject`, test, versione; nessun import fuori dai contratti); i **dati** di ogni osservatorio in repo dati propri da subito (pesano: ~150 MB a giro solo per AT) | richiede disciplina sui confini (controllata da un test che vieta gli import incrociati) |

**Proposta: C.**
- Repo codice: `visibilita-pa` diventa l'**officina** con pacchetti `nucleo`, `registro_pa`, `campagne`,
  `cruscotti`, `prodotti/pvl`, `prodotti/at`, `prodotti/robots`, `reindicizzatore`.
- Repo dati, **subito separati**: `osservatorio-pvl-dati`, `osservatorio-at-dati`, poi `robots-pa-dati`
  (GitHub Pages self-hosted per ogni cruscotto).
- **Eccezioni allo «split tardivo»**:
  - il **re-indicizzatore** gira su un server proprio: codice nell'officina, ma **deploy** separato da subito;
  - l'**osservatorio robots UE** si separa per primo (è quello con vita propria e universo diverso) appena il
    `nucleo` arriva alla 1.0.
- **Criterio di split** di un pacchetto in repo proprio: contratti 1.0 congelati (schemi JSON), due rilasci
  consecutivi senza modifiche incrociate, pubblico distinto pronto (nome, sito). Lo split si fa con
  `git filter-repo` mantenendo la storia; il nucleo diventa dipendenza installata per versione.

## 9. Ordine dei lavori proposto

| fase | contenuto | perché in quest'ordine |
|---|---|---|
| 0 | chiudere il pilota della 1.2.0 (finito il 4/11, da esportare e confrontare); ritmo per IP; nodo **residenziale**; repo dati | senza misure affidabili nessun prodotto regge (A1) |
| 1 | **PVL** (prodotto 1): abbiamo già i 2,43 M link, la mappa dei sistemi e la scheda normativa | massimo valore, dati già in casa, base giuridica più forte (del. 263) |
| 2 | **AT** (prodotto 2) sul nucleo 1.2.x, con le correzioni della diagnosi | la beta esiste, va solo rifatta bene |
| 3 | `campagne` + cruscotti per violazione + **primo ciclo di PEC** (decisione di Fabio sui testi) | serve 1 e 2 stabili |
| 4 | **re-indicizzatore** pilota (20-50 enti) | serve sapere cosa è bloccato (1, 2) |
| 5 | **robots UE**: Italia completa, poi paesi pilota | il più grande come universo, nessuna urgenza normativa |

## 10. Decisioni per Fabio
1. Opzione **C** (officina unica a pacchetti + repo dati separati + split a criterio) o B (N repo subito).
2. Nomi pubblici dei quattro prodotti (es. «Osservatorio PVL», «Osservatorio Trasparenza», «Riaccessibile», «Robots PA»).
3. **RUP**: vista pubblica per ufficio, vista per persona solo nelle notifiche all'ente (A4)?
4. **PEC**: una per ente per ciclo, RUP tramite l'ente (A5)?
5. IA come **indicatore** e non come violazione (A3)?
6. Nodo di misura **residenziale** (es. piccolo computer a casa o in sede) come seconda origine (A1).
7. Server e dominio del re-indicizzatore.
8. Ordine dei lavori §9.

---

# Revisione 0.2 (5/11/2026): decisioni di Fabio, riuso del software, origini di misura, proxy

## 11. Decisioni prese il 5/11 (Fabio)
- **Officina unica**, con attenzione a non dividere troppo; si divide quando serve.
- **IA = sistemi di ricerca**: si trattano come i motori. Nota avversariale, a verbale: la tassonomia distingue
  i crawler IA **di ricerca** (OAI-SearchBot, ChatGPT-User, PerplexityBot, Claude-SearchBot…) da quelli **di
  addestramento** (GPTBot, CCBot, Google-Extended, Bytespider…). Si misurano e si qualificano entrambi; il
  distinguo serve a rispondere all'obiezione «l'art. 9 parla di motori di ricerca».
- **RUP**: è un ruolo pubblico (art. 15 c. 3 d.lgs. 36/2023: nominativo nel bando), quindi si tiene, ma solo per i CIG da notificare (PIANO.md §RUP; non è negli open data BDNCP). Nelle pagine pubbliche **nome e
  iniziale del cognome**, come per gli RPCT.
- **Due PEC per ente per ciclo**: una per la PVL (CIG e documenti), una per l'AT (navigabilità e
  indicizzabilità). Un **unico sito** per PVL e AT, con cruscotti specifici e integrati.
- Classificazione LLM del link «generico»: sì.
- **Origini di misura multiple** (VPNGate, Tor): §13.
- **Proxy**: banner senza riscrittura; valutare Tor2web come base (§14).

## 12. Riuso del software (stato dei progetti verificato su GitHub il 5/11/2026)

| livello | bisogno | candidato | uso proposto |
|---|---|---|---|
| **rete, basso livello** | perché non è accessibile: DNS, TCP, TLS, HTTP, interferenza | **OONI probe-cli** (Go, GPL-3.0, attivo, commit del 3/11/2026), test `web_connectivity` con una lista di URL nostra | **non è overkill come diagnostica dei soli casi falliti**. Confronta la nostra misura con quella dei «test helper» OONI e restituisce una classe di blocco standard (`dns`, `tcp_ip`, `http-failure`, `http-diff`). Va lanciato **senza invio pubblico** (`upload_results=false`): l'invio pubblicherebbe i risultati su OONI Explorer, da decidere. Limiti: una sola pagina, niente JS, niente navigazione |
| rete | sonda HTTP massiva, tecnologie, TLS, CDN | **httpx** (ProjectDiscovery, Go, MIT, attivo) | primo passaggio veloce su centinaia di migliaia di host (stato, titolo, tecnologie, CDN, TLS, catena dei redirect); poi le nostre sonde sui casi interessanti |
| rete | WAF | **wafw00f** (BSD, attivo) | **solo** impronta passiva (header, cookie, pagine di sfida). La modalità attiva invia richieste simili ad attacchi: **vietata** |
| piattaforma | CMS e software | **webappanalyzer** (fork aperto di Wappalyzer, GPL-3.0, attivo) | impronte dei software; le regole per le piattaforme PA (Halley, trasparenza-pa.net…) restano in un file nostro |
| **navigazione AT** | seguire link, menu, ricerca interna, JS, code, ripartenza | **Crawlee per Python** (Apify, Apache-2.0, attivo): Playwright integrato, code persistenti, retry, sessioni | motore di navigazione delle sezioni AT e della ricerca interna con CIG campione. Alternativa: Scrapy + scrapy-playwright |
| **prova** | catturare la violazione con valore probatorio | **Browsertrix crawler** (Webrecorder, AGPL-3.0, attivo), produce **WACZ firmati** | cattura WARC/WACZ della pagina che mostra il problema, con firma e marca temporale; si rigioca con ReplayWeb.page. Solo per i **casi notificati** |
| documenti PVL | scaricare atti e allegati | **warcio** + il nostro client | ogni download salvato anche in WARC, oltre all'archivio sha256 |
| **robots** | parsing | **Protego** (Scrapy, BSD) + **google/robotstxt** (C++, Apache-2.0) | doppio parser, le discordanze si pubblicano |
| robots | identità dei crawler IA | **ai.robots.txt** (MIT, ~4.200 stelle, aggiornato il 5/11/2026) | fonte dell'elenco versionato delle identità IA; la categoria ricerca/addestramento è nostra |
| robots, storico | serie longitudinale **senza** scaricare | **Common Crawl**: ogni crawl pubblica i `robots.txt` scaricati (`robotstxt.paths.gz`, verificato) più l'indice `cc-index-table` | **retro-storico** dei robots.txt di tutti gli host PA visti da Common Crawl, anni indietro, senza carico sui siti. Fondamentale per il prodotto 4 |
| robots, metodo | confronto con la ricerca | **Data Provenance Initiative**, «Consent in Crisis» (Apache-2.0, fermo da 3/2025) | metodo e codice di riferimento su robots e termini d'uso verso l'IA |
| **anagrafe estera** | enti e siti fuori Italia | **Wikidata** (P856 sito ufficiale, tipo di ente, paese) + **govdirectory.org** (CC0, basato su Wikidata, attivo) + registri nazionali (es. FR annuaire, ES DIR3, NL organisaties.overheid.nl) + domini governativi per TLD (CT logs, Common Crawl) | §12.1 |
| re-indicizzazione | invio ai motori | **IndexNow**, sitemap standard | nel prodotto 3 |

### 12.1 Anagrafe: Italia ricca, estero povero
- **Italia**: IndicePA (enti, UO, siti), L.190, BDNCP (SA, RUP), PVL. Dettaglio **ente → ufficio → RUP → sito**.
- **Estero**: per ogni paese una fase 0 che misura **che cosa esiste**, in quest'ordine:
  1. registro ufficiale aperto, se c'è;
  2. dataset già costruiti da altri (Wikidata, govdirectory, liste di domini governativi pubblicate da enti o
     ricercatori);
  3. solo per i buchi, scoperta nostra (CT logs, TLD governativi, link).

  Ogni ente estero ha un campo **livello dell'anagrafe** (registro ufficiale / dataset terzo / scoperto) e la
  copertura si pubblica per paese. **Non si costruisce un'anagrafe con lo scraping se qualcuno l'ha già fatta.**
- `registro_pa` ha adattatori per paese con lo stesso contratto (`ente`, `sito`) e campi opzionali diversi.

## 13. Origini di misura multiple (VPNGate, Tor): analisi avversariale

**Cosa cambia.** AGENTS.md §3 oggi vieta di «ruotare IP o proxy per eludere blocchi». Qui lo scopo è diverso:
**caratterizzare** il blocco da più punti di osservazione, come fa OONI, non scavalcarlo per prendere il
contenuto. La regola va riscritta così, con decisione in DECISIONI.md: *più origini sono ammesse per misurare e
diagnosticare; il contenuto ottenuto da un'origine non controllata non è una prova e non si usa per servire o
archiviare documenti.*

| origine | cosa dice | pro | contro |
|---|---|---|---|
| server (datacenter, Scaleway) | come vede il sito un motore di ricerca | controllata, stabile | molti siti bloccano i datacenter |
| **nodo residenziale italiano nostro** (piccolo computer a casa o in sede) | come lo vede un cittadino | controllata, **prova valida** | un solo IP, ritmo basso |
| VPS in Italia di un altro fornitore | blocco del singolo datacenter o di tutti | controllata, costo minimo | resta un datacenter |
| **OONI test helper** | controllo indipendente | riconosciuto, standard | solo pagina singola; invio pubblico da evitare o decidere |
| **Tor** | accessibilità da Tor | gratuito, molti paesi | uscite note e spesso bloccate: indicatore a sé, non misura del cittadino |
| **VPNGate** (Università di Tsukuba, server di volontari) | blocchi geografici, IP residenziali esteri | gratuito, molti paesi | **origine non fidata**: gli operatori sono volontari e, secondo VPNGate stessa [R], si conservano registri delle connessioni; il traffico in chiaro può essere manomesso; disponibilità instabile; usare in modo sistematico le connessioni di privati è discutibile e può violare i termini |

**Proposta.**
1. Le **prove** (ciò che va nelle PEC e nei rendiconti) vengono solo da origini **controllate**: server, nodo
   residenziale nostro, VPS secondario.
2. Tor e VPNGate solo come **diagnostica** della classe del blocco (geografico, reputazione dell'IP,
   datacenter). Vincoli: solo HTTPS con verifica rigorosa del certificato, nessun dato personale, nessun login,
   ritmo basso, origine registrata in ogni misura (IP, ASN, paese).
3. Prima dell'uso su larga scala: leggere e archiviare i termini d'uso di VPNGate e decidere (Fabio).

## 14. Re-indicizzatore: banner senza riscrittura, e Tor2web

### 14.1 Iframe o banner iniettato?
| | iframe con banner sull'indice | banner iniettato in ogni pagina HTML (metodo Tor2web) |
|---|---|---|
| funziona con i siti? | **spesso no**: `X-Frame-Options` e `CSP frame-ancestors` vietano l'incorniciatura | sì |
| i motori indicizzano? | male: il contenuto dell'iframe viene attribuito all'origine | sì |
| riscrittura del contenuto | nessuna | solo un frammento HTML in testa al `<body>` |
| documenti (PDF ecc.) | non toccati | **non toccati**: passano byte per byte, con header `Link: <originale>; rel="canonical"` |

**Proposta:**
- Il banner si inietta **solo nelle pagine HTML**. I documenti restano intatti: lo sha256 coincide con
  l'origine ed è verificabile.
- Nessun'altra riscrittura, **tranne** i link assoluti allo stesso host originale dentro il perimetro. Senza,
  il crawler esce dal proxy e torna sul sito bloccato.
- Con la mappatura per sottodominio (`<host>.<dominio-proxy>`) i link relativi funzionano senza toccarli.
- Fuori perimetro (tutto ciò che non è AT o documento PVL): **redirect all'originale**, come deciso.

### 14.2 Tor2web come base?
Verificato su GitHub (5/11/2026): `tor2web/Tor2web`, AGPL-3.0, 760 stelle, **ultimo commit di codice
1/10/2019** (versione 3.2.0), dipendenze bloccate a Twisted 18.9, pyOpenSSL 19 ed `enum34` (era Python 2).

| | fork di Tor2web | nuovo su base moderna (OpenResty/nginx o Caddy + piccola app Python) |
|---|---|---|
| già fatto | mappatura host → proxy, **iniezione del banner**, **blocklist** (perfetta per esclusioni e rimozioni), gestione degli header, log | `sub_filter` (nginx) o `replace-response` (Caddy) per il banner, `map` per la configurazione per sito, log d'accesso standard |
| da togliere | tutta la parte onion/Tor | — |
| costo | porting a Python 3 e Twisted attuale, togliere Tor, aggiungere perimetro, redirect, verifica dei crawler, sitemap | poco codice nostro: configurazione + app per sitemap, IndexNow, registro e cruscotto |
| rischio | codice fermo da 6 anni, sicurezza delle dipendenze, manutenzione tutta su di noi | componenti mantenuti da altri |

**Proposta:** prendere da Tor2web **il disegno**, che conosci e hai già pensato: mappatura per host, banner,
blocklist, politiche sugli header. Implementarlo su **OpenResty o Caddy**, più una piccola app Python per
sitemap, IndexNow, verifica dei crawler e registro: meno codice nostro e meno manutenzione. Se preferisci la
continuità, un **fork «Tor2web-PA»** portato a Python 3: lo valuterei con una prova di porting di un giorno
prima di decidere.

## 15. Decisioni ancora aperte
1. Riscrittura della regola su IP e proxy (§13) e uso di VPNGate dopo la lettura dei termini.
2. OONI: invio pubblico dei risultati sì o no.
3. Proxy: base moderna (proposta) o fork di Tor2web.
4. Nomi pubblici; server e dominio del re-indicizzatore; nodo residenziale.

---

# Revisione 0.3 (5/11/2026): decisioni, lezione di SenzaFiltri, disegno del proxy

## 16. Decisioni prese il 5/11, secondo giro (Fabio)
1. **Più origini IP: sì**, come fonti di misura (VPNGate, Tor, altre). Restano valide le cautele del §13 su
   HTTPS e certificati. Nota tecnica: con Tor si può scegliere il **paese** di uscita (`ExitNodes {it}`), ma i
   relay di uscita stanno quasi tutti in datacenter e sono elencati pubblicamente. Tor **non** dà IP residenziali
   e fa da origine a sé.
2. **OONI: nessuna pubblicazione** dei risultati (`upload_results=false`, verificato a ogni esecuzione).
3. **Proxy: app ad hoc** (§17), ispirata a SenzaFiltri/rproxy.
4. **Dominio e server dedicato**: da scegliere (Fabio). **Nessun nodo residenziale**. Si può usare il computer
   di Fabio **solo per le sezioni AT**, **solo di notte**, con software dedicato e carico minimo (§18).

## 17. Lezione di SenzaFiltri (2016)
Fonte [R]: articolo di Fabio Natalucci, 2/1/2017, sul talk di Fabio Pietrosanti al 33c3 (Hermes Center).
- Funzionamento:
  - partenza da ~23.000 siti di IndicePA;
  - dai robots.txt si estraevano le righe `Disallow`, con 1.160 percorsi nascosti;
  - un reverse proxy (pacchetto `rproxy` su PyPI) esponeva `http://<sito-originale>.senzafiltri.org/<percorso>`.
- Esito: circa 45.500 risultati su Google con `site:senzafiltri.org`. Il metodo funziona.
- **Lato negativo, dichiarato allora:** alcuni documenti esposti **non erano destinati alla pubblicazione**.
  Conferma la scelta attuale: perimetro limitato ad **AT e documenti dei link PVL**, albo escluso, tutto il resto
  in redirect all'originale, regole di esclusione e rimozione su richiesta.
- Differenze rispetto ad allora:
  - si parte da **ciò che è obbligatorio pubblicare e risulta bloccato** (misurato dai prodotti 1 e 2), non da
    tutti i `Disallow`;
  - HTTPS ovunque;
  - registro completo e cruscotto pubblico.

## 18. Il computer di Fabio come origine residenziale (solo AT, notturna)
- Esecutore dedicato e leggero, con attività pianificata di Windows. Attivo solo fra le 01:00 e le 06:00, se
  il computer è acceso e collegato alla corrente.
- Parametri:
  - **un solo host alla volta**, ≥ 5 s fra richieste, un solo browser;
  - priorità bassa del processo, tetto di CPU e memoria;
  - si sospende se l'utente usa il computer.
- Lavoro: solo URL di sezioni AT forniti dal server, come lista firmata. Risultati inviati al server con
  sha256. Nessun documento PVL, nessun'altra misura.
- Ripartibile: stato su file, coda locale, ripresa la notte successiva.
- Problema noto: l'antivirus (Bitdefender) intercetta HTTPS. Le misure TLS dal portatile vanno **escluse**
  o fatte con l'eccezione per il processo; l'esito HTTP resta valido.

## 19. Il proxy (app ad hoc): disegno

### 19.1 Nomi e certificati: il punto critico
- La forma di SenzaFiltri (`www.comune.x.it.<dominio>`) ha **più etichette**. Un certificato wildcard
  `*.<dominio>` ne copre **una sola**, quindi non funziona.
- Le alternative:
  - **un certificato per host** con Let's Encrypt: impossibile con decine di migliaia di host (limite di 50
    certificati a settimana per dominio registrato);
  - wildcard **multilivello**: non esiste.
- **Proposta:** codificare l'host originale in **una sola etichetta**, come le cache AMP di Google:
  `www--comune--x--it.<dominio>`, con `-` → `--`, `.` → `-` e Punycode per gli IDN, più una tabella di
  corrispondenza per i nomi > 63 caratteri. Così bastano **un solo certificato wildcard** Let's Encrypt
  (`*.<dominio>` + `<dominio>`) via **DNS-01** e un record DNS wildcard.
- Il fornitore DNS deve avere un'API per DNS-01. In alternativa si delega solo `_acme-challenge` a un DNS che
  la offre (acme-dns). Da verificare col dominio scelto.

### 19.2 Componenti
| componente | scelta proposta | perché |
|---|---|---|
| proxy | **app in Go** (`net/http` + `httputil.ReverseProxy`), un solo binario | alte prestazioni con poca memoria; streaming dei documenti senza caricarli; TLS nativo; manutenzione semplice |
| TLS | certificato wildcard rinnovato da `lego` o `certmagic` (DNS-01) | automatico, uno solo |
| configurazione | file YAML versionato (perimetro per sito, esclusioni, header UA manuale, redirect), ricaricato senza riavvio | §7.4 della specifica |
| perimetro | elenco dei prefissi ammessi per host, dal catalogo dei prodotti 1-2 (AT, documenti PVL); **albo sempre escluso**; tutto il resto in 302 all'originale | lezione SenzaFiltri |
| HTML | banner iniettato dopo `<body>`; riscritti solo i link assoluti allo stesso host dentro il perimetro | nessuna riscrittura del contenuto |
| documenti | passano intatti (streaming), header `Link: <originale>; rel="canonical"`, sha256 calcolato al volo e registrato | integrità verificabile |
| robots del proxy | `robots.txt` senza `Disallow` per il perimetro, con le sitemap | — |
| cache | facoltativa, content-addressed, solo documenti serviti ai crawler, con limiti | §7.3 opzione B |
| verso le origini | ritmo per IP di origine, cache breve, UA dichiarato (sostituibile per sito solo su prova) | non amplificare il carico |
| **registro** | **ogni richiesta** in JSONL: ora, host e path, UA, IP client, **crawler verificato** (DNS inverso + diretto per Googlebot, Bingbot, Applebot; elenchi IP pubblicati per i crawler IA che li forniscono), esito (servito / redirect / escluso / errore origine), byte, sha256, latenza | base di tutte le statistiche |
| analisi | caricamento orario del registro in **DuckDB/Parquet** (o ClickHouse oltre i 100 M righe) | interrogazioni dei cruscotti |

### 19.3 Il sito «ciò che era sottratto ai motori»
Sito statico generato ogni giorno dal catalogo e dal registro, pensato per i terzi:
- **per ente**: documenti e pagine re-esposti; per ciascuno link originale, link re-esposto, data della prima
  scansione e da quale motore o IA, stato di indicizzazione (verifica a campione, §5.4);
- **per piattaforma** e **per categoria di ente**; ricerca per CIG, ente, testo del titolo;
- **«Chiedi a un'IA»**: per ogni documento, link a ChatGPT, Perplexity e Claude con la domanda già scritta,
  per esempio «Riassumi il documento a questo indirizzo: <URL re-esposto>; indica ente, oggetto, importi,
  date». Da precisare (Fabio): quali servizi, il testo della domanda, e che l'URL sia raggiungibile dal crawler
  dell'IA (lo verifica il registro);
- **cruscotto dei passaggi**: crawler per giorno, per motore o IA, verificati e no; documenti visti e mai
  visti; quota rimandata alle origini; tempo fra sitemap e prima scansione;
- sitemap per ente e per data, `llms.txt` del dominio, IndexNow a ogni aggiornamento.

### 19.4 Prestazioni e dimensioni (prime stime, da misurare nel pilota)
- Traffico atteso dominato dai crawler: decine o centinaia di migliaia di richieste al giorno a regime.
- Go su un piccolo VPS (2-4 vCPU, 4-8 GB) regge migliaia di richieste al secondo. Il collo di bottiglia saranno
  le **origini PA**, protette dal ritmo per IP.
- Registro: ~300-500 byte per richiesta, quindi ~150 MB al giorno a 500k richieste, compressi ~20 MB. Parquet
  giornaliero, con conservazione da decidere (le prove si tengono).

## 20. Decisioni ancora aperte
1. Dominio (con un fornitore DNS che abbia API per DNS-01) e server dedicato.
2. «Chiedi a un'IA»: servizi e testo della domanda.
3. Conservazione del registro grezzo (proposta: 12 mesi grezzo, aggregati per sempre).
4. Riscrittura della regola su IP e proxy in AGENTS.md di analisi-spesa-ict, con il testo del §13 aggiornato
   dal §16.1.
