# Analisi di architettura: quattro osservatori, un'officina comune (bozza 0.1, 5/11/2026)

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
| A4 | **Dashboard «per RUP»** | il RUP è una persona: nome e cognome + «violazione» in pagina pubblica = dato personale, rischio diffamazione, contestazioni | pubblico: aggregati per ente e per **ufficio**; vista per RUP **non pubblica** (solo nella notifica all'ente); verificare se la BDNCP espone il RUP e con quale licenza (§6.2) |
| A5 | **PEC massive** | decine di migliaia di PEC per CIG o per RUP = rumore, rischio blocco del mittente, nessuna efficacia | **una PEC per ente per ciclo** (mensile/trimestrale) con allegato l'elenco dei CIG; per i RUP la notifica passa **tramite l'ente** (RPCT); per le piattaforme una per gestore; per ANAC un rendiconto per ciclo |
| A6 | **Link «generico»** (home AT, elenco) | per la del. 529/2025 [R] rende la pubblicità «solo apparente»: è la violazione più diffusa e la più difficile da misurare in automatico | classificatore «il link porta all'atto?»: regole (pagina con CIG o oggetto, PDF) + LLM sul residuo + revisione a campione |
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
  date, **RUP se esposto**), CIG senza avviso (P18). Aggiornamento giornaliero incrementale (cron già da fare).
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
