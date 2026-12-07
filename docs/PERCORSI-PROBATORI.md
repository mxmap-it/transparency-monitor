# Percorsi probatori: AT e PVL, stati, tentativi e valore peritale (analisi del 3/12/2026)

- **Richiesta di Fabio (3/12).** Un passaggio JavaScript e un passaggio con un modello linguistico per il PVL, limitato
  allo stretto necessario; per i negativi AT, all'ultimo stadio, un modello linguistico che navighi per trovare la
  sezione partendo da IndicePA, da una pagina trovata online, dall'URL dichiarato dall'ente e dall'URL trovato da noi.
  Le non conformità devono essere solidissime («non possiamo sbagliare»), ogni esito deve avere uno stato preciso che
  dica quale percorso ha deciso che cosa e quanti tentativi sono stati fatti, e deve esserci sempre una prova con
  valore peritale da presentare all'ente o ad ANAC.
- **Requisiti aggiunti lo stesso giorno.** Ciclo continuo (non giri isolati), con notifica delle non conformità
  progettata ma spenta; ogni decisione rigiocabile dalle prove con la versione del metodo; registro di ogni
  validazione umana o del modello; pulizia della pipeline; statistiche longitudinali a ogni livello, per ente, tipo e
  area geografica; lo stesso quadro esteso ad accesso civico e whistleblowing (§9, solo definizioni).
- **Che cosa è questo documento.** Un'analisi e una proposta. **Non cambia nessuna misura né classificazione**: le
  scelte segnate «da decidere» sono di Fabio (AGENTS.md, «Metodo»). Nessun passaggio JavaScript nuovo e nessun modello
  linguistico è implementato con questo documento.
- **Pagina pubblica.** <https://visibilita.51-158-36-151.sslip.io/public/percorsi/>, generata da
  `tools/build_paths_page.py` a ogni rigenerazione dell'hub (ogni ora): imbuti, matrice degli stati, KPI di uscita,
  valore peritale, serie longitudinali disponibili.
- **Numeri.** Letti in sola lettura dai DB dei lavori in corso il 3/12 verso le 08:00Z; la pagina li aggiorna da sé.

**Esiste già qualcosa del genere?** Nel progetto no. La pagina «Metodo» del Monitor (`site-real/metodo.html`) è il
testo di METODO.md, senza grafici dell'imbuto né matrice; «Come verificare» (`verifica.html`) spiega come ricontrollare
una non conformità candidata ma non dice quale percorso l'ha prodotta. Fuori dal progetto, i riferimenti più vicini
sono gli strumenti di cattura con valore probatorio (Browsertrix e i pacchetti WACZ firmati, già citati in
ANALISI-ARCHITETTURA §prova) e le linee guida sulla conservazione delle prove digitali (ISO/IEC 27037), non un
osservatorio della trasparenza con stati tracciati per percorso. La pagina nuova è quindi un'aggiunta, non un doppione.

---

## 1. In breve: i gap rispetto a «non possiamo sbagliare»

1. **I negativi AT dell'imbuto sono una misura sola.** `not_found_from_home` (628 enti al 3/12, su 18.072 esiti del
   run `full-2026-12`) viene da un tentativo per livello, in un giorno, dal solo datacenter. Nessuna regola di conferma
   (60 minuti, 3 giorni, casa) si applica all'imbuto, e dalla 0.2 questi enti **non entrano** nella coda L5. Il pilota
   dà precisione 3/7 certi su questa classe. Oggi giustamente non è una violazione (D7 aperta), ma non può diventarlo
   senza un percorso di conferma.
2. **Due ingressi che l'imbuto non usa.** Per 10.170 dei 23.813 enti conosciamo già un URL della sezione AT (link PVL,
   ANAC), ma `known_at` non è passato al riconoscimento dei link (l'imbuto riconosce solo gli URL trovati da L1);
   `l190_url` è vuoto per tutti gli enti del run. Dei 628 «non trovati dalla home», **204 hanno una sezione nota**: per
   loro la domanda corretta è «la home la collega?», non «esiste?». Non c'è nessun ingresso «trovato online».
3. **PVL livello 2 legge le pagine solo con curl.** Nel campione di 3.000 URL, C5 resta `not_decidable` per 989 (33%):
   136 pagine costruite da JavaScript, 108 con login, 25 sfide anti-bot, 153 home che citano la procedura, 103 senza
   corrispondenza, 198 procedure «non disponibili», 169 pagine non lette. Il modello linguistico approvato con D5(b)
   non c'è; la precisione di C5/C6 è misurata da agenti, non da persone, e nessun C5/C6 è pubblicabile (soglia 95% su
   ≥ 200 casi umani).
4. **Percorso e tentativi sono registrati bene in alcuni DB, male in altri.** L'imbuto (`attempts`) e il ricontrollo
   (`rechecks`, `ladder`) tengono ogni tentativo; la controprova tiene **una riga per URL** (`PRIMARY KEY(source,
   item_id)`: l'ultimo verdetto vince, i precedenti stanno in `results_requeued` solo se rimessi in coda);
   `entity_status` tiene solo l'esito corrente. Non esiste un identificativo comune di «rilievo» fra i DB, quindi il
   Monitor non può dire per un ente «3 percorsi, 9 tentativi, 2 origini».
5. **Le prove sono integre ma non hanno ancora valore peritale.** Lo sha256 di corpi e tracce è verificabile
   (archivio a indirizzo di contenuto, 94.607 blob, 0 errori d'integrità), ma: l'ora viene solo dall'orologio del
   server (NTP, nessuna marca temporale di terzi); l'ora di una traccia nell'archivio è la mtime del file, che si può
   cambiare; WARC solo per il campione PVL L2; DOM e screenshot dell'imbuto fuori dall'archivio e fuori dall'indice
   delle prove; 0 screenshot nella controprova (sospesi durante il giro); nessun manifesto firmato, nessun registro di
   custodia, nessun pacchetto per rilievo.
6. **Riproducibilità a metà.** Ogni esito porta la versione del metodo; la riclassificazione senza rete esiste per
   pezzi (`discovery recompute`, `level2 revisit`, `level1_review reclass`), ma il commit del codice si registra solo
   per il PVL L1 (`RUN.code.log`) e non c'è un comando unico «rigioca questa decisione».
7. **La pipeline non è fatta per un ciclo continuo.** Nomi di run fissati a mano, lavori concatenati con file
   `WAIT_FOR` e marcatori `.finished`, il watchdog di cron che fa da orchestratore, stato duplicato in otto DB SQLite e
   copie `pre-requeue`. Vedi §7.
8. **Nessuna serie storica.** `run.json` ha un solo mese (`months: ["2026-11"]`, `trend` di un punto); le uniche
   misure ripetute nel tempo sono il ricontrollo AT (3 giorni) e le notti della controprova.

---

## 2. Macchina a stati AT oggi

### 2.1 Percorsi che producono una sezione

| percorso | codice | da dove parte | che cosa decide |
|---|---|---|---|
| mappa cross-pvl (novembre) | `map.py build`, at-map-0.2 | URL delle sezioni dai link PVL, ANAC L.190, home | sezione viva e indicizzabile (art. 9) |
| imbuto di scoperta | `discovery.py`, at-discovery-0.2 | home IndicePA | sezione raggiungibile dalla home, a quale livello |
| ricontrollo confermabile | `recheck.py`, at-map-0.4 | le 13.407 sezioni di run.json del 1/12 | conferma 60 minuti / 3 giorni, catena robots con l'host istituzionale |
| scala di client | `clients.py` (`LADDER`) | sezione respinta al bot | chi passa dice che cosa blocca (UA, motore, IP) |
| controprova residenziale | `countercheck.py`, residential-countercheck-0.3 | KO dal server | blocco ai soli datacenter o KO per tutti |

### 2.2 Stati dell'imbuto (per ente, `entity_status`)

| stato | livello | client | uscita | prove | confermato? |
|---|---|---|---|---|---|
| `found_from_home` | primo livello che trova (L0-L5) | curl (L0-L1), Chromium headless (L2-L3), Chrome stealth (L4-L5) | datacenter (L0-L4), casa (L5) | URL finale, percorso dei clic, sha256 del DOM, DOM gzip, screenshot dai browser; ricetta | è un **dato positivo**; la sezione entra nella mappa (`additions`) e lì si misura l'art. 9 |
| `found_not_linked` | L1 (sitemap, percorsi noti) | curl | datacenter | come sopra | dato: sezione esistente, collegamento dalla home non trovato |
| `not_found_from_home` | tutti i livelli provati | tutti | solo datacenter | candidati scartati nel `detail` di ogni tentativo | **mai**: una misura, un giorno, una origine |
| `home_unreachable` | — | tutti | datacenter; casa se in coda L5 | `home_access` (DNS, timeout, WAF, segnaposto…) | no; per la soglia vedi D7(b) |
| `captcha_challenge` | L2-L4 | browser | datacenter | screenshot del muro | no; nessun CAPTCHA risolto |
| `no_home_url` | — | — | — | — | non misurabile |

Regole (METODO at-discovery-0.2): vale l'ultimo tentativo di ogni livello; «non raggiungibile dalla home» solo se la
home si è aperta a qualche livello diverso da L1 e tutti i livelli sono stati provati; la coda L5 contiene solo
`home_unreachable` (non segnaposto né login), `captcha_challenge` e `candidate_blocked` (link AT forte respinto).

**Numeri del run `full-2026-12` (3/12 ~08:00Z, 18.072 enti su 23.813, solo L0-L4).** Trovati dalla home 15.168
(L0 13.182, L1 13, L2 844, L3 28, L4 1.101); non collegati 112; non trovati 628; home irraggiungibile 636; CAPTCHA 417;
senza home 1.110. Tentativi 31.502; per ente: 1 tentativo 14.293 enti, 5 tentativi 2.888 (tutto l'imbuto). Coda L5
1.042 enti, nessuno ancora provato.

### 2.3 Stati della sezione (mappa e ricontrollo)

| stato | percorso | conferma oggi | «confermato» quando |
|---|---|---|---|
| `at_compliant` | mappa, ricontrollo | `measured` → `confirmed` | due misure concordi a ≥ 60 min |
| `at_not_indexable` (robots, noindex, catena) | mappa, ricontrollo | idem | due misure concordi a ≥ 60 min (confidence-0.2, D1) |
| `at_browser_only` | scala di client | idem | idem |
| `at_datacenter_blocked` | scala + controprova | `ko_provisional` → `server_confirmed` → `confirmed` | 3 giorni UTC (≥ 36 h) dal server **e** passa da casa (`datacenter_blocked`) |
| `at_not_live` (rete, 5xx, TLS) | ricontrollo | `ko_provisional` → `server_confirmed` | 3 giorni UTC **e** KO anche da casa |

Ricontrollo `recheck-2026-12` al 3/12: 5.931 misure in 3 giorni UTC, 4.927 coppie ente-URL con conferma: `confirmed`
873, `measured` 3.545, `ko_provisional` 509. **265 sezioni hanno oggi uno stato diverso da quello di novembre**
(`changed_from_first`): è il primo dato longitudinale vero (§8).

**Doppia statistica (confidence-0.2).** Nel Monitor: AT 733 enti confermati (blocco ai datacenter visto dalla
controprova) e 1.167 non conformità candidate (un passaggio dal server).

---

## 3. Macchina a stati PVL oggi

| livello | codice | unità | stati | prove | «confermato» quando |
|---|---|---|---|---|---|
| L0, avviso e link | pvl-0.1.2 + exemptions-0.2.1 | CIG | `candidate_non_compliance` (C1-bis, C1), esente, non decidibile, difetto di sistema | parquet con sha256 del mirror ANAC | mai: è una lettura del mirror (`measured`), entra solo come candidata |
| L1, raggiungibilità | pvl-L1-0.4 | URL × origine × tentativo | `ok_reachable`; C2 (`invalid_url`, `login_required`, `captcha`); C3 (rete, TLS, 5xx, 4xx, soft-404, pagina vuota, redirect) | traccia curl nell'archivio (sha256), OONI sugli esiti di rete | rete: 3 giorni UTC; TLS: 3 giorni (eccezione scritta) |
| seconda misura | `2026-12-recheck` | URL | come L1 | idem | non conferma un C2/C3 HTTP (D15) |
| controprova da casa | residential-countercheck-0.3 | URL (campione 2 per host) | `blocked_everywhere`, `datacenter_blocked`, `recovered`, `invalid_url`, rinviato | sha256 del corpo e della traccia da casa e dal server, ASN dell'uscita | `ko_confirmed` (pvl-home-check-0.2) se KO anche da casa |
| L2, C5/C6 | pvl-L2-0.3 (solo campione) | URL | C5 `specific`/`generic`/`not_decidable`; C6 `present`/`absent`/`not_decidable` | WARC (pagina e documenti), 794/794 C6 `present` ritrovati | mai pubblicato: serve precisione ≥ 95% su ≥ 200 casi umani |
| L3, C8 | pvl-L3-0.1 (solo campione) | URL | `indexable`, `blocked_robots`, `blocked_robots_generic`, `blocked_noindex`, `robots_unreachable`, `not_decidable` | robots.txt nell'archivio | è un indicatore, mai una violazione |

**Numeri (3/12).**
- L1 `2026-12-pvl`: 527.706 URL misurati dal server su 790.710; `ok_reachable` 441.146; i KO principali sono 404
  (15.658), timeout (14.390), altri 4xx (12.703), TLS (9.493), DNS (7.746), login (6.887), WAF (5.131).
- Controprova `countercheck-2026-11` (22/11 → 3/12): 28.628 verdetti; `datacenter_blocked` 16.250, `recovered` 6.950,
  `blocked_everywhere` 3.574, `invalid_url` 1.854; 34 rinviati.
- L2 campione: C5 `specific` 1.111, `generic` 900, `not_decidable` 989; C6 `present` 794, `absent` 302,
  `not_decidable` 15, non valutato 1.889.
- Precisione (verifica alla cieca di agenti, METODO livello 2): C5 `generic` 0,90, `specific` 0,98; C6 `present` 0,98
  (0.1 e 0.2), C6 `absent` 0,66 (0.1), 0,76 (0.2), 0,94 (0.2 armonizzata, lettura da ratificare).
- Monitor: CIG con violazione PVL 93.758 confermati, 253.636 candidati.

---

## 4. Gap, punto per punto

### 4.1 PVL L2 senza JavaScript
`level2.py` legge pagina e schede con `checks.curl`. Una pagina costruita da JavaScript (Maggioli, Power BI, SPA delle
piattaforme) dà `js_rendered` e resta `not_decidable` per C5 e C6. Nel campione: 136 casi C5 su 3.000 (4,5%), più una
parte dei 103 `no_procedure_match` e dei 21 `object_tokens_only` (pagine con poco testo). Il codice per leggere il DOM
dopo JavaScript esiste già nell'imbuto AT (`discovery.Browser`, livelli L2-L3: contesto pulito, rete quieta 12 s,
shadow DOM, iframe, banner dei cookie).

### 4.2 Il residuo `not_decidable`
È la risposta giusta quando le regole non bastano, ma a scala piena vale circa un terzo degli URL raggiungibili
(sul mese di novembre, 499.038 URL `ok_reachable` → circa 165.000 URL). D5(b) ha approvato un modello linguistico sulle
pagine archiviate; non è scritto. Le parti del residuo **non** sono tutte da modello: `page_*` (pagina non letta),
`login_required` e `bot_challenge` sono esiti di accesso (C2 o percorso di rete), non di contenuto.

### 4.3 Negativi AT senza ultimo passaggio
- Nessuna conferma nel tempo né da casa (§1, punto 1).
- Ingressi mancanti: URL L.190 dichiarato (vuoto), URL AT noto (`known_at` non usato per riconoscere i link), pagina
  trovata online (assente). Oggi l'unico ingresso è la home IndicePA.
- La validazione della pagina d'arrivo è giusta ma rigida (limite noto: sezioni fatte di sole voci di menu).
- Niente ricerca interna (modulo, vietato da METODO: D6 aperta).

### 4.4 Ogni stato registra percorso e tentativi?

| DB | tentativi conservati | percorso | versione | origine | commento |
|---|---|---|---|---|---|
| `at-discovery/discovery.sqlite` | sì, ogni tentativo (`attempts`) | livello, percorso dei clic, tipo di link | sì | `egress` | `entity_status` solo l'ultimo esito |
| `at-map/recheck-2026-12.sqlite` | sì, per giorno (`rechecks`, `ladder`) | client accettato | sì | `origin_id` | storia in `confirmations.history` |
| `residential/countercheck-2026-11.sqlite` | **no**: una riga per (fonte, URL) | fase, scala | sì | `exit_ip` (hash), `snapshot_id` | i verdetti superati restano solo se rimessi in coda |
| `pvl-level1/<run>.sqlite` | sì (`attempt`) | — | nel manifest | `origin` | un DB per run, nomi a mano |
| `pvl-level2/<run>.sqlite` | per URL | strato, motivo | sì | server | solo campione |

Manca un **registro dei rilievi** (un identificativo per ente/CIG/URL e tipo, con tutti i percorsi e tentativi che lo
toccano) e un contatore di tentativi esposto al pubblico.

### 4.5 Le prove hanno valore peritale?
Che cosa serve a una perizia tecnica per l'ente o per ANAC: (1) che cosa è stato chiesto, a chi, quando e da dove;
(2) la risposta integra, così come è arrivata; (3) la prova che non è stata alterata dopo; (4) la prova dell'ora da
una fonte terza; (5) la catena di custodia (chi ha toccato che cosa); (6) un metodo scritto e versionato che un terzo
possa ripetere; (7) una forma leggibile (screenshot, rigioco del WARC).

| requisito | oggi | gap |
|---|---|---|
| richiesta e origine | traccia `curl -v` (URL, redirect, IP del server, UA, status); uscita di casa come ASN e hash dell'IP | il browser (L2-L5) non salva la catena delle richieste (niente HAR) |
| risposta integra | corpo nella traccia, sha256; WARC per il PVL L2 | corpi troncati a 3 MB; record WARC `resource` (corpo decompresso), non `response` grezza; imbuto: DOM serializzato, non le risposte |
| integrità | archivio a indirizzo di contenuto, `evidence-index-0.2` con verifica del nome = sha256 | nessun manifesto per run firmato; lo sha256 prova l'uguaglianza, non l'ora |
| ora | orologio del server (NTP sincronizzato), `WARC-Date`, `ts` nei DB | **nessuna marca temporale RFC 3161**; l'ora della traccia nell'indice è la mtime del file |
| custodia | permessi Linux, git per il codice | nessun registro di custodia; copie `pre-requeue` fatte a mano |
| metodo | METODO.md versionato, versione in ogni esito | commit del codice registrato solo dal runner PVL L1 |
| leggibilità | screenshot dell'imbuto (8.328 tentativi), WARC rigiocabili | controprova senza screenshot (0); nessun pacchetto per rilievo |

---

## 5. Proposta

### 5.1 Modello di stato unico (un rilievo, molti tentativi)

Ogni **tentativo** (`attempt`) e ogni **rilievo** (`finding`) hanno gli stessi campi in ogni prodotto. Sono tabelle di
un registro unico (§7), non colonne nuove nei DB esistenti.

`attempt`:

| campo | esempio | note |
|---|---|---|
| `attempt_id` | `att_01J…` | ULID, ordinabile per tempo |
| `finding_key` | `at:00034670943:home_link` | prodotto, ente o CIG, oggetto |
| `product` | `at` / `pvl` | |
| `subject` | CF dell'ente, CIG, URL | |
| `path` | `home_funnel`, `known_at`, `l190`, `web_search`, `pvl_link`, `recheck`, `countercheck`, `llm_agent`, `llm_judge` | il percorso che ha prodotto il tentativo |
| `level` | `L0`…`L6`, `L1`, `L2`, `L2-JS`, `L2-LLM`, `L3` | |
| `client` | `curl/UA_BOT`, `chromium-headless`, `chrome-stealth`, `model:<id>` | |
| `egress` | `datacenter` / `home` | mai l'IP di casa: ASN e hash |
| `attempt_no` | 1, 2, 3… | numero progressivo per `finding_key` e percorso |
| `started_at`, `ended_at` | UTC | |
| `method_version` | `at-discovery-0.3/L6-agent-0.1` | |
| `code_commit` | `2a34cb2` | git HEAD del processo |
| `outcome` | codice del livello | |
| `evidence` | lista di `{kind, sha256, warc_file, offset, length}` | WARC, traccia, DOM, PNG, HAR, trascrizione del modello |
| `timestamp_token` | id del token RFC 3161 della radice del giorno | §5.5 |

`finding`: `finding_key`, `state` (`measured` → `confirmed` / `candidate` / `not_decidable` / `closed_fixed` /
`closed_wrong`), `rule` (la regola di conferma applicata, es. `recheck-confirm-2`, `pvl-home-check-0.2`), `decided_by`
(gli `attempt_id` che hanno deciso), `attempts_total`, `paths_tried`, `first_seen`, `last_seen`, `confirmed_at`,
`closed_at`, `method_version`. Le transizioni sono righe di `finding_events` (mai aggiornamenti in place).

Regola generale, uguale per AT e PVL: **un rilievo diventa «confermato» solo se il percorso che lo afferma è stato
ripetuto secondo la regola del suo tipo e nessun percorso più forte lo smentisce**. Un percorso più forte è uno che
vede ciò che vede il cittadino (browser vero, linea di casa) o che parte da un ingresso in più (URL noto, URL
dichiarato).

### 5.2 PVL L2-JS

- **Su che cosa.** Solo gli URL che curl non decide **per ragioni di forma della pagina**: `js_rendered` (C5 e C6),
  `no_procedure_match` e `object_tokens_only` con meno di N caratteri di testo, `subpage_js_rendered`. Mai i
  `page_*`, `login_required`, `bot_challenge` (vanno al percorso di accesso: scala di client e controprova).
- **Come.** `discovery.Browser` livello L2 (Chromium headless, contesto pulito, `it-IT`, rete quieta 12 s, shadow DOM,
  iframe della stessa origine). Banner dei cookie solo con il consenso, come in L3. Si riusa il codice, non lo si
  copia: si estrae `Browser` in `core/browser.py`.
- **Prove.** HAR della pagina, DOM finale e screenshot nel WARC (record `response` per le risposte di rete,
  `resource` per DOM e PNG), sha256 in `evidence`.
- **Regole.** Le stesse regole C5/C6 deterministiche, sul DOM renderizzato. Versione `pvl-L2-0.4` con `L2-JS-0.1`.
- **Ritmo.** Pacer condiviso, ≥ 5 s per IP, IP del run AT esclusi.
- **Stima.** Sul campione 136 + circa 60 casi; a scala piena circa 30.000 URL, 16 s di mediana per pagina (L2 dell'imbuto),
  8 browser in parallelo: circa 17 ore, nel ritmo per host.

### 5.3 Passaggio con modello linguistico, minimo

- **Dove.** Solo il residuo dopo regole e L2-JS, solo su pagine già archiviate (WARC), **mai in rete**.
- **Compito.** Decisione, non riassunto. Ingresso: CIG, oggetto della procedura, stazione appaltante, testo della pagina
  (DOM renderizzato ripulito, troncato con dichiarazione) ed elenco dei link a documenti. Uscita strutturata (schema
  JSON con `output_config.format`): `c5` ∈ {`specific`, `generic`, `not_decidable`}, `c6` ∈ {`present`, `absent`,
  `not_decidable`}, `evidence_spans` (citazioni letterali con offset nel testo archiviato), `reason_code`.
  Un'uscita senza citazioni che si ritrovano nel testo archiviato vale `not_decidable` (controllo deterministico).
- **Cascata.**
  1. Modello economico (proposta: Claude Haiku 5.5, `claude-haiku-5-5`, sforzo basso), una chiamata per URL, API
     Batch.
  2. Modello più forte (proposta: Claude Sonnet 5.5, `claude-sonnet-5-5`) solo se il primo dice `not_decidable`, se
     le citazioni non si ritrovano o se l'esito contraddice un segnale deterministico (es. `redirect_to_home`).
  3. Disaccordo fra i due → `not_decidable`, mai un voto. Un terzo modello (Claude Opus 5.5) solo sul campione di
     taratura.
- **Registro.** Id del modello, versione del prompt (sha256 del testo), schema, parametri, data: in METODO con la
  versione `pvl-L2-LLM-0.1`; ogni chiamata è un `attempt` con `client=model:<id>` e la trascrizione (richiesta e
  risposta) archiviata con sha256.
- **Taratura e soglia.** Campione umano stratificato per classe e per motivo del residuo, ≥ 200 casi per classe
  pubblicata, precisione ≥ 95% (soglia di D5(c), `PUBLISH_MIN_PRECISION`). Gli esiti del modello sono `candidate` fino
  alla soglia; una classe sotto soglia resta fuori dal Monitor.
- **Volume e costo stimati** (da validare con `count_tokens` sul campione; prezzi di listino al 3/12, API diretta).
  - Residuo da modello: circa il 15% degli URL raggiungibili (motivi di contenuto del campione: 467 su 3.000), cioè
    circa 70.000-80.000 URL al mese su 500.000.
  - Per URL circa 5.000 token d'ingresso (prompt fisso in cache) e 200 d'uscita.
  - Haiku 5.5 ($0,10 / $0,50 per milione): circa 40 $ al mese, circa 20 $ con l'API Batch (−50%).
  - Sonnet 5.5 sul 20% che sale ($2 / $10 per milione): circa 170 $, circa 85 $ in batch.
  - Totale atteso: **100-300 $ per ciclo mensile**, a cui si aggiunge il lavoro umano del campione.
  - Il primo giro ripete il campione `2026-12-sample` (989 casi): meno di 5 $.
- **Prerequisiti.** Il pacchetto `anthropic` non è installato nel `.venv`; la chiave esiste nell'ambiente di mxmap.it.
  Nessuna chiamata fatta per questa analisi.

### 5.4 Agente di ultima istanza per i negativi AT (L6)

- **Su chi.** Solo gli enti che dopo L0-L5 restano `not_found_from_home` o `found_not_linked`, più gli
  `home_unreachable` con un URL noto o dichiarato. Oggi circa 740-1.000 enti (628 + 112, più una parte dei 636).
- **Ingressi, in quest'ordine, ognuno un percorso distinto:**
  1. home IndicePA (`home_funnel`);
  2. URL L.190 dichiarato ad ANAC (`l190`), da riempire nel file degli enti;
  3. URL AT già noto (`known_at`: link PVL, ANAC, mappe precedenti);
  4. pagina trovata online (`web_search`): una ricerca «amministrazione trasparente» + nome + comune, solo risultati
     sul dominio dell'ente o su piattaforme AT note. **Da decidere** (Fabio): quale motore e se è ammesso.
- **Che cosa fa.** Un modello guida un browser (Chrome L4 o, di notte, L5) con azioni chiuse: `open(url)`,
  `click(element_id)`, `scroll`, `back`, `read_iframe`, `accept_cookies`, `stop(found|not_found, evidence)`. Vede il
  testo e l'albero di accessibilità della pagina, non risolve CAPTCHA, non compila moduli (salvo il consenso ai
  cookie), non fa login, ≥ 5 s per host con il Pacer condiviso, mai il Chrome della porta 9223.
- **Budget.** Al più 15 passi per ingresso e 40 per ente; ogni passo registra URL, azione, motivo dichiarato dal
  modello, sha256 del DOM e screenshot.
- **Che cosa può cambiare.** Solo «non trovata» → «trovata». La pagina trovata passa la **stessa validazione
  deterministica** dell'imbuto (titolo, sotto-sezioni, titolare); il modello non decide che una pagina è la sezione.
  Il percorso dei clic diventa una ricetta rigiocabile senza modello.
- **Che cosa non può fare.** Un «non trovata» dopo l'agente resta `candidate`. Diventa `confirmed` solo con la regola
  di conferma (proposta per D7: 3 prove negative in ≥ 7 giorni, due origini, una in orario d'ufficio, tutti gli
  ingressi). Se un ingresso trova la sezione ma la home non la collega: `section_not_linked_from_home`, non «AT
  assente».
- **Costo stimato.** Circa 150.000 token d'ingresso e 5.000 d'uscita per ente (15 passi con storia). Sonnet 5.5:
  circa 0,35 $ per ente, quindi 250-650 $ per giro sui 740-1.800 enti; due giri in giorni diversi per la conferma.
  Con Opus 5.5 circa il doppio.

### 5.5 Pacchetto «perizia» per rilievo

Per ogni rilievo `confirmed` (e, su richiesta, per un candidato) un archivio scaricabile
`perizia-<finding_key>-<data>.zip`:

| file | contenuto |
|---|---|
| `README.it.md` | che cosa si contesta, norma, regola di conferma, come ripetere la verifica a mano (dal testo di `verifica.html`) |
| `finding.json` | il rilievo, gli eventi di stato, tutti i tentativi (percorso, livello, client, origine, ora, versione, commit) |
| `evidence/*.warc.gz` | i record WARC citati (richiesta, risposta, DOM, screenshot, HAR, trascrizione del modello) |
| `evidence/*.png` | screenshot di ogni tentativo che ha deciso |
| `SHA256SUMS` | impronte di ogni file |
| `merkle-proof.json` | il percorso dal rilievo alla radice di Merkle del giorno |
| `timestamp.tsr` | il token RFC 3161 della radice del giorno, con la catena della TSA |
| `method.md` | l'estratto di METODO alla versione registrata, con il commit |

- **Marca temporale.** Una sola richiesta al giorno: si firma la radice di Merkle di tutti i blob e tentativi del
  giorno, non ogni rilievo. Costo trascurabile, prova d'esistenza per ogni elemento. **Da decidere:** il fornitore. Una
  TSA qualificata eIDAS (presunzione legale dell'ora, art. 41 reg. UE 910/2014; fornitori italiani a pagamento,
  pochi centesimi a marca) oppure una TSA gratuita non qualificata più OpenTimestamps come seconda ancora.
- **Custodia.** Registro append-only (`custody_log`): chi (processo o persona), che cosa (blob, manifesto), quando,
  perché (misura, requeue, copia, cancellazione negata). Le copie dei DB fatte dai comandi di requeue entrano nel
  registro con il loro sha256.
- **Rigioco.** `tools/evidence/replay.py <finding_key>`: rilegge i blob citati, riapplica la funzione di
  classificazione della versione registrata (dal commit), e confronta l'esito. Il pacchetto dice il comando.
- **Pubblicazione.** I pacchetti sono dati di fonte pubblica (pagine di enti pubblici) ma contengono anche tracce con
  l'IP del server; l'IP di casa non c'è mai (solo ASN). Pubblicare i pacchetti è una decisione di Fabio.

---

### 5.6 Stadio attivo finale: la richiesta di accesso civico (ultima fase, non implementata)

Tutti i livelli sopra sono **misura passiva**: leggono ciò che l'ente pubblica, senza chiedergli nulla. Il confine
è netto: dopo l'agente L6 e la conferma, per i soli rilievi `confirmed` di un obbligo di pubblicazione, l'ultimo
stadio è **attivo**: una richiesta di accesso civico semplice (art. 5 c.1 d.lgs. 33/2013) che chiede all'ente il
documento mancante. La risposta classifica il rilievo (nostro falso negativo, correzione dell'ente, silenzio). È
l'ultima fase della ROADMAP (R12), dopo la misura passiva di AT, PVL, accesso civico e whistleblowing; analisi
completa nell'Appendice.

## 6. Ciclo continuo e notifiche (progettate, spente)

### 6.1 Calendario delle rimisure
Una coda unica di **rimisure dovute** (`due_checks`), calcolata dagli stati, al posto dei giri mensili:

| stato del rilievo | prossima rimisura | perché |
|---|---|---|
| nuovo esito avverso, esito con pagina (robots, noindex, WAF) | dopo 60 min, poi il giorno dopo | conferma confidence-0.2 |
| nuovo esito di rete o d'origine | una al giorno per 3 giorni UTC (≥ 36 h), poi controprova di notte | 1.3.0, `recheck-confirm-2`, D15 |
| negativo AT (non trovata) | L5 di notte, L6 agente, nuova prova a ≥ 7 giorni | proposta D7 |
| `confirmed` | ogni 7 giorni | persistenza e chiusura |
| in regola | ogni 30 giorni (a strati, priorità per chi è cambiato di recente) | deriva |
| `not_decidable` | al cambio di versione del metodo, non prima | niente richieste inutili |

Il ritmo resta quello di oggi: Pacer per IP fra processi, slot del tunnel, finestra notturna, tetto per notte.

### 6.2 Transizioni
`measured` → (regola soddisfatta) `confirmed` → (rimisura negativa) `confirmed` (persistenza: `last_seen`) →
(rimisura positiva confermata con la stessa regola) `closed_fixed`. `measured` → (percorso più forte smentisce)
`closed_wrong`, con il percorso che l'ha smentito: è la misura dei nostri errori e va nel KPI di precisione.
Un cambio di versione del metodo non tocca gli stati passati: ricalcola i rilievi aperti con un evento
`reclassified` che porta le due versioni.

### 6.3 Notifiche (spente)
- Un rilievo diventa **notificabile** quando è `confirmed` da almeno 7 giorni, ha il pacchetto perizia completo
  (marca temporale compresa) e la sua classe supera la soglia di precisione.
- La notifica sarebbe una per ente e per ciclo, con i rilievi notificabili, i link ai pacchetti e il modo di
  rispondere. Una chiusura (`closed_fixed`) dopo una notifica genera la nota «risolto».
- **Oggi nessuna comunicazione** (decisione di Fabio, memoria «PEC notifications»): il codice prepara le bozze in una
  cartella non pubblicata e non invia nulla; la pagina pubblica mostra solo il conteggio di ciò che sarebbe notificabile.

---

## 7. Che cosa va ripulito per un ciclo continuo

| oggi | problema | proposta |
|---|---|---|
| nomi dei run a mano (`2026-11-review`, `2026-12-recheck`, `countercheck-2026-11` che gira a dicembre, `full-2026-12`) | i nomi dicono una data che non è più vera; ogni lavoro nuovo inventa un nome | run come finestre del ciclo (`cycle-2026-W49`), assegnati dallo scheduler; l'identità vera è il tentativo |
| catene con `WAIT_FOR` e marcatori `.finished`, `.stop`, `.alarm`, `window-extension.json` | dipendenze nascoste nei file, ordine scritto negli script | una coda di lavori con dipendenze dichiarate |
| `jobs_watchdog.sh` come orchestratore (lancia, ferma, rilancia, decide la finestra) | un cron ogni 30 minuti fa lo scheduler; regole speciali per lavoro | il watchdog torna a fare solo il watchdog; lo scheduler è un processo con il suo stato |
| otto DB SQLite con stato sovrapposto (imbuto, mappa, ricontrollo, controprova, L1 per run, L2, L3, pacing) | lo stesso URL ha esiti in più posti; il Monitor li ricuce in `make_real_data` | un registro unico dei tentativi e dei rilievi (§5.1); i DB dei lavori diventano code |
| copie `pre-requeue-*.sqlite`, tabelle `results_requeued`, `results_reclassified` | la storia sta nelle copie | eventi append-only; niente copie a mano |
| `countercheck`: una riga per URL | l'ultimo verdetto vince | ogni verdetto è un tentativo |
| DB del PVL L1 in modalità journal (non WAL), 885 MB | un lettore blocca lo scrittore | WAL o registro unico |
| `clients.classify` congelato «finché la controprova lo usa», `LEGACY_JOBS` | due giudizi (`served-0.1` e il vecchio) vivono insieme | un solo giudizio versionato, ricalcolo dichiarato |
| prove in tre posti (`archivio/blobs`, `lavoro/at-discovery/evidence`, WARC del L2) | l'indice delle prove non vede DOM e screenshot | un solo archivio WARC per giorno con indice CDX e radice di Merkle |
| chiavi ereditate (`traccia_sha256` accanto a `trace_sha256`, `sha256_corpo`) | traduzioni nel codice | normalizzate nel registro, le chiavi pubblicate restano (SPECIFICA §0) |
| script di modifica in `lavoro/d1-edit-*.py` e `lavoro/.scratch-*` | rumore, nessun legame col commit | si cancellano a fine pacchetto, i passi vivono nei commit |
| commit del codice solo nel PVL L1 | una decisione non si rigioca con certezza | `code_commit` in ogni tentativo |

---

## 8. Statistiche longitudinali

### 8.1 Modello dei dati
- **Istantanea per ciclo** (`snapshots`): per ogni rilievo e ogni ciclo una riga con stato, livello di confidenza,
  livello che ha deciso, percorso, numero di tentativi, versione del metodo e versione della classificazione.
  Partizionata per ciclo, in Parquet, pubblicata come i run.
- **Dimensioni**: ente (CF, ufficio, padre), categoria IPA, regione, provincia, comune ISTAT, piattaforma, prodotto,
  classe (C1-bis…C8, art. 9), percorso, livello.
- **Aggregati per ciclo** (`snapshot_stats`): conteggi per dimensione × stato × livello, con la versione del metodo.
- **Cambi di metodo che non fingono tendenze.** Ogni aggregato porta la versione del metodo; quando cambia, il ciclo
  si ricalcola **anche** con la versione nuova sulle prove archiviate del ciclo precedente (ponte), e la serie si
  spezza dove il ponte non è possibile. Il grafico mostra il punto di rottura.
- **Eventi** (`finding_events`): aperture, conferme, chiusure, riclassificazioni, con data. Da qui il tempo di
  correzione e la persistenza, senza dipendere dalle istantanee.

### 8.2 KPI proposti
| KPI | definizione |
|---|---|
| tasso di miglioramento | rilievi `confirmed` al ciclo t-1 e `closed_fixed` al ciclo t, sul totale `confirmed` a t-1 |
| tasso di peggioramento | enti o CIG in regola a t-1 con un rilievo `confirmed` a t |
| tempo di correzione | mediana e 90° percentile fra `confirmed_at` e `closed_at`, con le aperte come censurate (Kaplan-Meier) |
| persistenza | quota dei rilievi confermati ancora aperti dopo 30, 90, 180 giorni |
| ricadute | rilievi chiusi che si riaprono entro 90 giorni |
| errori nostri | `closed_wrong` / tutti i chiusi, per percorso e livello |
| copertura | enti o CIG con uno stato misurato / perimetro |
| tentativi per rilievo | mediana e massimo, per percorso |

Ogni KPI si calcola per ente, categoria, regione e provincia, piattaforma, con la versione del metodo.

### 8.3 Dati che esistono oggi
- **Ciclo 2026-11** (`run.json`): un punto per ente, regione e categoria (doppia statistica).
- **Ricontrollo AT, 1-3/12**: tre giorni sulle stesse sezioni; 265 cambi di stato rispetto a novembre.
- **Controprova, 22/11-3/12**: 6.950 URL `recovered` (KO dal server, poi raggiungibili dal server stesso alla
  controprova: sistemati nel frattempo, o blocco intermittente).
- **Rimisura di trasparenza-pa.net** (`changes-2026-12.jsonl`): robots del gestore cambiato il 29/11.
- **Da oggi** `tools/build_paths_page.py` scrive una riga al giorno di KPI in `lavoro/paths-page/kpi-history.jsonl`:
  è un seme, non il modello dei dati di §8.1.

---

## 9. Altri macro-blocchi: accesso civico e whistleblowing (confronto)

Richiesta di Fabio (3/12): lo stesso quadro (imbuto, stati, tentativi, prove, ciclo, serie) deve coprire anche altre
regole. Oggi si **definiscono**, non si sviluppano: lo sviluppo viene dopo la pulizia del ciclo AT/PVL (F8-F10).
Definizioni del whistleblowing: [`docs/WHISTLEBLOWING-DEFINIZIONI.md`](WHISTLEBLOWING-DEFINIZIONI.md); accesso
civico: `docs/FOIA-PILOT.md`, `normativa/FOIA-ACCESSO-CIVICO.md`, METODO foia-0.2.1 e foia-pipeline-0.3, scheda D12.
Legenda delle norme come in `normativa/`: [V] verificata sulla fonte primaria con copia in `normativa/prove/`,
[I] nostra interpretazione, [R] da verificare.

| | AT | PVL | Accesso civico (FOIA) | Whistleblowing |
|---|---|---|---|---|
| **stato** | in produzione (mappa di novembre, imbuto e ricontrollo in corso) | in produzione per L0-L1 e controprova; L2-L3 su campione | **pilota** (200 enti, foia-0.2.1, pipeline 0.3; nessun numero nel Monitor) | **in progettazione** (definizioni importate dal progetto WB, dormiente dal 16/6) |
| **base normativa** | d.lgs. 33/2013 art. 9 c.1 [V]; artt. 10, 45 | d.lgs. 36/2023 art. 88 c.1 [V] per i bandi; altro [I] (`normativa/PVL.md`) | d.lgs. 33/2013 art. 5 c.3 lett. c [V], artt. 43 e 45 [V]; del. ANAC 1310/2016 all. 1, «Altri contenuti – Accesso civico» [V]; l. 241/1990 art. 2 c.9-bis [V]; registro: LG ANAC 1309/2016 § 9 e circ. 2/2017 [V], soft law; art. 5-bis (limiti) non misurato | d.lgs. 24/2023 (dir. UE 2019/1937) artt. 4-5, in particolare art. 5 c.1 lett. e) [R]; del. ANAC 311/2023 [R]; LG ANAC 1/2025 [R]; piano anticorruzione: d.l. 80/2021 art. 6 (PIAO), l. 190/2012, PNA ANAC [R]; accessibilità web: l. 4/2004, LG AgID [R] |
| **unità** | ente (sezione AT, risorse) | CIG (L0) e URL (L1-L3) | ente (pagina dell'accesso civico, registro) | ente (pagina WB, canale, piattaforma, piano anticorruzione) |
| **ingressi** | home IndicePA; URL noto; URL L.190 (da collegare); ricerca online (da decidere) | link del mirror ANAC | radice della sezione AT viva; «Altri contenuti»; regola di conoscenza della piattaforma (trasparenza-pa.net `node=`) | home; sezione AT «Altri contenuti – Prevenzione della corruzione»; registro WhistleblowingPA (controllo); dataset RPCT ANAC |
| **livelli statici L0-L1** | sì | sì (L0 mirror, L1 curl) | sì (curl, Pacer) | sì (curl; `/api/public` di GlobaLeaks) |
| **JavaScript L2-L3** | sì | da fare (L2-JS) | serve (pagine in JS e iframe: primo errore del pilota) | serve (piattaforme SPA, menu JS) |
| **Chrome stealth L4, casa L5** | sì | controprova da casa | da riusare dall'imbuto | da riusare dall'imbuto |
| **LLM** | agente L6 sui negativi | giudice sul residuo C5/C6 | estrazione dell'ufficio e del potere sostitutivo sul residuo (D12 vi) | rubrica del piano anticorruzione (PNA), canali e accessibilità dichiarati dalla policy; residuo della rubrica v1.3 |
| **agente** | sì (L6) | no | possibile, per la sottosezione non trovata | possibile, per la pagina WB non trovata |
| **non conformità** | sezione non indicizzabile (art. 9); bloccata ai datacenter; «non trovata dalla home» solo dopo D7 | C1-bis, C1, C2/C3, link scritti male; C5/C6 sopra soglia; C8 mai | ufficio e recapiti non pubblicati (`foia_office_missing`) [I]; registro assente o vecchio = raccomandazione, mai violazione | canale interno assente o non utilizzabile; informazioni non pubblicate in sezione dedicata [R]; piano anticorruzione assente o incoerente [R]; profondità in clic e accessibilità web: indicatori finché Fabio non decide |
| **conferma** | 60 min (pagina che risponde); 3 giorni + casa (rete) | 3 giorni + casa; D15 | proposta: due letture concordi a ≥ 7 giorni, sottosezione trovata dalla radice e da «Altri contenuti», campione umano | proposta: due letture concordi a ≥ 7 giorni; canale aperto provato da due origini; rubrica sopra soglia umana |
| **prove** | traccia, sha256, DOM, screenshot | traccia, WARC (L2) | URL, sha256 e data della pagina; moduli scaricati | WARC di pagina WB, pagina del canale, risposta `/api/public`, policy e piano (PDF) |
| **specificità e rischi** | WAF, sezioni in iframe o in tedesco, pagine segnaposto | volumi grandi, WAF del datacenter, residuo C5 | piattaforme con `node=`, PEC del piè di pagina, pagine condivise fra enti, nomi di persona (D12 ii) | mai inviare una segnalazione né creare un account; dati sensibili (canale di denuncia); piattaforme condivise (whistleblowing.it): il rilievo riguarda l'ente, non il fornitore; RPCT con nome di persona |
| **volumi** | 23.813 enti nell'imbuto | 790.710 URL, 756.168 CIG letti | 10.352 enti con AT viva, circa 7 ore di giro | circa 23.000 enti; 7.550 nel registro WhistleblowingPA |
| **cadenza nel ciclo** | rimisure per stato (§6.1) | idem | mensile; tempestiva dopo un cambio della sezione AT | mensile; piano anticorruzione annuale (scadenza del PIAO) |
| **KPI longitudinali** | miglioramento, tempo di correzione, persistenza | idem, per CIG e piattaforma | enti con ufficio pubblicato; registro aggiornato a 6 mesi | canale attivo, cambi di software, piano pubblicato per anno, profondità in clic |

Note sul whistleblowing (requisiti di Fabio del 3/12, dettaglio in WHISTLEBLOWING-DEFINIZIONI §9-10):
1. **Piano anticorruzione pubblicato e coerente**: sezione «Rischi corruttivi e trasparenza» del PIAO, o PTPCT dove
   il PIAO non si applica, con le semplificazioni per gli enti piccoli; coerenza su una rubrica degli elementi del PNA
   valutata dal passaggio LLM con citazioni. Tutte le norme [R].
2. **Censimento del software** (GlobaLeaks con versione da `/api/public`, Legality/WhistleblowingPA,
   WhistleblowerSoftware, segnalazioni.net, ISWEB, Comunica WB, custom).
3. **Canali**: piattaforma, email/PEC, telefono, orale o incontro; canale esterno ANAC mostrato o no.
4. **Accessibilità** nei due significati: d'uso (internet pubblico, nessun login da dipendente, anonimato, SPID/CIE)
   e web (WCAG/AgID). **Fabio deve confermare il perimetro.**

**Integrazione del progetto WB.** Decisa da Fabio il 3/12: un macro-blocco di transparency-monitor che condivide
imbuto, ritmo delle richieste, prove, modello di stato e serie, invece di due sistemi paralleli. Il progetto separato
resta fonte di definizioni (archiviato) e si cancella alla fine. Priorità attuale: chiudere bene AT e PVL.
Che cosa copre già e che cosa manca:

| tema | Whistleblowing Monitor Italia | manca rispetto a questo quadro |
|---|---|---|
| scoperta | strategie concatenate, tentativi per ente (`pa_scan_step`), profondità in clic (756 enti) | livelli L0-L5 tracciati con prove, ricetta rigiocabile, client dichiarato (usava l'impersonazione di Chrome) |
| validazione | rubrica v1.3 a 11 elementi, tarata su 134 etichette di un modello | campione umano e soglia, registro delle validazioni |
| software | 6 rilevatori, versione GlobaLeaks | richiamo misurato (3.454 enti del registro senza software riconosciuto) |
| piano anticorruzione | assente | tutto |
| prove | HTML di debug, PDF senza ora | WARC, sha256, marca temporale, custodia |
| conferma | ritentativi con backoff | regola di conferma per tipo, casa |
| serie | `pa_scan_diff` fra giri | istantanee con versione del metodo |

## 10. Piano per fasi

| fase | contenuto | effort | dipende da |
|---|---|---|---|
| F0 | questo documento e la pagina pubblica `percorsi/` | fatto | — |
| F1 | ingressi mancanti dell'imbuto: `known_at` nel riconoscimento dei link, `l190_url` dal registro L.190; rielaborazione dei 628 negativi | 1-2 giorni | ok di Fabio (cambio at-discovery-0.3) |
| F2 | registro unico dei tentativi e dei rilievi (§5.1), alimentato dai DB attuali in sola lettura; contatore di tentativi e percorsi nella scheda ente | 4-6 giorni | — |
| F3 | prove peritali: WARC per giorno con indice CDX, DOM/PNG dell'imbuto nell'archivio, HAR dal browser, radice di Merkle giornaliera, marca RFC 3161, registro di custodia, comando `replay` | 4-6 giorni | fornitore TSA (Fabio) |
| F4 | PVL L2-JS (`core/browser.py` estratto dall'imbuto) sul campione, poi giro pieno | 3-4 giorni | D8 per il giro pieno |
| F5 | passaggio LLM PVL: schema, prompt, cascata Haiku → Sonnet, citazioni verificate, campione umano di ≥ 200 per classe e interfaccia di etichettatura con registro delle validazioni | 5-7 giorni + lavoro umano | modello e budget (Fabio) |
| F6 | agente L6 per i negativi AT, ingressi 1-3, budget e traccia dei passi; ingresso 4 solo dopo la decisione | 5-8 giorni | D7, ricerca online (Fabio) |
| F7 | pacchetto perizia scaricabile per rilievo | 2-3 giorni | F2, F3 |
| F8 | pulizia per il ciclo continuo (§7): scheduler con coda e dipendenze, nomi di ciclo, eventi append-only, WAL, un solo giudizio dei client | 6-10 giorni, a pezzi | F2 |
| F9 | ciclo continuo: `due_checks`, transizioni, chiusure, notifiche preparate e spente | 4-6 giorni | F2, F8 |
| F10 | modello longitudinale: istantanee per ciclo, aggregati per dimensione, ponte fra versioni, KPI e grafici nella pagina | 4-5 giorni | F2 |
| F11 | accesso civico nel quadro comune: dal pilota foia-0.2.1 a un blocco con stati, tentativi, prove e ciclo; L2-JS per le pagine in JavaScript, regola di conferma, campione umano | 5-8 giorni | F2, F3, F4, D12 |
| F12 | whistleblowing: norme in `normativa/` (fonti primarie archiviate), rubrica `wb-content-0.1`, censimento di software e canali, accessibilità d'uso, piano anticorruzione con passaggio LLM | 10-15 giorni | F2, F3, F5, F11, decisioni sul perimetro |
| F13 | stadio attivo: richiesta di accesso civico come sonda, campagna sulla piattaforma di analisi-spesa-ict (#58), ondate randomizzate con gruppo di controllo; **ultima fase, non implementata** | 4-6 giorni (solo l'innesto) | F9, F11, F12, decisione di Fabio sulla regola «nessuna comunicazione» |

Ordine consigliato: F1 (rende più solidi subito i negativi), F2 e F3 insieme (la base di tutto il resto), poi F4-F5 e
F6 in parallelo, F7, e la pulizia F8 a pezzi lungo la strada, prima di F9-F10. F11 (accesso civico) e F12
(whistleblowing) vengono dopo: si sviluppano sul quadro comune, non accanto. F13, lo stadio attivo, è l'ultima fase:
prima si misura tutto ciò che si può misurare in modo passivo.

---

## 11. Da decidere (Fabio)

1. **Modello e budget del passaggio PVL.** Proposta: Haiku 5.5 → Sonnet 5.5 in batch, tetto 300 $ al mese.
2. **Modello e budget dell'agente AT.** Proposta: Sonnet 5.5, tetto 15 passi per ingresso, 700 $ per giro.
3. **Ricerca online come ingresso.** Se sì, quale motore o servizio, e con quali limiti (solo domini dell'ente o
   piattaforme note).
4. **Fornitore della marca temporale RFC 3161.** Deciso il 7/12: non serve (Fabio). Restano sha256, radice di Merkle e
   manifest.
5. **Pubblicazione dei pacchetti perizia** (contengono tracce con l'IP del server, mai quello di casa).
6. **D7** deciso il 7/12: violazione dopo l'imbuto di conferma sui negativi (menu e link in JavaScript, poi screenshot
   della pagina intera e analisi del testo visibile; ogni sezione trovata così è un bug del software).
7. **Precedenza del ciclo continuo sui giri mensili**: quando passare (F9) e come convivere con la doppia statistica
   del Monitor.
8. **Whistleblowing**: perimetro dell'accessibilità (d'uso, web o entrambe); se la profondità in clic e il piano
   anticorruzione diventano non conformità; pubblicazione dei nomi dei RPCT. Il progetto WB separato entra come
   macro-blocco (decisione di Fabio del 3/12); la sua cancellazione è l'ultimo passo della roadmap, dopo l'import
   delle definizioni (archivio in `lavoro/archive/wbmonitor-2026-12-03/`, WHISTLEBLOWING-DEFINIZIONI §14).
9. **Accesso civico**: le scelte aperte di D12 restano il presupposto di F11.

---

## Appendice — La richiesta di accesso civico come sonda attiva (ultima fase)

Idea di Fabio (3/12), poi inserita dallo stesso Fabio nell'imbuto e nella ROADMAP come **ultimo stadio, «attivo»**:
viene dopo tutta la misura passiva (L0-L5, JavaScript, modello linguistico, agente) e dopo i blocchi passivi di
accesso civico e whistleblowing (ROADMAP R12, SPECIFICA §8). **Non è implementata** e non si invia nulla: dipende
dalla piattaforma di accesso civico massivo di analisi-spesa-ict (#58) e da una decisione di Fabio che sciolga la
regola «nessuna comunicazione».

### A.1 L'idea
In fondo all'imbuto, per un documento o una sezione che dopo tutti i livelli (compreso l'agente) risulta mancante,
invece di una segnalazione di non conformità si invia una **richiesta di accesso civico**. Stimola l'ente senza
accusarlo e funziona come sonda di misura. La risposta dice in quale caso siamo:
- **(a)** il materiale c'era e non l'abbiamo visto (difetto nostro o limite tecnico non noto): è un **nostro falso
  negativo**, torna nell'imbuto come fixture e corregge il metodo;
- **(b)** l'ente pubblica e comunica il link: diventa conforme (rilievo chiuso come `closed_fixed`, con la data);
- **(c)** silenzio o rifiuto: il rilievo resta, con un elemento di prova in più (la richiesta e il suo esito).

### A.2 Lo strumento giuridico
- Per i dati a **pubblicazione obbligatoria** lo strumento è l'**accesso civico semplice**, art. 5 c.1 d.lgs.
  33/2013: «L'obbligo … di pubblicare documenti, informazioni o dati comporta il diritto di chiunque di richiedere i
  medesimi, nei casi in cui sia stata omessa la loro pubblicazione». Non il generalizzato (art. 5 c.2), che riguarda
  dati e documenti ulteriori. [V: testo archiviato nel progetto analisi-spesa-ict,
  `report/metodo/prove-normativa/dlgs33-art5.html`, sha256 `5d3a384f…44a5`; da copiare in `normativa/prove/`.]
- **Termine e risposta**: art. 5 c.6, procedimento concluso con provvedimento espresso e motivato entro 30 giorni; in
  caso di accoglimento per dati a pubblicazione obbligatoria l'amministrazione li pubblica e comunica al richiedente
  «il relativo collegamento ipertestuale» [V, stessa fonte]. Nota: il termine e il link sono al c.6, non al c.1.
- **Destinatario**: per i dati a pubblicazione obbligatoria l'istanza può essere presentata al RPCT (art. 5 c.3
  lett. d) [V, `normativa/FOIA-ACCESSO-CIVICO.md`].
- **Ritardo o mancata risposta**: titolare del potere sostitutivo (art. 2 c.9-bis l. 241/1990) [V, stessa scheda]; la
  del. ANAC 1310/2016 all. 1 lo richiama nella riga «accesso civico semplice» [V]. Riesame al RPCT (art. 5 c.7) e
  segnalazione degli inadempimenti (art. 43 c.5) [V, stessa scheda].
- **Da verificare [R]**: se una richiesta «semplice» inviata da un soggetto che fa monitoraggio sistematico possa
  essere qualificata dall'ente come massiva (la circ. FP 2/2017 § 7 riguarda il generalizzato); identità del
  richiedente e firma (art. 65 CAD, già analizzato nella specifica di analisi-spesa-ict §9).

### A.3 Disegno della misura
- **Chi entra**: solo rilievi `confirmed` dopo tutti i livelli dell'imbuto, la controprova da casa e l'agente L6, con
  il pacchetto «perizia» pronto; mai un candidato, mai un `not_decidable`. Una richiesta per ente e per ciclo, con
  tutte le voci mancanti dell'ente (tetto per richiesta).
- **Stati della sonda** (eventi del rilievo, PERCORSI §5.1): `probe_drafted` → `probe_approved` → `probe_sent` →
  `probe_delivered` → uno fra `reply_already_published` (caso a), `reply_published_now` (caso b), `reply_refused`,
  `reply_partial`, `reply_other_office`, `silence_30d` (caso c) → eventuale `substitute_power_requested`.
- **Effetto sul rilievo**:
  - caso (a): l'URL indicato dall'ente si misura con lo stesso imbuto; se la pagina esisteva prima della nostra
    misura (date, WARC precedenti, archivi pubblici), il rilievo diventa `closed_wrong` e il caso entra nelle fixture
    con il percorso che l'ha mancato; è il dato più prezioso per la precisione;
  - caso (b): rimisura e `closed_fixed` con data di correzione; il tempo di correzione entra nei KPI;
  - caso (c): il rilievo resta `confirmed`; la richiesta e il silenzio diventano prove nel pacchetto.
  - Le risposte (PEC, allegati) sono blob con sha256 nel registro, come ogni altra prova.
- **Gruppo di controllo**: le richieste partono a **ondate randomizzate** (estrazione per sha256 del CF con seme
  dichiarato) stratificate per categoria e regione; gli enti delle ondate successive fanno da controllo per le prime.
  Così l'effetto della richiesta (miglioramento in più rispetto al controllo) si misura nelle serie longitudinali,
  separato dai miglioramenti spontanei e dai cambi di metodo.
- **Volume minimo**: dopo tutti i livelli e l'agente i negativi confermati dovrebbero essere centinaia, non migliaia
  (oggi 628 «non trovate dalla home» prima di L5, L6 e della conferma). Prima ondata proposta: un campione di 100-200
  enti, per stimare la quota di casi (a), cioè il nostro tasso di falsi negativi.

### A.4 Etica e carico
- **Identità del richiedente**: una persona o un ente reale, dichiarato; mai un'identità di comodo.
- **Carico sugli enti piccoli**: una richiesta per ente per ciclo, solo per obblighi di pubblicazione già scaduti,
  tetto di voci; niente richieste per enti con un solo rilievo minore.
- **Niente pesca**: si chiede solo ciò che la legge obbliga a pubblicare e che l'imbuto non ha trovato, con l'elenco
  preciso.
- **Trasparenza della campagna**: pagina pubblica con testo, criteri di selezione, ondate, esiti aggregati e metodo;
  le risposte si pubblicano come prevede la specifica di analisi-spesa-ict (§5.4, esclusi dati personali e documenti
  d'identità).
- **Interpretazione delle risposte**: con il modello linguistico solo sul residuo, e revisione umana al 100% dei casi
  diversi da «pubblicato», come in `interpreta.py`.

### A.5 Come si innesta su ciò che esiste (riuso, non un sistema nuovo)
Il progetto fratello analisi-spesa-ict ha già la piattaforma, in sola bozza e senza invii:
- `report/metodo/accesso-civico-specifica.md` (registro revisioni 0.3 del 9/11, #58): campagna → ondata → richiesta →
  evento → documento → classificazione; macchina a stati con i termini di legge (`stati.py`); modelli di testo;
  richiedente e firma; GDPR; **nulla parte senza approvazione** per ondata;
- `report/metodo/accesso-civico-piattaforma.md` (0.3): elenco unico dei mancanti (28.807 voci, 6.626 enti), stima
  delle ondate, punti normativi verificati in `report/metodo/prove-normativa/`;
- `tools/accesso_civico/interpreta.py` 0.1: regole deterministiche e poi LLM sul resto, citazioni ricontrollate,
  evento proposto e mai applicato; valutazione su 28 risposte sintetiche (`esiti/2026-11-09/accesso-civico/
  interpreta-valutazione-haiku.json`: regole 23/28 corrette, Haiku 5/5 sul residuo, set scritto guardando gli stessi
  casi, stima ottimistica);
- `DECISIONI.md` del 9/11: invio via PEC istituzionale dell'ente al protocollo/URP, indirizzato all'ufficio preposto
  (per la sonda andrebbe valutato il RPCT, art. 5 c.3 lett. d).

**Innesto proposto.** La sonda è una **campagna** di quella piattaforma con tipo «accesso civico semplice» e un
modello di testo proprio; transparency-monitor fornisce solo le righe (ente, obbligo, norma, URL cercati, percorsi e
tentativi, `finding_key`) nel formato dell'elenco dei mancanti, e riceve indietro gli eventi interpretati, che
diventano eventi del rilievo. Nessuna seconda piattaforma, nessun secondo adattatore PEC.

### A.6 Che cosa deve decidere Fabio
Se la sonda si fa; chi è il richiedente; destinatario (RPCT o protocollo); dimensione della prima ondata e gruppo di
controllo; pubblicazione della campagna; quando, rispetto alla regola «nessuna comunicazione».
