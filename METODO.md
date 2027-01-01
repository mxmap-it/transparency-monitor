# Metodo — versione 1.3.0 (5/11/2026; 1.2.1, 1.2.0 e 1.1.0-beta restano descritte sotto)

> **Regola (Fabio, 5/11/2026): il metodo è documentato religiosamente e tenuto aggiornato**, per rigore
> scientifico e amministrativo: ogni stakeholder deve poter vedere quale controllo è stato fatto per dimostrare
> un'eventuale incoerenza. In pratica: (1) ogni cambiamento di misura o di classificazione arriva **nello stesso
> commit** con l'aggiornamento di questo file e una riga nel Registro delle revisioni; (2) la versione del metodo
> (`VERSIONE`) cambia a ogni cambiamento e viaggia in **ogni esito e ogni export**; (3) le fixture di invarianza
> bloccano i cambi silenziosi: `attesi.json` si rigenera **solo** con un cambio di metodo dichiarato qui;
> (4) ogni run cita versione del metodo e commit del codice (`git tag run/<run_id>`); (5) il sito pubblico ha una
> pagina «Metodo» generata da questo file, e ogni pagina di violazione spiega come si misura e con quali prove.

## Base normativa
- Art. 9 c. 1 d.lgs. 33/2013: le amministrazioni «non possono disporre filtri e altre soluzioni tecniche atte ad
  impedire ai motori di ricerca web di indicizzare ed effettuare ricerche all'interno della sezione» (verificato su
  Normattiva il 3/11/2026).
- Art. 45 d.lgs. 33/2013: vigilanza di ANAC. Art. 1 c. 32 L. 190/2012: comunicazione ad ANAC dell'URL dei dati sui contratti.

## Fonti degli URL (per ogni URL si registra la provenienza in `at_provenienza`)
1. **Registro ANAC «comunicazioni Art.1 comma 32 L.190/2012»** — `https://dati.anticorruzione.it/rest/legge190/ricerca`
   (pagina `dati.anticorruzione.it/#/l190`), anni 2015-2023 (il 2023 è l'ultimo disponibile al 3/11/2026; dati 2022).
   Campi: `codiceFiscale`, `ragioneSociale`, `url` (file XML), `esitoUltimoTentativoAccessoUrl`. Si tiene l'URL
   dell'anno più recente. **Non è il link alla sezione AT** ma al file XML che la norma vuole pubblicato in AT >
   Bandi di gara e contratti. Regole di derivazione:
   - `anac-l190-prefisso`: il percorso contiene un segmento con «trasparen» → URL fino a quel segmento;
   - `anac-l190-host-trasparenza`: l'host contiene «trasparen» → radice dell'host;
   - `anac-l190-regola-zf`: percorso con `/zf/index.php/` → `.../zf/index.php/trasparenza/index/index`.
2. **IndicePA** (CKAN JSON `datastore_search`, risorse `enti` e `categorie-enti`): codice IPA, sito istituzionale,
   categoria, comune ISTAT, PEC.
3. **Scoperta dalla home** (`home-sito-indicepa`, poi `home-host-l190`): link il cui testo è «Amministrazione /
   Società / Ente / Azienda trasparente», o href con `amministrazione-trasparente`/`/trasparenza`, o testo «Trasparenza».
4. **Anagrafica ANAC stazioni appaltanti** (mirror): natura giuridica e regione per chi non è in IndicePA.

Nei mirror ANAC dei dataset di open data (CIG, OCDS, stazioni appaltanti, centri di costo, pubblicazioni) **non c'è**
un campo con l'URL della sezione AT o del profilo del committente (verificato il 3/11/2026).

## Prove per ente
1. robots.txt dell'host della sezione (UA bot), archiviato con sha256; parser RFC 9309 (gruppo più specifico,
   regola più lunga, Allow vince a parità, `*` e `$`). Si valuta il percorso AT e, se sullo stesso host, l'URL del
   file XML L.190 per gli agenti `*`, `Googlebot`, `bingbot`. 4xx = tutto consentito; 5xx/errore = per RFC tutto vietato
   (registrato, non conta come blocco).
2. GET della pagina AT con UA da bot dichiarato e con UA da browser + URL del progetto. Si registrano HTTP,
   redirect, tempi, intestazioni rilevanti. Errore di rete solo sul bot: una ripetizione.
3. `X-Robots-Tag` e `<meta name="robots|googlebot|bingbot">` con `noindex`/`none`.
4. Firme di challenge/WAF (`sonda.py` FIRME): Cloudflare, Imperva/Incapsula, Akamai, Azure Application Gateway/Front Door,
   F5 ASM, Sucuri, AWS WAF, Radware, DDoS-Guard, JS-challenge, CAPTCHA (solo su pagine di blocco).
5. Facoltativa: seconda prova con Chromium headless (`browser`), senza risolvere CAPTCHA.

## Esito principale (in ordine di priorità)
`url non valido` (URL malformato, 404/410, nessun URL) · `irraggiungibile` (DNS, connessione, timeout, 5xx) ·
`tls invalido` · `bloccato da WAF/anti-bot` (firma riconosciuta, oppure bot respinto e browser accettato, oppure
401/403/405/406/428/429/503 a entrambi: in quest'ultimo caso `da_confermare_con_browser`) · `bloccato da robots.txt` ·
`noindex` · `accessibile`; `sezione non individuata` quando la home è leggibile ma non ha un link riconoscibile.
Tutti i segnali presenti finiscono in `segnali`. **Violazioni art. 9** = robots, noindex, WAF/anti-bot.

## Regola dei 3 giorni per gli esiti di rete (decisione di Fabio, 5/11/2026; in vigore dalla 1.3.0)
Un esito negativo dovuto alla rete non diventa mai un KO alla prima misura. Rientrano in questa regola
`irraggiungibile` (DNS, connessione, timeout, «TCP accettato e nessuna risposta», 5xx), `tls invalido` e i blocchi
per IP/ASN, sia AT sia PVL livello 1. Diventa **KO** solo se si ripete in **almeno 3 giorni di calendario diversi**,
con origini e meccanismo registrati per ogni giorno. Fino a quel momento resta **«provvisorio»** (`ko_provisional`,
con le date già misurate). Basta un solo giorno con esito positivo per chiudere il caso come «non riprodotto».
- Motivo: la controprova del 5/11 (DIAGNOSI-BETA §blacklist, seconda parte) ha mostrato blocchi dell'IP che
  spariscono nel giro di un giorno. 13 casi su 15 rispondevano il giorno dopo.
- La conferma a ≥ 60 minuti della 1.2.0 resta valida per WAF, robots e noindex, cioè dove la pagina risponde.
  Per gli esiti di rete non basta.
- Verso un ente (PEC, pagina ente, articolo) si usano solo KO confermati con la regola dei 3 giorni.
- Implementazione (1.3.0): `core/confirmation.py` (funzioni pure, condivise con PVL livello 1); nel giro AT `run.finale`
  applica la regola e scrive `conferma` = «confermato (N giorni)» / «ko_provisional (n/3 giorni)» / «non riprodotto» e
  `ko_days`; `run recheck` (da `scripts/recheck.sh`, una volta al giorno da cron) rimisura i provvisori non
  ancora misurati oggi (giorno UTC). Test: `tests/test_confirmation.py`.

## Piattaforma
Solo con prova (host del fornitore, `generator` dichiarato, nome del fornitore nella pagina); altrimenti «ignota».
Gli indizi (es. percorso `/L190/`, tema Bootstrap Italia) stanno in `indizi` e non sono attribuzioni. Regole in
`piattaforme.py`. WordPress, Drupal, Joomla, Liferay sono CMS dichiarati, non fornitori.

## Identità del client dal ciclo di gennaio 2027 (decisione di Fabio, D14, 7/12/2026)

- **Regola.** Le richieste reali si presentano come un **Chrome normalissimo**: User-Agent e intestazioni di una
  versione stabile corrente di Chrome, **senza** nome del progetto né URL. Motivo: un ente che riconosce Transparency
  Monitor potrebbe servirgli risposte diverse da quelle che vede un cittadino.
- **Che cosa cambia.** Spariscono il «bot del progetto» (`visibilita-pa/1.2 (+URL)`) e il suffisso `visibilita-pa (+URL)`
  dell'UA da browser. Restano curl e python-requests con l'UA di default, per misurare i blocchi per client, e il
  browser reale. Googlebot, Bingbot e crawler AI restano **solo** nelle regole di robots.txt: non si impersonano.
- **Quando.** All'inizio del ciclo di gennaio. I ricontrolli e le controprove di dicembre usano lo stesso client e lo
  stesso UA della prima misura, perché i WAF filtrano anche per UA e un cambio a metà giro renderebbe le misure non
  confrontabili.
- **Che cosa non cambia.** Ritmo per IP (≥ 5 s), niente CAPTCHA, niente login. Niente Tor e niente VPNGate (stessa
  decisione).
- Le regole «identità oneste» qui sotto valgono per i giri fino a dicembre 2026.

## Verifica estesa (1.1.0-beta, sugli enti con esito dubbio)
- **Identità oneste** nelle richieste reali: bot del progetto, python-requests e curl con UA di default, UA da browser
  con l'URL del progetto, browser reale (Chromium di Playwright, UA standard, nessun plugin di occultamento).
  Googlebot, Bingbot e crawler AI (GPTBot, ClaudeBot, CCBot, Google-Extended, PerplexityBot) **solo** nelle regole di robots.txt.
- **Origini:** server (datacenter, IP e ASN registrati) e desktop (IP residenziale), stesso codice.
- **Resilienza:** errori transitori (timeout, connessione chiusa, 502/503/504 senza firma) ripetuti con backoff 10 s e 30 s.
  **Conferma:** un blocco è «confermato» se si ripete in due giri a distanza ≥ 60 minuti; se all'ultimo giro non si
  ripete è «non riprodotto» e l'esito diventa «accessibile» (l'esito della prima prova resta in `esito_sonda`).
- **Meccanismi** (`tassonomia.py`): robots.txt (motori / altri client), WAF per User-Agent, WAF per IP/ASN, challenge JS,
  CAPTCHA, nessun client accettato (blocco totale o sito guasto), nessuna risposta, errore transitorio.
- **Diagnostica per tentativo:** DNS (A, AAAA, alias dal resolver di sistema), TLS (versione, emittente, scadenza, errore e tipo),
  catena dei redirect con intestazioni complete, dimensione, sha256 e primi 2 kB del corpo, vendor e regola, tempi.
  Log grezzo (dump HTTP o HAR) per ogni tentativo fallito, sha256 nei dati.
- **Caratterizzazione** (campione stratificato): via ANAC e via navigazione dalla home IndicePA e se coincidono;
  ricerca nella sezione di un CIG reale 2024-2025 dell'ente (preferito importo del lotto ≥ 40.000 €) e di «determina»:
  trovato / non trovato / ricerca assente / ricerca non funzionante.
- **Terza via** (aggancio a #57): link ai documenti di gara e piattaforme di e-procurement dalla Pubblicità a valore legale.

## Limiti noti
- L'URL ANAC è quello comunicato per i dati 2022 o precedenti: può essere superato.
- ~~La scoperta dalla home non vede menu generati via JavaScript.~~ **Superato** dall'imbuto di scoperta AT (at-discovery-0.2, dal 1/12/2026): L2 legge il DOM dopo JavaScript in un browser headless, L3 apre i menu e accetta i banner come un utente, L4 usa Chrome vero. Nel giro di dicembre 2.565 sezioni sono state trovate solo a L2-L4 (1.132 a L2, 37 a L3, 1.396 a L4). Resta da fare il ricontrollo finale dei negativi (D7: tutti i menu e i link in JavaScript, poi screenshot della pagina intera; ROADMAP R14.3).
- «Bloccato» con 403 a entrambi i client senza firma può essere un sito rotto: si conferma con `browser`.
- `bloccato da robots.txt` su un host di servizio (es. host che ospita solo i file XML) è comunque un filtro che
  impedisce l'indicizzazione di contenuti della sezione.

## Metodo AT — mappa e indicizzabilità delle sezioni, versione at-map-0.2 (6/11/2026)

Stato: **bozza da provare sul pilota (A5) prima dell'uso massivo**. Attua SPECIFICA §5.2 e ROADMAP-AT A1-A2.
Risponde a tre domande, per **ogni ente** (~30.700): *dove* vive l'Amministrazione trasparente (una o più
sezioni, anche su siti esterni), *se è accessibile*, *se è indicizzabile* — con ogni modo di blocco già
definito dal metodo 1.1.0/1.2.0, riscontrato e provato.

### Unità di misura e base dati

L'unità è la **risorsa**: una coppia ente × luogo (host+URL) che ospita la sezione AT o una sua parte
(schema `at_map`). Un ente ha spesso **più di una** sezione AT viva: quella sul sito istituzionale e quella
su una piattaforma esterna (es. trasparenza-pa.net, *third_party*). Ogni risorsa ha i **suoi** esiti: la
base dati finale (`at-index`) è, per ogni ente, l'elenco delle sezioni AT come URL con, per ciascuna,
accessibilità, indicizzabilità per identità, modi di blocco, prove (sha256), origine e client.

### Ruolo delle sezioni e verdetto aggregato per ente (decisione di Fabio, 6/11/2026)

Quando un ente ha più sezioni AT vive, **ognuna è una risorsa a sé e si valida individualmente**: non si
sceglie «quella buona». Ogni sezione porta un **ruolo** (`role`):

- `primary` — la sezione raggiungibile dal **sito istituzionale**: scoperta (anche) via `home_link`
  (compreso il DOM renderizzato) o raggiunta per redirect da quel link. È quella da cui il cittadino
  entra; di norma una sola.
- `secondary` — ogni altra sezione viva: ospita altri dati, è la piattaforma del fornitore, o esiste
  solo nei link PVL. Il **come la conosciamo** è `discovered_via` (`anac_l190`, `internal_search`,
  `pvl_link`, `redirect`): ruolo e via di scoperta insieme tipizzano la sezione (es. «secondaria,
  nota solo dal registro ANAC» ≠ «secondaria, linkata dalle pagine di gara»).

Un ente **senza** sezione `primary` ha già l'anomalia `section_not_linked_from_home` (navigabilità,
art. 9 c.1). Il **verdetto aggregato per ente** (`entity_verdict`) segue la regola:

> **se anche una sola sezione viva non è indicizzabile dai motori, c'è violazione della norma.**

- `compliant_art9` — almeno una sezione viva e **tutte** le vive indicizzabili dalle identità di motore;
- `violation_art9` — almeno una sezione viva **bloccata** ai motori (robots, noindex, WAF, challenge…),
  qualunque sia il suo ruolo: ogni sezione è un canale ufficiale e va indicizzabile; le sezioni bloccate
  sono elencate una per una (`blocked_sections`) con il loro verdetto, ruolo e via di scoperta;
- `no_live_section` / `no_section_found` — nessuna sezione viva (o nessuna trovata): il giudizio passa
  ai casi di accessibilità (irraggiungibilità, 3 giorni, coda residenziale), non all'art. 9.

Il verdetto aggregato si pronuncia **solo dopo le conferme** (≥ 60 min per robots/noindex/WAF, 3 giorni
per la rete) e resta interno fino alla validazione giuridica (R2.5).

### Scoperta (discovery): da dove vengono le sezioni

In ordine, tutte le vie, ognuna registrata in `discovered_via`:

1. `anac_l190` — l'URL comunicato ad ANAC (registro L.190); può essere superato: è un input, mai la verità.
2. `home_link` — il link «Amministrazione trasparente» dalla home del sito istituzionale (obbligatorio,
   d.lgs. 33/2013 art. 9 c.1): testo, alt/title/aria, menu, DOM renderizzato se serve.
3. `internal_search` — la ricerca interna del sito (solo su pagine accettate, lezione del pilota).
4. `pvl_link` — **incrocio con i link PVL** del run `2026-11-pvl`: gli host dei `documenti_di_gara_link`
   dell'ente che rispondono come sezioni AT (pattern `/amministrazione-trasparente`, titolo, All. A)
   scoprono sezioni che le vie 1-3 non vedono. È la via che trova le **condizioni anomale** (sotto).
5. `redirect` — ogni redirect incontrato dalle vie 1-4 che atterra su un host diverso.
6. Dal 1/12/2026 l'imbuto di scoperta (at-discovery-0.1, sezione sotto) passa a `map.py build` le sezioni che ha trovato (`discovered` nell'entità): quelle raggiunte dalla home entrano come `home_link`, quelle solo esistenti (sitemap, percorso noto) come `known_url`, che è secondaria e dà `section_not_linked_from_home`. La risorsa porta `discovery` (livello, metodo, tipo di link, uscita).

### Condizioni anomale (sono esiti, non scarti)

| condizione | significato | esito registrato |
|---|---|---|
| più sezioni AT vive su host diversi | istituzionale + esterna (o più esterne) | tutte misurate; `sources_disagree` se pubblicano cose diverse (campione di sottosezione) |
| URL L.190 morto ma sezione trovata altrove | registro ANAC superato | `anac_l190_stale` (segnale), la sezione vera è la misura |
| sezione trovata **solo** via `pvl_link` | AT non raggiungibile né dalla home né dal registro | `section_not_linked_from_home` (violazione di navigabilità art. 9) |
| home e sezione su host con politiche robots diverse | vedi «catena di indicizzabilità» | l'esito per identità è il **peggiore** della catena |
| stessa piattaforma esterna per molti enti | blocco/hoster condiviso | aggregato per `platform` (pagina hoster) |

### Indicizzabilità: la catena, non il singolo host

Una sezione è indicizzabile solo se **tutta la catena** lo è. Per ogni risorsa si valutano, **separatamente
per identità** (ROBOTS_IDENTITA del metodo 1.1.0: `*`, Googlebot, Bingbot = motori ex art. 9; GPTBot,
ClaudeBot, CCBot, Google-Extended, PerplexityBot = crawler AI, indicatore; bot del progetto, curl,
python-requests = automatismi):

1. **robots.txt dell'host istituzionale** (parser RFC 9309, gruppo più specifico, Allow a parità): se nega
   la home o il percorso del link, i motori non arrivano alla sezione da lì;
2. **robots.txt dell'host della sezione AT** (quando è un host diverso, il caso frequente): si confrontano
   i **due** robots e si registrano entrambi con sha256; il verdetto per identità è il peggiore;
3. `X-Robots-Tag` e `<meta name="robots|googlebot|bingbot">` con `noindex`/`none` sulla pagina della sezione;
4. **blocchi attivi** per identità e origine (tassonomia 1.1.0, invariata): WAF per User-Agent, WAF per
   IP/ASN, challenge JS, login, rate limit, blocco silenzioso per IP di datacenter (`access_scope` di
   PROBING-METHOD: un host che respinge i client automatici o gli IP datacenter è de facto non
   indicizzabile dai motori che da lì partono);
5. **accessibilità di base** (DNS, TCP, TLS, HTTP: OONI decide il basso livello, stringhe verbatim; regola
   dei 3 giorni per gli esiti di rete; TLS invalido con rilettura senza verifica, mai «WAF»).

Verdetto per risorsa × identità: `indexable` · `blocked_robots_home` · `blocked_robots_section` ·
`blocked_noindex` · `blocked_waf_ua` · `blocked_waf_ip` · `blocked_challenge` · `login_required` ·
`rate_limited` · `unreachable` · `tls_invalid` · `not_decidable`. **Violazione art. 9** quando il blocco
colpisce un'identità di motore (`*`, Googlebot, Bingbot); per le identità AI e gli automatismi è un
indicatore, finché Fabio non decide diversamente. Conferme: ≥ 60 min per robots/noindex/WAF (metodo 1.2.0),
≥ 3 giorni UTC per gli esiti di rete (1.3.0).

### Costi e ordine

La scoperta e il profilo robots costano poco (2-4 richieste per host, robots.txt + home + sezione), quindi
**si anticipano**: prima la mappa con l'indicizzabilità statica (robots/meta/header) di tutti gli enti, poi
i blocchi attivi con la scala di client (browser) solo dove serve, poi le origini aggiuntive (Tor, desktop
notturno) per i casi aperti, con screenshot alla chiusura (PROBING-METHOD).

### Chi altro è bloccato? L'indicizzazione effettiva (domanda di Fabio, 6/11 sera)

Quando un host respinge i nostri client datacenter, il blocco può colpire anche i motori e i crawler AI.
Come lo capiamo, senza mai impersonare Googlebot (regola ferma):

1. **Dichiarazioni**: robots.txt per identità (già nella catena) — ciò che l'ente *dichiara* di negare.
2. **Comportamento verso gli automatismi onesti**: la scala di client per origine — ciò che il WAF *fa*.
3. **Indicizzazione effettiva (nuova verifica)**: si interroga l'indice dei motori (`site:host` +
   «amministrazione trasparente», da browser, come qualunque utente) e si registra se le pagine della
   sezione **sono nell'indice**: se ci sono, Googlebot passa qualunque cosa faccia il WAF con noi; se
   mancano e il sito è vivo, il blocco è efficace verso il motore. È la prova osservazionale che chiude
   il cerchio: dichiarato (robots) → agito (WAF) → effetto (indice).
4. **Raggiungibilità AI su richiesta (`ai_fetch`, idea di Fabio 6/11 sera, provata lo stesso giorno)**:
   un prompt parametrato in una chat AI («apri questo URL dal vivo e riporta SOLO il `<title>` esatto,
   o l'errore») fa scattare il fetcher su richiesta del fornitore (ChatGPT-User, Claude-User, …: agenti
   diversi dai crawler di training) verso l'URL voluto, e la risposta dice se lo raggiunge. Prima prova
   su 3 sezioni AT × 4 fornitori: il trigger funziona; ChatGPT misura il blocco attivo (passa quasi
   ovunque), DeepSeek idem (bloccato ovunque), Claude rispetta robots.txt (`ROBOTS_DISALLOWED` = il
   dichiarato visto dal fornitore), Gemini può servire dalla cache (un ✓ non prova il fetch; un ✗ pesa).
   Regole: 2 conferme in giorni diversi; ritmo **con calma, costante ma lento** (poche sedute brevi e
   regolari, pochi URL per seduta — regola di Fabio); dal browser con gli account di Fabio
   (sua autorizzazione, che copre la comunicazione degli URL misurati a questi fornitori, in deroga
   limitata a questo scopo); nel modello dati è `client = ai_fetch:<provider>`. Dettaglio e matrice:
   diagnosi/at-map-pilot-2026-11/AI-FETCH-2026-11-06.md.

### Difformità tecnico-normative dell'ente (per le PEC ad hoc, decisione di Fabio 6/11 sera)

Principio (Fabio, 6/11 sera): **ogni nostro problema di rilevamento va interrogato come candidata
difformità dell'ente** nell'applicare la norma — l'etichetta sbagliata («Società trasparente» dove va
«Amministrazione trasparente» o viceversa), il link non cliccabile in modo accessibile (sola immagine,
solo JavaScript) sono insieme la causa del nostro inciampo e una violazione da notificare. Quindi ogni
correzione del rilevatore **registra** la difformità che l'ha resa necessaria, mai solo aggirarla. Questi si tipizzano in `publication_defects` sul documento dell'ente e alimenteranno
PEC ad hoc (nessuna PEC parte ora: resta la regola «nessuna comunicazione a terzi» fino a decisione):

| codice | difformità | fonte normativa toccata |
|---|---|---|
| `anac_l190_stale` | URL comunicato ad ANAC morto o superato | art. 1 c. 32 L. 190/2012 (comunicazione veritiera) |
| `l190_url_without_scheme` | URL malformato nel registro ANAC (senza `https://`) | idem |
| `ipa_site_outdated_gov_it` | sito in IndicePA sul dominio `.gov.it` dismesso | obbligo di aggiornamento IPA (CAD art. 6-ter) |
| `ipa_site_wrong` | sito in IndicePA che non è il sito istituzionale (portale turistico, albo) | idem — rilevazione manuale per ora |
| `anac_l190_entity_not_in_ipa` | ente nell'elenco ANAC L.190 che l'IPA non censisce più (cessato/accorpato): esce dal perimetro con causa, mai conteggiato come violazione | art. 1 c. 32 L. 190/2012 + CAD art. 6-ter — riconciliazione input↔IPA sul CF prima della misura (diagnosi 6/11: 13/14 «senza home» del pilota) |
| `ipa_site_missing` | ente vivo nell'IPA senza `Sito_istituzionale`: discovery solo via cross-pvl/ANAC | CAD art. 6-ter |
| `tls_chain_incomplete` | catena di certificati incompleta: il browser la ricostruisce (AIA), ma curl, molti bot e crawler no — il sito è di fatto inaccessibile a parte dei client | CAD art. 51 / misure minime AgID — **automatizzato**: gradino `tls` nella scala (gli errori TLS salgono fino al browser; browser accettato dopo soli rifiuti TLS ⇒ nessun blocco attivo, difetto registrato in `summary.tls_chain_incomplete`); diagnosi 6/11: gazzettaamministrativa, notariato e altri |
| `section_not_linked_from_home` | sezione non raggiungibile dalla home | art. 9 c. 1 d.lgs. 33/2013 |
| `at_link_image_only` | link AT come sola immagine senza testo/alt: non cliccabile in modo accessibile, e infatti rompe anche il rilevamento automatico | art. 9 + accessibilità (L. 4/2004) — **automatizzato**: `locate` separa gli attributi accessibili dal nome file dell'immagine; se decide solo quest'ultimo, il link è trovato ma segnato non accessibile |
| `at_label_nonstandard` | etichetta del link diversa dalle denominazioni prescritte («Amministrazione trasparente»; «Società trasparente» per le società, det. ANAC 1134/2017) | art. 9 c. 1 («apposita sezione denominata…») — automatizzato sull'etichetta; la verifica stretta per tipo di ente (una società che scrive «Amministrazione trasparente» e viceversa) arriva col censimento tipizzato |
| `at_link_requires_js` | link attivabile solo via JavaScript (href `javascript:void(0)`) | accessibilità — rilevazione dal DOM renderizzato, da automatizzare |
| `datacenter_blocked` (access_scope) | accesso parziale: cittadino sì, client datacenter no | art. 9 (indicizzabilità effettiva a rischio) |

### Scala di client sui respinti (A3, 6/11/2026)

Solo sulle risorse che respingono il bot: **bot → curl con UA da browser → Chromium headless (Playwright)
→ Chrome reale** (undetected-chromedriver, finestra su Xvfb). La scala si ferma al primo client accettato
e **chi passa dice che cosa blocca**: passa l'UA da browser = `blocked_waf_ua`; passa solo un browser vero
= `blocked_challenge`; non passa nessuno con firme WAF = candidato `blocked_waf_ip`: **il caso va in coda
residenziale** — si riprova dal pc client su linea residenziale, con Chromium headless dotato delle
funzionalità stealth/anti-rilevamento (decisione di Fabio, 6/11/2026); se da lì passa, è blocco
datacenter (`datacenter_blocked` di PROBING-METHOD), se no è blocco per tutti; 401/429/CAPTCHA a tutti = `login_required`/`rate_limited`/
`blocked_challenge`; errori di rete uguali per tutti non dipendono dal client (si sale di un solo gradino
di browser, poi OONI e regola dei 3 giorni). Se un client onesto passa, la sezione è **viva** e il blocco
è per client, registrato per identità. La via di discovery 3 usa il browser dove curl non trova il link
AT: DOM renderizzato (menu JS) e poi la **ricerca interna** del sito con «amministrazione trasparente»
(`internal_search`). Ogni risorsa scalata registra `clients` (tentativi con esito), `accepted_by`,
e i verdetti si ricalcolano con l'accessibilità del client accettato. Identità oneste, nessun CAPTCHA
risolto, ritmo del Pacer a ogni gradino. Codice: `core/clients.py` (orchestratore e `classify` puro),
`map.py --ladder`.

### Prove e riproducibilità

Ogni verdetto porta: sha256 di robots.txt (entrambi gli host), della pagina, degli header; `origin_id`,
client, ts, versione del metodo; le misure OONI grezze; il manifest del run. Fixture d'invarianza sul
pilota (223 enti della beta) prima di ogni cambio di classificazione.
Dallo sha256 del corpo si risale alla traccia archiviata (richieste, redirect, status, User-Agent, IP) con
l'indice delle prove (sezione «Indice delle prove», evidence-index-0.1).

### Perimetro del verdetto e rimisura (1/12/2026)

- **Regole sulle risorse** (`products/at/rules.py`, decisione di Fabio in `decisions/albo-pretorio-2026-12-01.md`
  e revisione R1.4): le pagine d'errore (`/error.html`) e gli URL di risultati di un motore di ricerca **non sono
  sezioni AT** ed escono dalla mappa all'export (`excluded_resources`, con la regola); l'**albo pretorio** resta
  nella mappa con `rule: "albo_pretorio"` ma **non conta** per il verdetto dell'ente (`entity_verdict.albo_sections`,
  `entity_summary.albo`). La mappa salvata non cambia: le regole si applicano in `entity_verdict`/`entity_summary`
  e in `export`.
- **Solo la sezione AT decide** (Fabio, 1/12/2026 sera: «Conta solo AT, albo pretorio può non essere
  raggiungibile»). Un albo chiuso ai motori, bloccato ai datacenter o irraggiungibile, anche su una piattaforma di
  terzi, non decide mai lo stato AT dell'ente, né in peggio né in meglio. Se l'unica sezione viva di un ente è un
  albo, l'ente resta «non ancora misurata».
- **Riconoscimento dell'albo, regola `albo-1`** (`rules.resource_rule(url, titles)` e `rules.rule_of(risorsa)`,
  1/12/2026 sera). La regola del mattino guardava solo i segmenti interi del percorso (`albo`, `albo-pretorio`…) e
  non vedeva due casi:
  - il **Comune di Podenzana**, con l'albo del gestore su `albo.studiok.it/podenzana/trasparenza/`: il percorso
    dice «trasparenza», ma la pagina si presenta come «Albo Pretorio - Comune di Podenzana» sia dal server sia da
    casa, e l'albo stava nel nome dell'host;
  - i segmenti composti, come `dettaglio-albo-pretorio`, `menu-albo-pretorio`, `12-albo-pretorio`,
    `albopretorio.aspx` e `albo-pretorio-online`.

  Ora una risorsa è albo se vale almeno uno di questi tre segnali:
  1. **Percorso.** Si guarda l'ultimo segmento che nomina l'albo o la sezione di trasparenza. È albo se nomina
     l'albo, cioè se contiene la parola `albo` come parola intera (`albo`, `albopretorio`, `alboonline`…). Un
     segmento che nomina entrambi è una pagina d'ingresso comune e resta AT. Esempi:
     - `/web/trasparenza/dettaglio-albo-pretorio` è l'albo dentro l'AT;
     - `/albopretorio/ita/trasparenza_amministrativa.asp` è l'AT dentro l'albo.
  2. **Titolo.** Il titolo della pagina registrato dalla mappa (evidenza del server, scala dei client, prova da
     casa) nomina l'albo pretorio o l'albo online, e nessun titolo nomina la trasparenza.
  3. **Host.** Il primo nome dell'host è un nome d'albo (`albo.`, `albo-…`, `albopretorio…`) e il percorso non
     nomina la trasparenza. Con un percorso di trasparenza l'host da solo non basta: per esempio
     `albo.comune.montelupo-fiorentino.fi.it/web/trasparenza/trasparenza` ha il titolo «Amministrazione
     Trasparente» e resta una sezione AT.

  «Nomina la trasparenza» vuol dire che contiene `trasparen…` (anche `AmministrazioneTrasparente`) oppure il
  decreto (`DL33`, `dlgs33`, `d.lgs.33`). Un nome che contiene «albo» solo per caso non conta mai: Albosaggia,
  Pralboino, la scuola «G. Albo».
- **Effetto sulla mappa di novembre** (1/12/2026 sera):
  - le risorse albo passano da 109 a 166 su 15.294 sezioni: 58 in più (50 dal percorso, 8 dal titolo) e 1 in meno
    (una pagina di trasparenza dentro il portale dell'albo di Ciriè);
  - nel Monitor cambiano 41 enti:
    - 4 passano da «bloccata ai datacenter» a «in regola»: Podenzana, Borgonovo Val Tidone e Gattatico
      (`albo.studiok.it`), Pezzaze (`albo.apkappa.it`);
    - 7 passano da «bloccata ai datacenter» a «non ancora misurata»;
    - 29 passano da «in regola» a «non ancora misurata», perché l'unica sezione era un albo;
    - 1 passa da «non ancora misurata» a «in regola».
- **Rimisura** (`map.py remeasure --host-re R --label L`): ogni sezione salvata il cui host corrisponde a R si
  rimisura con la stessa logica di `cross-pvl` (robots.txt dell'host della sezione, pagina, noindex, blocchi
  attivi), una richiesta per URL distinto. La misura precedente **non si cancella**: passa in `history` della
  risorsa; i campi correnti diventano quelli nuovi, con `remeasured: {label, ts}`. Ogni cambio di stato
  (per ente) va in `lavoro/at-map/changes-2026-12.jsonl` con prima/dopo, `Last-Modified` del robots.txt e causa.
  Una pagina che ora atterra su una pagina d'errore è `not_at_section` (non viva). Prima della prima scrittura si
  copia la base in `<run>.before-remeasure-<label>.sqlite`.
- Primo uso: `tpn-robots-2026-11-29`, le ~2.900 sezioni su trasparenza-pa.net dopo il cambio del robots.txt del
  29/11/2026 (`User-agent: *` con Disallow solo su /cache/, /q/, /error.html).
- **Misure aggiunte** (`tools/at/additions.py`, 1/12/2026). Servono quando una sezione manca dalla mappa e il DB
  principale è occupato da un altro lavoro, cioè quando il lock `remeasure.lock` è tenuto.
  - La misura si fa con `map.py build` in un run a parte (`lavoro/at-map/<run>.sqlite`), con la stessa logica e lo
    stesso ritmo.
  - Le sezioni vive diventano righe di `lavoro/at-map/additions-2026-12.jsonl`, nella forma dei cambiamenti: prima
    `at_not_measured`, poi lo stato misurato, con `label` e la risorsa completa.
  - `make_real_data` le aggiunge alla mappa dell'ente e ai cambiamenti.
  - Gli id di misura con suffisso (`<CF>-esercito`) si attaccano al CF.
  - Le sezioni non vive (es. `tls_invalid`) non diventano risorse; si annotano nella decisione e la regola dei 3
    giorni vale come sempre.
  - Primo uso: `difesa-2026-12-01`, Ministero della Difesa e Forze armate.

### Ricontrollo confermabile della mappa AT, versione at-map-0.4.2 (9/12/2026, T-005; 0.4.1 dell'8/12/2026, T-004; 0.4 del 2/12/2026, pacchetto W1-2)

**0.4.1 (8/12/2026, ticket T-004).** `map.fetch_page`: se l'handshake TLS fallisce solo per «dh key too small» (server
che offrono solo DHE con chiave corta, es. Gazzetta Amministrativa: OpenSSL 3 rifiuta, Chrome apre), la lettura si
ripete con `DEFAULT@SECLEVEL=0`, **con la verifica del certificato attiva**, e la risorsa porta `weak_handshake` fra
le prove. Vale per le nuove misure della mappa (`build`, `cross-pvl`, `remeasure`); il ricontrollo in corso
(`recheck-2026-12h`) resta con il client della prima misura per confrontabilità (D14).


**Correzioni della misura.** Valgono per `map.py build`, `cross-pvl`, `remeasure` e per il ricontrollo.
- **Firme WAF solo sulle risposte respinte (AT-18).**
  - Fino alla 0.3 `active_block` leggeva le firme anche su una pagina servita: l'header `x-iinfo` di Imperva sui
    200, lo script `challenge-platform` che Cloudflare inietta nelle pagine normali, un riferimento a Radware. Così 16
    sezioni della mappa cross-pvl (13 nel Monitor) risultavano «solo browser» pur rispondendo 200 al bot.
  - Dalla 0.4 una risposta è **respinta** se non ha status, ha status ≥ 400, ha un titolo di blocco con corpo piccolo
    oppure una firma di sfida (CAPTCHA, JS-challenge generica, che `sonda.firme` toglie già dalle pagine grandi). Solo
    allora le firme dicono quale blocco.
  - La scala di client della mappa usa lo stesso giudizio: `clients.judge_served` e `clients.run_ladder_served`,
    giudizio `served-0.1`. `clients.kind`, `accepted`, `run_ladder` e `classify` non cambiano finché la controprova
    residenziale li usa (fino al suo `.finished`); `map.access_outcome` non cambia.
- **Stato del robots.txt (AT-M3).** `fetch_robots_full` registra status, errore, content-type, traccia e uno stato:
  - `robots_ok`: 200 testuale, si applica;
  - `robots_absent`: 4xx, nessun divieto (RFC 9309);
  - `robots_unreachable`: 5xx, 429, rete, timeout, TLS.

  RFC 9309 §2.3.1.4 chiederebbe di leggere un robots irraggiungibile come «tutto negato». Il verdetto di
  indicizzabilità **non cambia**: resta «nessun divieto» come fino alla 0.3, e lo stato si registra accanto al
  verdetto. Il testo del robots.txt si archivia come blob, con la stessa impronta di `robots_section_sha256` (sha256
  del testo UTF-8).
- **Tracce (AT-08, parte della mappa).**
  - Ogni risorsa misurata porta `trace_sha256`, cioè la traccia curl archiviata (richieste, redirect, header e corpo).
  - `robots.home` e `robots.section` portano stato e traccia; `ladder_traces` le tracce dei gradini.
  - `clients.normalize` passa la traccia con la chiave ereditata di `checks.curl` (`traccia_sha256`, la legge anche la
    controprova); per i gradini del browser senza traccia curl si archivia il corpo.
  - Se curl non scrive la traccia (processo scaduto) si archivia l'esito stesso: nessuna misura resta senza prova.
- **Tunnel solo con uno slot (AT-M1, parte della mappa).**
  - La controprova dentro `map.py --ladder` (`residential_countercheck`) prende uno slot di `core/tunnel.py`: lavoro
    `map-ladder`, finestra 00-07 Europe/Rome, 3 connessioni in tutto, priorità.
  - Fuori finestra, senza slot, con lo slot da cedere o con il tunnel giù il caso va nella coda residenziale
    (`lavoro/at-map/residential-queue.jsonl`) e resta candidato.
  - `map … --ladder` resta fra i lavori legacy di `core/tunnel.LEGACY_JOBS` finché il registro degli slot non lo toglie;
    dalla ops-pace-0.3 un processo che tiene uno slot conta solo per quello.

**Ricontrollo** (`products/at/recheck.py`, `map.py recheck …`; gap AT-03, AT-02, AT-04).
- **Universo congelato** (`recheck init --run 2026-12`):
  - le 13.407 sezioni di `build/real/run.json` (generato il 1/12 alle 22:10Z, sha256 nel DB), cioè 13.049 coppie
    ente-URL e 12.791 URL;
  - l'host del sito istituzionale di ogni ente dagli ingressi dell'imbuto (IPA, `full-2026-12-entities.json`), con
    ripiego sul perimetro dell'11/11; 289 coppie restano senza host istituzionale;
  - i bersagli della scala: 1.084 URL `datacenter_blocked` della mappa cross-pvl (1.106 sezioni) e 14 URL «solo
    browser».
- **Passate.**
  - Una misura per URL per giorno UTC, per 3 giorni diversi.
  - Stesso client e stesso UA della prima misura (`checks.curl`, `UA_BOT`): il cambio di UA di D14 (iii) aspetta
    l'inizio del ciclo.
  - Per ogni URL: la pagina, il robots.txt dell'host della sezione e quello dell'host istituzionale dell'ente, una
    lettura per host e giorno.
  - Due misure dello stesso URL distano almeno 60 minuti. Ritmo: Pacer condiviso, ≥ 5 s per IP fra processi.
- **Catena con l'host istituzionale (AT-02).** Per le sezioni trovate dai link PVL la 0.3 valutava solo il robots
  dell'host della sezione. Il ricontrollo valuta la catena completa: se la sezione sta su un altro host, il robots.txt
  del sito istituzionale deve lasciare ai motori la home («/»), altrimenti `blocked_robots_home`. Con lo stesso host
  conta un robots solo.
  - Accanto alla catena si registra il verdetto della **sola sezione** (`section_status`, `section_outcome`,
    `section_confirmation`), con gli stessi ingressi della misura di novembre: `changed_from_first` confronta questo
    con novembre.
  - Effetto atteso, da portare a Fabio prima che la catena entri nel Monitor (W2-2): nelle prime 17 misure del 1/12
    la catena chiude ai motori 9 sezioni, 7 delle quali in regola come sola sezione. Molti siti comunali hanno
    `User-agent: *` con `Disallow: /` ed eccezioni per Googlebot e Bingbot, e «tutti (*)» è fra le identità dei
    motori (at-map-0.2).
- **Stato per sezione** (`section_state`): gli stati del Monitor più `at_not_live`, con l'esito di accessibilità.
  - Una sezione che la controprova ha visto bloccata ai datacenter resta `at_datacenter_blocked` finché il server è
    respinto.
  - Se il server ora passa, lo stato viene dalla misura: il blocco è cessato.
- **Conferma** (`core.confirmation.confirm_series`, funzione nuova; le altre non cambiano).
  - Esiti con la pagina che risponde (robots, noindex, WAF, indicizzabile): «confirmed» con due misure concordi a
    ≥ 60 minuti.
  - Esiti di rete o d'origine (DNS, connessione, timeout, connessione chiusa, 5xx, TLS, WAF che respinge il bot,
    limite di traffico, CAPTCHA, bloccata ai datacenter): «confirmed» solo in 3 giorni UTC diversi, prima
    `ko_provisional` con `ko_days`.
  - Con 3 passate in 3 giorni UTC diversi valgono sia la regola dei 60 minuti di questo METODO sia le ≥ 3 misure in
    giorni diversi di SPECIFICA §5.4, comunque si risponda a D1.
  - Un esito di rete confermato dal server diventa «confermato» per il Monitor solo dopo la controprova da casa
    (decisione del 1/12): finisce nella lista della coda residenziale.
- **Storia.** Ogni coppia ente-URL ha in `confirmations`:
  - stato, conferma e `ko_days`;
  - `changed` (esiti diversi fra le passate) e `changed_from_first` (diverso dalla misura di novembre);
  - `history`: la misura di novembre e ogni passata, con sha256 di pagina, traccia e robots.
- **Imbuto in corso.** Il run `full-2026-12` dell'imbuto è partito prima del Pacer condiviso e non vede i turni degli
  altri processi. Il ricontrollo rinvia gli URL il cui IP, o quello del sito istituzionale degli enti, è l'IP di una
  home che l'imbuto deve ancora visitare, e li riprova ogni 10 minuti. Dopo il `.finished` dell'imbuto, o se nessun
  processo `discovery run` del run è vivo (imbuto fermato), nessun rinvio.
- **Scala dal server** (`map.py ladder-recheck`).
  - Bot, UA da browser e Chromium headless, dal server, con il giudizio `served-0.1`. Mai il tunnel, mai il Chrome
    condiviso.
  - Ogni gradino registra status, tipo e traccia.
  - I `blocked_waf_ip` (nessun client passa dal server) vanno nella lista della coda residenziale.
- **Coda residenziale: solo la lista** (`recheck queue`).
  - Contiene i candidati della scala, le sezioni con esito di rete o d'origine all'ultima misura e i casi messi in coda
    da `map.py`.
  - Non parte senza l'ok di Fabio (D8 g, D14), e allora solo con uno slot di `core/tunnel.py` nella finestra 00-07.
- **Dove sta.** `lavoro/at-map/recheck-2026-12.sqlite`, tabelle `targets`, `fetches`, `robots`, `rechecks`,
  `confirmations`, `ladder`, `ladder_targets`, `residential_queue` e `meta`. La mappa cross-pvl non si tocca.
  - Verifica: `recheck verify` (criteri di chiusura di W1-2, campione di 100 tracce ritrovate nell'archivio).
  - `select count(*) from rechecks where trace_sha256=''` deve dare 0. Nel piano la colonna si chiamava
    `traccia_sha256`: il nome è inglese per AGENTS.md.
- **Correzioni della revisione #6 (versione «prossima», valgono dal giro successivo; i giri pubblicati non si
  riscrivono).**
  - Percorsi con la query: le regole del robots.txt si confrontano con percorso **e** query
    (`indexability._path`), in mappa, cross-pvl, rimisura, ricontrollo e beta; `Disallow: /*?` ora vale.
  - Link AT della home su un altro host: il robots.txt del sito istituzionale si applica a «/», non al percorso
    del link (come il ricontrollo, AT-02).
  - BOM UTF-8 in testa al robots.txt tolto prima della lettura (`core/robots.analizza`); lo sha256 non cambia.
  - Intestazioni HTTP lette senza distinzione di maiuscole (`Content-Type`, `Last-Modified`), in mappa e beta.
  - Via dell'imbuto `known_path` letta come `known_url` (sezione non raggiunta dalla home, ruolo secondario).
  - `anac_l190_stale`: non scatta se l'URL L.190 coincide con una sezione viva già trovata (stesso URL o stesso
    URL finale); la via scartata come doppione resta in `also_via`. Cross-pvl ricalcola le anomalie con l'URL
    L.190 dell'ente.
  - Cross-pvl: due link PVL che arrivano alla stessa pagina finale danno una sezione sola (`duplicate`).
  - Rimisura: trace, robots, scala e controprova da casa della misura precedente passano in `history`; se la
    sezione ora risponde dal server l'esito della controprova non prevale più (`at_datacenter_blocked` cessa).
  - Mappa: un ente finito in errore dello strumento si riprova al build successivo (`status` conta `errors`).
- **Correzioni della verifica (2/12, at-map-0.4, regola `recheck-confirm-2`).** Prima che il ricontrollo arrivasse
  al secondo giorno; le conferme già scritte si ricalcolano dalle misure salvate.
  - **Conferme aperte oltre i 3 giorni.** Fino a ieri un URL non si misurava più dopo 3 giorni: un esito di rete
    comparso al 2° o 3° giorno restava `ko_provisional` per sempre, e un cambio all'ultima passata restava `measured`.
    Ora un URL si rimisura, una volta per giorno UTC ed entro `--max-span` (7 giorni dal primo), finché la conferma di
    uno degli enti che lo citano è aperta (`ko_provisional` o `measured`).
  - **Tre giorni veri.** Due misure di un URL con esito di rete distano almeno 12 ore, e la conferma chiede almeno
    36 ore fra la prima e l'ultima misura della coda di rete (`confirm_series`, parametro nuovo `min_span_seconds`;
    senza il parametro la funzione non cambia). Prima bastavano 23:55, 00:56 e 00:00 di tre giorni, cioè circa
    24 ore.
  - **`server_confirmed`.** Un esito di rete o d'origine confermato in 3 giorni dal solo server vale
    `server_confirmed`, non `confirmed`: diventa confermato per il Monitor solo dopo la controprova da casa (decisione
    del 1/12). `confirmed` resta per gli esiti con la pagina che risponde (robots, noindex, WAF, indicizzabile).
  - **Criterio di chiusura sugli esiti di rete.** Ogni sezione con esito di rete all'ultima misura è
    `server_confirmed`; quelle tornate a rispondere contano come non riprodotte (`recheck verify`, `not_reproduced`).
  - **Imbuto: anche le piattaforme.** Il rinvio copriva solo l'IP delle home in coda all'imbuto, ma l'imbuto visita
    anche le piattaforme delle sezioni AT: fra 23:53Z e 00:13Z del 2/12 quattro host in comune (per esempio
    `servizionline.hspromilaprod.hypersicapp.net`, richieste a 1 s di distanza). Ora si rinviano anche gli IP di
    `known_at` e `l190_url` degli enti in coda e di ogni host che l'imbuto ha toccato negli ultimi 30 minuti (URL,
    URL finale, sezione trovata, candidati). Resta un limite: una piattaforma che l'imbuto scopre in quel momento si
    vede solo dal tentativo successivo.
  - **Bersagli in più della scala** (`recheck add-ladder --source issue-1`): gli URL delle sezioni dell'issue #1
    (R45 e R46) che non erano fra le `datacenter_blocked`, fra cui `ice.patisweb.it` (Seeweb 428). Sogei e
    `cris.unibo.it` non hanno una sezione AT nell'universo e restano fuori.
  - **Date fisse (OPS-05).** Enti e run dell'imbuto seguono `--run` (`full-<run>`); `map.py cross-pvl-residential`
    prende `--countercheck-db` (predefinito quello di novembre) e `remeasure` scrive `changes-<mese UTC>.jsonl`.
    Perimetro e mappa cross-pvl restano ingressi di novembre, con `--perimeter` e `--maps`.
  - **Limite di traffico (2/12 mattina).** Un URL che risponde 429 o 509 (`rate_limited`) ferma il gruppo del suo IP
    nel ciclo e quell'IP resta in pausa per un'ora (`RATE_COOLDOWN`); `last_cycle.rate_cooldown` conta gli URL in
    pausa. Nella notte 1-2/12 un hosting di scuole ha risposto 509 a 189 misure di fila fra 03:37Z e 06:48Z: erano
    richieste inutili e allungavano il limite. Esiti e conferme non cambiano: il 509 resta un esito di rete da
    confermare in 3 giorni e da casa.
- **Limiti.**
  - L'universo è run.json del 1/12: le sezioni trovate dopo (imbuto, W2-3) restano fuori.
  - Il robots dell'host istituzionale si legge su `https://<host IPA>/robots.txt` senza aprire la home: un ente che
    redirige la home altrove (per esempio un `.gov.it` scaduto) può avere un robots diverso.
  - Gli esiti del ricontrollo entrano nel Monitor solo con W2-2.

## Controprova residenziale, versione residential-countercheck-0.3 (2/12/2026, pacchetto W1-1; 0.2 dello stesso giorno, 0.1 del 22/11, campione confermato da Fabio 24/11)

Serve a separare i siti che respingono solo gli IP dei datacenter dai siti KO per chiunque. Codice:
`tools/residential/countercheck.py`; risultati in `lavoro/residential/countercheck-2026-11.sqlite`.

- **Fonti.** Si riprovano gli URL che il server non ha ottenuto e il cui esito può dipendere dall'origine:
  - `cross-pvl`: coppie ente→link PVL con WAF, CAPTCHA, rate limit, 5xx, connessione chiusa o rifiutata, timeout, DNS.
  - `pvl-level1`: KO del PVL livello 1 confermati in 3 giorni, con esito di rete o 5xx. `tls_invalid` è escluso,
    perché non dipende dall'origine.
  - `pvl-level1-access` (dal 24/11): accessi negati del PVL livello 1, cioè WAF, CAPTCHA, 401/403/429, pagina vuota
    ed errore dello strumento.
- **Origine.** IP residenziale di casa, tramite il tunnel comune del server (`/opt/residenziale`). Al massimo 3
  connessioni per progetto e almeno 5 s tra le richieste allo stesso host.
- **Campione.** 2 URL per host, scelti in modo deterministico (sha256 dell'id). Se almeno uno passa da casa, si
  provano tutti gli URL dell'host.
- **Client.** Bot dichiarato, poi la scala di client (Chromium headless, Chrome reale) se il bot è respinto per
  motivi che non sono di rete.
- **Verdetto.**
  - Respinto da casa: `blocked_everywhere`.
  - Accettato da casa: lo stesso URL si riprova subito dal server. Se il server è ancora respinto il verdetto è
    `datacenter_blocked`, accesso parziale con evidenza `access_scope`. Se ora il server passa, il verdetto è
    `recovered`, cioè il sito è stato sistemato nel frattempo.
- **Link malformati.** Se il link pubblicato nel PVL non è un URL valido (spazi, testo dopo l'indirizzo), il
  verdetto è `invalid_url`, distinto da `blocked_everywhere`: nessuno lo può aprire, ma non c'è un blocco (30/11).
- **Validità del tunnel.** Un errore del proxy SOCKS («connection to proxy closed») è un guasto del tunnel e non un
  verdetto sul sito (30/11: un secondo tunnel conteso sulla 1080 aveva prodotto 5.767 falsi KO il 25-26/11, rimessi
  in coda con tutti i KO della finestra 25/11 19:30 - 26/11 01:00 UTC). La controprova gira solo nella finestra
  notturna 00:00-07:00 (decisione di Fabio 30/11). Un fallimento conta solo se nello stesso momento il tunnel esce davvero su internet: 3
  prove su 2 siti noti. Una porta aperta non basta, perché una sessione morta la tiene aperta. Se il tunnel cade si
  aspetta fino a 20 minuti, poi l'URL si riprova. Se non torna, ci si ferma senza registrare nulla.
  Dalla 0.3 un errore del proxy non è mai un verdetto, nemmeno con il tunnel su (sotto, «Revisione 0.3»).

- **Periodo conteso rimesso in coda (pacchetto W1-1).** Dal 25/11 alla correzione del 30/11 (16:43 UTC) il tunnel era
  conteso da una seconda sessione e da altri lavori. Un «KO anche da casa» di quel periodo può quindi venire dal
  tunnel e non dal sito.
  - **Il comando.** `countercheck.py requeue-contested --criterion <criterio>` sposta nella tabella `results_requeued`
    le righe `blocked_everywhere` con `ts` fra 2026-11-25T00:00Z e 2026-11-30T16:43:59Z che rispondono al criterio.
    Nella tabella restano con motivo e ora e non si cancellano mai.
  - **Le cautele.** Prima fa una copia del DB (`countercheck-2026-11.pre-requeue-<UTC>.sqlite`). Non parte se la
    controprova gira (lock) né nella finestra 00-07. La prova a vuoto (`--dry-run`) legge soltanto e va a ogni ora.
  - **Criterio `server-network` (1/12 sera).** Esito dal server di rete o 5xx (`timeout`, `connection_closed`,
    `connect_error`, `network_other`, `network_disagreement`, `dns_error`, `http_5xx`), qualunque cosa abbia visto
    casa.
    - Perché: per questi esiti solo casa può dire se il sito è giù per tutti o respinge solo il datacenter, e in quel
      periodo casa non era affidabile.
    - Eseguito il 1/12 alle 22:50 UTC: 711 righe su 330 host, cioè 394 campioni su 299 host (fra cui i 9 host della
      Difesa) e 317 URL di escalation su 42 host.
  - **Criterio `home-network` (2/12, dalla verifica di W1-1).** Errore di rete visto **da casa** (`home_kind='network'`),
    qualunque sia l'esito dal server (WAF, 4xx, CAPTCHA, errore dello strumento).
    - Perché: è la stessa classe di guasto del tunnel, quasi sempre «Connection timed out after 15000 ms».
    - Esclusi i link scritti male, che nessuno può aprire («ttps://», «www.https://»; curl dice «Protocol … not
      supported» o «URL rejected»): 13 righe restano.
    - Al 2/12 sono 99 righe su 71 host, tutte del 25/11: 40 campioni e 57 escalation di `pvl-level1-access`, e 2
      campioni di `cross-pvl`. Le escalation riguardano host il cui campione era passato da casa.
    - Esecuzione: il 2/12 dopo le 07:00, prima della notte 2-3/12 (procedura in STATE).
  - **Dopo il requeue.** Gli host con un URL rimesso in coda e non ancora rifatto passano per primi nella notte
    successiva. Un'escalation rimessa in coda si rifà solo se il nuovo campione dell'host passa da casa. Altrimenti
    resta in `results_requeued` senza una riga nuova, e `status` la conta a parte.
  - Nessuna classificazione cambia.

### Revisione 0.2 (2/12/2026, pacchetto W1-1)

Nessun verdetto cambia significato. Cambiano le fonti, il modo di usare il tunnel e le prove registrate.

- **Slot del tunnel.** Ogni filo prende uno slot di `core/tunnel.py`: al massimo 3, solo tra le 00:00 e le 07:00
  Europe/Rome.
  - Il primo slot si aspetta fino a 10 minuti, con il segnale di priorità. Senza slot la controprova non parte (rc 2):
    il watchdog riprova alla mezz'ora successiva.
  - Alle 07:00 ogni filo si ferma da sé (`Slot.expired`), oltre che con `--until 07:00`.
  - Lock del run: `run` prende `countercheck.lock`, o lo trova già preso dal `flock` del watchdog che l'ha lanciato.
    Così due controprove dello stesso run non girano mai insieme, nemmeno se una è lanciata a mano.
- **Parametri** (OPS-05): `--run`, `--level1-run`, `--cross-run`, `--tls-diagnosis`, `--sources-dir`.
  - Con i valori predefiniti i file sono quelli della 0.1: `countercheck-2026-11.sqlite`, `2026-11-pvl`,
    `cross-pvl-2026-11`.
  - Un run diverso ha DB, lock e `health-<run>.json` propri.
- **Fonte `pvl-level1-tls-waf`.**
  - Contiene i `tls_invalid` del PVL L1 sugli host il cui certificato è quello predefinito di un WAF o di un proxy TLS:
    FortiWEB e Fortinet, WatchGuard «Fireware HTTPS Proxy», BIG-IP, Barracuda, Imperva.
  - L'emittente si legge dalla diagnosi TLS del 1/12 (`lavoro/tls-diagnosis-2026-12-01.csv`, `leaf_issuer`).
  - L'apparato può presentare quel certificato solo ad alcune origini, quindi l'errore può dipendere dall'IP.
  - Oggi sono 15 URL: acquistinretepa.it, con il certificato FortiWEB, e gli host WatchGuard.
  - Gli altri `tls_invalid` restano fuori, perché il certificato è lo stesso da ogni IP.
- **Fonti esterne.** Ogni `lavoro/residential/sources/<nome>.csv` è una fonte di nome `<nome>`. Ha un campione e
  un'escalation propri per host, e per le risposte HTTP del sito usa il client della prima misura (vedi «Correzioni
  della verifica» sotto).
  - Colonne: `url` e `server_outcome`. Sono facoltative `item_id`, `host`, `status` e `client`. Senza `item_id` vale lo
    sha256 dell'URL.
  - Il file si scrive come `<nome>.csv.part` e poi si rinomina. Così la controprova non legge mai un file a metà
    riscrittura.
  - Serve a W1-3 per la lista HTTP del PVL L1: per la correzione del critico, «confermato» solo dopo la controprova da
    casa.
  - Un file senza quelle colonne, o con il nome di una fonte interna, si salta con un avviso. La controprova non si
    ferma.
  - Una fonte grande allunga la controprova e ritarda il `.finished`, quindi anche cross-pvl-residential e i ripassi
    che lo aspettano.
- **Ordine.** Prima gli host con URL rimessi in coda e non ancora rifatti, poi come nella 0.1, con l'esito dal server
  più rapido per primo. `tls_invalid` sta fra il 5xx e la connessione chiusa.
- **Prove di ogni risposta** (OPS-15). Valgono per la risposta da casa e per la riprova dal server.
  - `home_body_sha256` e `server_body_sha256`: sha256 del corpo. Il corpo, con la traccia curl, è già nell'archivio
    (`checks.curl`), e l'indice delle prove (evidence-index) lo ritrova da questo sha256.
  - `*_trace_sha256` si riempie quando il client passa la traccia (`clients.normalize`, W1-2).
  - Per i gradini browser, che non hanno una traccia curl, si archivia il testo della pagina (`*_blob_sha256`,
    `store_blob`).
- **Origine per notte** (tabella `origin_snapshots`). Una riga per origine, notte (data Europe/Rome dell'avvio) e IP
  d'uscita. L'origine si scrive con un'etichetta neutra, `residential/line-<n>` (n = ordine della porta SOCKS), mai
  con il nome dello slot, che è il nome del titolare della linea.
  - Campi: ASN, titolare e paese (RIPEstat, interrogato dal server e mai via casa), `is_datacenter` = 0 per l'origine
    residenziale, inizio e fine.
  - L'IP di casa non si scrive, solo il suo sha256. L'IP resta, come nella 0.1, nella colonna locale `exit_ip`, che non
    si esporta.
  - Ogni risultato porta `snapshot_id`.
- **Screenshot di chiusura** (PROBING-METHOD §4 e P8).
  - Quando un caso si chiude come `blocked_everywhere` o `datacenter_blocked`, Chromium headless fotografa la pagina
    vista da casa (`citizen_view`).
  - Per `datacenter_blocked` fotografa anche la pagina vista dal server (`datacenter_view`): insieme documentano
    l'accesso parziale.
  - Formato: viewport 1280×800, solo la parte visibile, con una fascia in basso (URL, ora UTC, origine neutra,
    versione del metodo).
  - WebP qualità 60, scesa a 45, 30 e 20. Se non basta, l'immagine si riduce al 75% e poi al 50% della grandezza
    (colonna `scale`). Se è ancora oltre 80 KB non si salva e l'errore si registra.
  - sha256, byte e qualità vanno nella tabella `screenshots`; i file in `lavoro/residential/screenshots/<run>/`.
  - Se Chromium non apre la pagina, si fotografa una pagina d'errore della controprova con il codice di Chromium (es.
    `ERR_CONNECTION_TIMED_OUT`): la shell headless non ha una pagina d'errore propria.
  - Uno screenshot fallito non cambia mai il verdetto: l'errore si registra.
  - Volume (proposta): uno screenshot per host e verdetto (`--screenshots host`, predefinito), perché il campione e il
    verdetto sono per host. `--screenshots all` li fa per ogni caso, `none` per nessuno.
  - Quando: durante la controprova nessuno (`--screenshots none` nella riga del watchdog), poi dopo il `.finished` con
    il comando `screenshots` (vedi sotto). Le proposte sono nella scheda `decisions/residential-countercheck-2026-12-02.md`.
  - I casi chiusi prima della 0.2 si fotografano con il comando `screenshots`, uno per host e verdetto. Al 2/12 sono
    2.122 host `datacenter_blocked` (16.099 URL) e 1.153 host `blocked_everywhere` (2.354 URL), da fare dopo il
    `.finished`.
  - Prova dal server il 2/12: la pagina 403 «Forbidden by geolocation» di Seeweb pesa 17,9 KB; una sezione
    Amministrazione trasparente 43,0 KB.
- **Sorveglianza** (OPS-04: la notte del 30/11 era andata persa con il processo vivo).
  - `countercheck.py health` gira a ogni passaggio di `scripts/jobs_watchdog.sh`, ogni 30 minuti.
  - Scrive `lavoro/residential/health.json`: stato, PID, età del processo, ultimo esito, ultimi 20 allarmi.
  - Nella finestra 00-07, se il processo che tiene il lock del run è vivo da almeno 40 minuti e il DB non ha esiti
    degli ultimi 40 minuti, scrive l'allarme `stalled` e ferma il processo (TERM, poi KILL dopo 30 s). Il watchdog lo
    rilancia subito.
  - Fuori finestra non ferma mai nulla. Tocca solo l'albero del processo che tiene il lock del run.
- **Schema.**
  - Le colonne nuove e le tabelle `origin_snapshots` e `screenshots` le aggiunge solo un comando che tiene il lock del
    run (`run`, `screenshots`). Così un processo 0.1 ancora vivo, che scrive 19 valori in posizione, non le vede mai.
  - `status`, `report` e `health` aprono il DB in sola lettura.
- **Limiti.**
  - `results.method_version` dice quale versione ha misurato ogni riga. Nella notte 1-2/12 il processo partito alle
    00:00 è ancora la 0.1, con i rimessi in coda per primi; la 0.2 vale dal primo riavvio.
  - La pagina `report` mostra i verdetti ma non ancora gli screenshot.
  - Lo stato «confermato da casa» del PVL (`home_check`, pacchetto (b)) non legge ancora la fonte
    `pvl-level1-tls-waf`. Per il PVL un `tls_invalid` resta «confermato» finché W2-1 non la integra.

**Correzioni della verifica (2/12, prima di ogni misura della 0.2).** La versione resta 0.2, perché la 0.2 non ha
ancora misurato nulla: al 2/12 tutte le righe sono della 0.1.
- **Campione per gruppo di fonti.** Il campione e l'escalation sono per host e gruppo.
  - Le fonti interne (`cross-pvl`, `pvl-level1`, `pvl-level1-access`, `pvl-level1-tls-waf`) formano un gruppo, come
    nella 0.1. Il campione storico non cambia.
  - Ogni fonte esterna è un gruppo a sé.
  - Prima, sui 387 host presenti in entrambe, un 404 della lista di W1-3 poteva prendere il posto di un URL interno nel
    campione. Il 404 da casa non passa mai, quindi bloccava l'escalation. Dove invece il campione restava fatto di
    righe vecchie, gli URL esterni non venivano mai misurati.
- **Un solo client per le risposte HTTP delle liste esterne.** Vale la regola delle passate di conferma: lo stesso
  client e lo stesso UA della prima misura.
  - Per un URL esterno con esito `http_not_found`, `login_required`, o `http_4xx` con status diverso da 401/403/429,
    da casa si prova solo il client della prima misura. Per il PVL L1 è curl con UA da browser (`browser_ua`).
  - Se passa, anche la riprova dal server usa lo stesso client.
  - La colonna `client` (`bot`, `browser_ua` o `ladder`) lo cambia. Gli altri esiti salgono la scala come prima.
- **Link scritti male.** Anche «Protocol … not supported» di curl («ttps://», «www.https://») dà `invalid_url`, come
  «URL rejected».
  - Le righe della 0.1 con questo errore (173 su 157 host, tutte `pvl-level1-access`, 154 della notte 1-2/12) sono
    passate a `invalid_url` il 2/12 alle 06:46Z con `countercheck.py reclassify-malformed`, senza nuove richieste:
    l'errore da casa basta (decisione di Fabio del 1/12, link scritto male = violazione tipizzata).
  - Prima una copia del DB (`countercheck-2026-11.pre-reclassify-20261202T064612Z.sqlite`); le righe com'erano restano
    in `results_reclassified`. Il comando rifiuta la finestra 00-07 e il lock tenuto, ed è idempotente.
- **Host da fare.** Un host (per gruppo) il cui campione è stato respinto tutto da casa è chiuso, anche se ha URL mai
  misurati. Il conteggio «da fare» del log non li conta più (nella 0.1 erano compresi nei 7.879).
- **Ordine.** Prima le unità interne degli host rimessi in coda, poi le fonti interne, poi le esterne. A parità,
  l'esito dal server più rapido per primo.
- **Screenshot.** Nella riga del watchdog la controprova gira con `--screenshots none`.
  - Il motivo: ogni foto apre un Chromium e un errore di rete costa fino a 45 s. Il `.finished` blocca
    cross-pvl-residential, i ripassi, l'L5 dell'imbuto e AT-04.
  - Gli screenshot dei casi chiusi si fanno dopo con `countercheck.py screenshots`, e la fascia ne riporta l'ora.
  - `shot_backlog` legge il DB in una sola passata. Prima faceva un self-join di minuti su 25.000 righe.
- **Sorveglianza.** C'è un nuovo allarme `not_running`: nella finestra aperta da almeno 40 minuti, senza `.finished`,
  senza processo e senza esiti negli ultimi 40 minuti.
  - È il caso di una versione che muore all'avvio, o di un tunnel giù tutta la notte. Prima risultava solo `idle` e la
    notte si perdeva in silenzio.
  - Nessuna azione: la riga del job la rilancia quando il tunnel è su. `health.json` riporta anche se la porta del
    tunnel risponde.
- **`status`.** Mostra i rimessi in coda per motivo, poi i campioni e le escalation ancora da rifare. Conta a parte le
  escalation che non si rifanno perché il nuovo campione è stato respinto, e i casi chiusi ancora senza screenshot.
- **Limite noto: la riprova dal server usa sempre il bot** (fonti interne, come nella 0.1). Se da casa è passato solo
  un gradino browser, il confronto mescola l'origine e il client.
  - Al 2/12 le righe `datacenter_blocked` di questo tipo sono 2.841 su 464 host.
  - In 2.478 di queste ogni rifiuto, sia da casa sia dal server, è un errore TLS: catena incompleta, cioè un avviso
    per la decisione del 1/12, non un blocco dell'origine. Fra queste ci sono 125 sezioni AT di `cross-pvl`.
  - La proposta (riprova con lo stesso client e ricalcolo; la scheda la chiama residential-countercheck-0.3, numero ora usato dalla correzione degli errori del proxy: sarà la versione successiva) è nella scheda
    `decisions/residential-countercheck-2026-12-02.md` e attende Fabio.

### Revisione 0.3 (2/12/2026, notte 1-2/12, pacchetto W1-1)

I verdetti esistenti non cambiano significato. Cambia che cosa diventa un verdetto.

- **Che cosa è successo.** Nella notte 1-2/12 il processo 0.1 (23:00Z-06:00Z, 5.126 righe) ha registrato 1.864
  «connection to proxy closed» (e 3 `ERR_SOCKS_CONNECTION_FAILED` di Chromium) come `blocked_everywhere`. La regola
  del 1/12 diceva: errore del proxy con le prove del tunnel che passano = sito irraggiungibile anche da casa. Le prove
  (google, wikipedia, una risposta su tre basta) passavano, quindi nessun «tunnel non risponde» nel log.
- **Diagnosi.** Il tunnel funzionava: nella stessa notte casa ha ricevuto risposte HTTP vere (ora 01Z: 207 righe,
  tutte 500/503 o pagine WAF lette attraverso il tunnel). L'impennata dei KO segue l'ordine della coda (5xx, poi
  connessione chiusa, discordanze, `dns_error` per ultimi): nelle ore 04-05Z 1.540 righe su 1.541 erano `dns_error`.
  - Delle 1.864 righe, 1.810 hanno esito dal server `dns_error` (1.484 host). Su 40 di questi host presi a caso, 39
    non hanno indirizzo nemmeno dal server il 2/12 (NXDOMAIN o SERVFAIL). Dei 51 host con un altro esito dal server, 47
    non hanno indirizzo. 615 righe sono `invalid_url` per la pvl-L1-0.4 (host assente o inesistente).
  - Attraverso `ssh -D` (socks5h) un nome che casa non risolve, o una connessione TCP che casa non apre, chiude il canale
    senza risposta SOCKS: curl dice «connection to proxy closed». È indistinguibile da un guasto del tunnel.
  - Quindi gran parte di quei «KO» erano siti inesistenti, ma ricavati da un messaggio che non distingue il sito dal
    tunnel: non sono un verdetto.
- **Regola 0.3.** Un errore del proxy (curl rc 97 e i suoi messaggi, SOCKS, «Proxy CONNECT aborted», rc 7 verso la
  porta del proxy, Chromium `ERR_PROXY_*`, `ERR_SOCKS_*`, `ERR_TUNNEL_*`) non produce mai una riga in `results`.
  - Prova severa del tunnel: niente cache, devono rispondere tutti i siti di prova. Se fallisce, il tunnel è perso:
    attesa fino a 20 minuti, nuova prova, URL rifatto; se non torna, stop senza scrivere (rc 2).
  - Se passa: l'URL si rifà una volta. Se l'errore resta, l'URL va nella tabella `deferred` (motivo, errore, risposta DNS
    del server con `getent ahosts`, notti), senza verdetto.
  - Un host senza indirizzo nemmeno dal server resta fermo (nessun nuovo tentativo); così un URL rinviato in 3 notti
    diverse. Gli altri si riprovano alla sessione successiva. Che cosa diventano i fermi lo decide Fabio.
- **Freno.** Sugli ultimi 50 URL della sessione, se gli errori di rete da casa superano il 60% (rinvii per errore del
  proxy compresi, esclusi quelli di host senza indirizzo dal server e gli `invalid_url`), la sessione si ferma per 10
  minuti, scrive l'allarme `brake` in `lavoro/residential/health.json` (finestra, conteggio, primo e ultimo `ts`) e
  riparte solo dopo una prova severa. Al terzo freno della sessione si ferma (rc 2) e il watchdog la rilancia.
  - Il freno può scattare anche su host morti per tutti, raggruppati dall'ordine della coda: costa una pausa, non un
    falso verdetto.
- **PVL livello 1 con la pvl-L1-0.4.** Le fonti `pvl-level1*` leggono `level1-reclass.csv` (W1-3) quando c'è: un link
  `invalid_url` non è candidato, uno che solo il browser apre si richiede nella forma del browser (`fetch_url`).
  - Le 1.600 righe `invalid_url` della notte di `pvl-level1-access` sono coerenti con la 0.4. Non lo erano 134 righe
    (110 host): link con spazi che curl rifiutava («URL rejected») e che la 0.4 rimisura nella forma del browser.
- **Requeue del 2/12 (08:41 CET, fuori dalla finestra, nessun processo della controprova vivo).** Con
  `requeue-contested`, nuovi criteri e periodo `--since/--before`:
  - `home-proxy`, notte 2026-12-01T23:00Z - 2026-12-02T06:00Z: 1.867 righe su 1.528 host; e 2 righe del 24/11
    (Chromium `ERR_SOCKS_CONNECTION_FAILED`).
  - Non tutte le righe di rete di quelle ore: le altre 708 (496 host) sono soprattutto timeout verso host che
    falliscono anche dal server, e 369 di esse rifanno con lo stesso esito righe del periodo conteso.
  - `browser-form`: le 134 righe sopra.
  - Copie `countercheck-2026-11.pre-requeue-20261202T074158Z*.sqlite` e `…T074159Z.sqlite`. La copia prima del primo
    requeue era stata sovrascritta dal secondo, partito nello stesso secondo. È ricostruita da quella copia più le
    righe di `results_requeued` (`…-rebuilt-before-home-proxy-night.sqlite`, 30.072 righe). Il nome della copia ora non
    si ripete mai.

## Ritmo e tunnel condivisi fra processi, versione ops-pace-0.4 (2/12/2026, regola g1 di D8; 0.3 del 2/12, adozione degli slot da parte della controprova; 0.2 e 0.1 del 1/12)

Serve a rispettare le regole di cortesia anche quando più lavori del progetto girano insieme: il 1/12 la rimisura di
trasparenza-pa.net e il pilota FOIA colpivano lo stesso IP da due processi, ciascuno col suo ritmo. Nessuna
classificazione cambia. Codice: `visibilita_pa/core/pacing.py`, `visibilita_pa/core/tunnel.py`,
`tools/ops/blacklist_check.py` (pacchetto W1-0 di `docs/MEASUREMENT-GOAL-2026-12.md`).

- **Ritmo per IP fra processi.** La regola resta quella della 1.2.1: una richiesta alla volta per IP di destinazione
  (rete /64 in IPv6) e almeno 5 s fra la fine di una richiesta e l'inizio della successiva, qualunque sia l'origine.
  Ora vale per tutti i processi che usano il Pacer del progetto (`core.pacing.Pacer`), non solo dentro ciascuno: chi
  distanzia le richieste da sé resta fuori (vedi i limiti).
  - Il turno sta in `lavoro/pacing/pacing.sqlite`: per ogni IP, il primo istante utile e il turno in corso, presi in
    `BEGIN IMMEDIATE`.
  - Un turno tenuto da un processo morto, o da più di 300 s, si riprende. Un 429/509 ferma quell'IP per tutti i
    processi.
  - Se il DB non è disponibile il processo ripiega sul ritmo interno, lo scrive nel log e riprova il DB dopo 10 minuti.
    Dalla 0.2 il ripiego si registra nel DB (tabella `fallback`: processo, lavoro, inizio, fine, turni, errore) quando
    il DB torna o all'uscita del processo, e `pacing status` lo mostra con proprietario e modo dei file del DB.
  - Prova: 2 processi, 20 richieste allo stesso IP finto, intervallo minimo misurato 5,000 s
    (`tests/test_pacing.py`, con `VPA_SLOW_TESTS=1`).
- **Budget.** Ogni richiesta si registra per giorno UTC, IP e lavoro (tabella `budget`). Un lavoro può fissare un
  tetto giornaliero per IP, che vale per tutti i lavori insieme (`VPA_PACING_DAILY_BUDGET`): oltre il tetto la
  richiesta non parte e il rifiuto si registra. Oggi nessun tetto è impostato; il registro mostra quanto pesa ogni
  lavoro su ogni IP (`python -m visibilita_pa.core.pacing status`). Il lavoro è lo script col sottocomando; dalla 0.2
  un nome di file o un URL non conta come sottocomando (prima un lavoro per file, es. «archive_norm dlgs36-art111.html»).
- **Tunnel di casa: slot.** Al massimo 3 connessioni per tutto il progetto, solo tra le 00:00 e le 07:00
  Europe/Rome.
  - Ogni connessione è uno slot (`lavoro/residential/tunnel-slot-{1,2,3}.lock`), liberato anche se il processo
    muore. Fuori finestra non si ottiene uno slot.
  - Uno slot preso prima delle 07:00 non scade da solo. Dalla 0.2 chi lo tiene guarda `Slot.expired()` e
    `Slot.should_yield()` prima di ogni connessione via casa: dalle 07:00 sono veri e il lavoro libera lo slot.
    `python -m visibilita_pa.core.tunnel pids` dà i PID di chi tiene uno slot, per fermarlo da fuori.
  - I lavori che non usano ancora gli slot (controprova, cross-pvl-residential, ripassi indicepa, L5 dell'imbuto;
    dalla 0.2 anche `map … --ladder` e `tools/residential/run_cases_tunnel.py`) si riconoscono dalla riga di comando
    e contano le connessioni che tengono al massimo (L5, scala di map e run_cases_tunnel: 3, cioè il tunnel pieno).
  - L'L5 dell'imbuto somma a sua volta gli slot occupati ai suoi processi e, dalla 0.2, i lavori legacy che non
    conosce (`map … --ladder`, run_cases_tunnel), di qualunque utente; se non si leggono, considera il tunnel pieno.
  - Stato: `python -m visibilita_pa.core.tunnel status`.
- **Adozione da parte della controprova (ops-pace-0.3, 2/12, pacchetto W1-1).** La controprova prende uno slot per
  filo.
  - Chi tiene uno slot conta per gli slot che tiene. Lui e i suoi lanciatori (`bash -c`, `flock`, `nice` del watchdog)
    non contano più come lavori legacy.
  - Anche i lanciatori del processo che chiede lo slot non contano contro di lui.
  - La voce «countercheck.py run» resta in `LEGACY_JOBS` per un processo 0.1 ancora vivo e senza slot, che continua a
    contare 3 connessioni.
  - Ritmo, budget e verifica della lista nera non cambiano. Le costanti di `pacing.py` e `blacklist_check.py` passano a
    ops-pace-0.3 solo per allineare la famiglia.
  - I ripassi indicepa (`confirm_sites.py`, `validate_control.py`) non usavano ancora gli slot: i loro file erano di
    un altro lavoro in corso. Li hanno adottati il 2/12 sera, con cross-pvl-residential (regola g1, sotto).

- **Regola g1 per i lavori via casa (ops-pace-0.4, 2/12, decisione di Fabio su D8, proposta A).** Vale per i lavori
  via casa oltre la controprova (scheda `decisions/pending-2026-12/d08-runs-and-night-work.md`, punto g).
  - **Dopo la controprova.** Uno slot si ottiene solo se esiste `lavoro/residential/countercheck-2026-11.finished`.
  - **Uno slot per lavoro**, sempre entro le 3 connessioni in tutto e la finestra 00-07 Europe/Rome.
  - **Tetto comune di 2.800 URL via casa per notte**, per tutti i lavori insieme. Il registro della notte è
    `lavoro/residential/night-budget/<data>.json` (data Europe/Rome della finestra: URL per lavoro e richieste
    rifiutate). Chi tiene uno slot chiede ogni URL al tetto prima di mandarlo (`Slot.consume`): a tetto raggiunto la
    richiesta non parte, lo slot si lascia (`should_yield`) e non se ne danno altri fino alla notte dopo. La decisione
    si prende sotto un lock, quindi due lavori insieme non superano il tetto.
  - **Unità.** Scala di map (`--ladder`, W1-2 e build AT): un URL per scala, cioè per sezione rifatta da casa.
    `blacklist_check`: un URL per host. L5 dell'imbuto: ogni richiesta distanziata dal Pacer, cioè ogni pagina
    aperta da casa; un ente parte solo se il tetto ha ancora almeno 20 URL, quindi l'ultimo ente della notte può
    superarlo di poco.
  - **La controprova** (approvata il 24/11) non aspetta se stessa e tiene i suoi 3 fili. Ogni suo URL via casa si
    registra nel tetto ma non viene rifiutato: la notte in cui finisce, gli altri lavori hanno solo il residuo.
  - **L5 dell'imbuto** (`discovery residential`) prende uno slot e gira con un filo, prima fino a 3.
  - **cross-pvl-residential e ripassi indicepa (2/12 sera).** Prendono anche loro uno slot (lavori
    `cross-pvl-residential` e `indicepa-recheck`) e prima di ogni URL via casa chiedono `Slot.admit_url()`: finestra
    aperta, tetto non raggiunto, nessun lavoro più importante in attesa a tunnel pieno, poi un URL registrato nel tetto.
    - Unità: cross-pvl-residential un URL per coppia (la scala su quell'URL); il robots.txt chiesto da casa per la
      sezione aggiunta si registra dopo, senza rifiuto. Ripassi indicepa: un URL per sito (curl con i redirect). Le
      prove del tunnel (`tunnel_ok`, richieste a google.com e wikipedia.org) non contano, come altrove.
    - Se manca lo slot, se la finestra chiude, se il tetto è raggiunto o se il lavoro deve cedere il posto: rc 2, la
      coppia o il sito non mandati restano con l'esito di prima, il watchdog non scrive il `.finished` e il passo dopo
      riprende da lì. Gli esiti e la classificazione non cambiano.
    - Il crawl dal server di `confirm_sites.py` e `validate_control.py` (senza opzioni via casa) non prende slot.
    - **Ripasso dei 1.061 rc97** (`confirm_sites.py --recheck-rc97`; `validate_control.py --recheck-rc97` per i 32
      `control_check`): una sola riprova da casa delle righe `error curl_rc97` del ripasso del 26/11 (fonte
      `*_residential2`, tunnel conteso, OPS-14), con gli stessi controlli di `--recheck-home-errors`. Il tunnel si
      verifica prima di registrare ogni errore. Fonte nuova `confirm_crawl_residential3` / `site_crawl_residential3`,
      così le righe rifatte non si ripescano. Prima di scrivere, copia del DB in
      `lavoro/indicepa-expand/expand.before-recheck-rc97.sqlite`. L'export dell'estensione legge
      `confirm_crawl_residential3` per prima: sui dati di oggi non cambia nulla, perché righe così non ce ne sono.
    - Restano in `LEGACY_JOBS` le righe di comando di prima, solo per un processo avviato prima del cambiamento e
      senza slot. L'L5 dell'imbuto (`discovery.TUNNEL_JOBS`, file di (a)) li conta ancora anche con `pgrep`, oltre
      allo slot: è un doppio conteggio dal lato sicuro, come per la controprova.
  - **Limiti dichiarati.** Fino al 2/12 sera cross-pvl-residential e i ripassi indicepa non registravano i loro URL
    (nessuno dei due ha girato via casa da quando c'è la regola g1). I due processi del ricontrollo W1-2 avviati il
    2/12 alle 07:56Z hanno caricato la ops-pace-0.3 e adottano la regola solo al riavvio. Fino ad allora possono
    prendere uno slot della scala di notte, se nessuno più importante aspetta.
- **Priorità** fra chi aspetta uno slot (ops-pace-0.4, ordine di D8): controprova > cross-pvl-residential > ripassi
  indicepa (rc97) > AT-04 da casa > L5 dell'imbuto > seconda origine di D7 > `blacklist_check` > scala di map
  (`--ladder` e coda da casa del recheck, W1-2) > L5 FOIA.
  - Fabio ha dato l'ordine controprova, rc97, AT-04, L5 dell'imbuto, seconda origine di D7, W1-2, L5 FOIA.
    cross-pvl-residential non è nominato: resta subito dopo la controprova perché ne è la coda approvata il 24/11.
    `blacklist_check` fa poche richieste e resta prima della scala di map, come nella 0.3.
  - Nella 0.3 l'ordine era: controprova > cross-pvl-residential > ripassi indicepa > L5 dell'imbuto > AT-04 da casa >
    `blacklist_check` > scala di map > L5 FOIA, e la posizione di L5 FOIA era una proposta.
  - Un lavoro meno importante non prende uno slot mentre uno più importante aspetta. Chi tiene uno slot lo vede
    (`should_yield`) e lo lascia alla prima pausa. Nessuna interruzione forzata.
- **Verifica della lista nera** (`tools/ops/blacklist_check.py`, prima di ogni giro).
  - Campione fisso dalla controprova: 12 host «recuperati» (respinti dal server a novembre, poi di nuovo accettati
    dal server), 8 host bloccati ai datacenter e 2 siti di controllo. Solo pagine, mai documenti. Scelta per sha256
    dell'host, uguale da una verifica all'altra.
  - Una richiesta per host dal server, con il client delle misure (bot dichiarato). Da casa solo gli host respinti
    dal server, con uno slot e in finestra; altrimenti la parte da casa si salta e si scrive perché. Dalla 0.2 la
    finestra e la priorità si guardano prima di ogni richiesta da casa: alle 07:00 (`window_closed`), se un lavoro
    più importante aspetta (`yielded`) o se il tunnel cade (`tunnel_lost`) la parte da casa si ferma, lo slot si
    libera e il motivo si scrive con il numero di host misurati da casa.
  - Allarme (uscita 1) se un host recuperato è di nuovo respinto dal server ma passa da casa, cioè un blocco nuovo
    dell'IP del server, oppure se senza la parte da casa almeno metà dei recuperati è respinta. Il giro aspetta la
    verifica a mano. Controlli falliti: la verifica non dice nulla (uscita 2).
  - Esito in `lavoro/blacklist/check-<UTC>.json` e `latest.json`, con i cambi rispetto alla verifica precedente.
    L'IP di casa non si scrive.
- **Limiti.**
  - I lavori legacy che partono da soli non chiedono lo slot finché non lo adottano. Dalla 0.3 la controprova lo
    chiede; i ripassi indicepa avviati dal watchdog no.
  - L'L5 dell'imbuto non prende slot: per gli altri lavori conta sempre 3 connessioni, anche se ne usa meno.
  - I processi avviati prima di questo cambiamento (run `full-2026-12`) tengono il ritmo solo al loro interno fino
    al riavvio.
  - Il ritmo condiviso vale solo per chi usa il Pacer. Distanziano le richieste da sé, solo dentro il processo e per
    host: i ripassi indicepa avviati dal watchdog (`confirm_sites.py`, `validate_control.py`: 5 s con `time.sleep`),
    `tools/legacy_govit.py` e le connessioni openssl del completamento AIA (`core/tls_aia.py`). Il passaggio al Pacer
    di confirm_sites e validate_control è di W1-1.
  - Eccezione dichiarata alla regola «DB in WAL solo come mxmap.it»: `lavoro/pacing/pacing.sqlite` lo scrive ogni
    utente che usa il Pacer, anche ubuntu (i lavori col Chrome condiviso girano solo come ubuntu). Il DB è 664,
    SQLite crea `-wal` e `-shm` con lo stesso modo e le ACL predefinite della cartella danno lettura e scrittura a
    mxmap.it e a ubuntu. Se i permessi si guastano il Pacer ripiega in memoria, e dalla 0.2 il ripiego resta
    registrato.
  - Alle 07:00 `scripts/residential_night_stop.sh` (file dell'imbuto) ferma solo i lavori legacy. Chi tiene uno slot
    si ferma da sé con `Slot.expired()`; perché lo fermi anche lo script servono i PID di `tunnel pids`.
  - La verifica della lista nera la lancia oggi solo `scripts/foia_run.sh` (dal server, `--home skip`, non parte con
    l'uscita 1). Il runner dell'imbuto e gli altri giri non la lanciano ancora: chi avvia un giro la lancia a mano
    come mxmap.it e non parte con l'uscita 1.

## Articolazioni di enti IPA, versione office-aggregation-0.4 (1/12/2026, decisioni di Fabio; 0.3, 0.2 e 0.1 sotto)

**0.4 — enti autonomi nel perimetro, elenco MiC verificato, reparti assegnati** (risposte di Fabio del 1/12).
- **Perimetro.** Gli enti autonomi non presenti in IndicePA entrano nel perimetro del Monitor: corpi, Forze armate,
  istituti MiC e uffici con sito e AT propri.
  - Al 1/12 sono 125 enti, con 535 articolazioni e 126.659 CIG. Ognuno ha una pagina propria con CIG, violazioni e
    AT; le sue articolazioni si sommano all'ente autonomo.
  - L'etichetta «ente autonomo non presente in IndicePA» apre un riquadro accessibile (dialog con aria-modal, Esc,
    fuoco intrappolato) che spiega il problema, la regola, le fonti e il perché. Lo stesso riquadro si apre da una
    nota nella panoramica e in questa pagina.
  - Per l'AT, il «sito» dell'ente autonomo è l'host della prova dell'autonomia (`source`). Le sezioni delle
    articolazioni su quel dominio contano per l'ente.
- **Ministero della cultura, verificato il 1/12/2026.** Fonti: testo vigente del DPCM 15 marzo 2024, n. 57, art. 24
  su Normattiva (in vigore dal 18/5/2024, nessuna modifica all'art. 24) e la pagina MiC «Istituti dotati di
  autonomia speciale».
  - Sono autonomi tutti gli uffici dell'art. 24: c.2 lett. a) e b) (19 uffici) e c.3 lett. a) e b) (67 musei,
    parchi e luoghi). Ogni riga cita comma, lettera e numero.
  - In più c'è l'Istituto centrale per la gestione dei rischi, presente solo nella pagina MiC: va verificato il
    decreto ministeriale (art. 24 c.4).
  - Il Museo nazionale del Bargello è un'articolazione della «Galleria dell'Accademia di Firenze e i Musei del
    Bargello» (c.3 lett. a) n. 5).
- **Reparti incerti, verificati il 1/12/2026:**
  - il 41° Stormo e Aviazione antisommergibile va all'**Aeronautica**: dipende dal Comando Forze Mobilità e
    Supporto (aeronautica.difesa.it) e IPA lo chiama «dell'Aeronautica Militare»;
  - i DEPOMUNI di Santo Stefano e del Poggio e la Stazione VLF NATO di Tavolara vanno alla **Marina**: sono aree
    organizzative omogenee della Marina su difesa.it;
  - Reggimento di manovra interforze e Scuola telecomunicazioni delle Forze armate restano al Ministero della
    Difesa, con la base «interforze».

**0.3 — corpi, Forze armate e uffici con sito proprio** (decisione di Fabio del 1/12 sera).
- **Corpi.** Un solo ente autonomo per corpo, e le unità si sommano al corpo, non al ministero.
  - Guardia costiera: CF 80417530583, Comando generale del Corpo delle capitanerie di porto, collegato a `m_inf`,
    98 unità.
  - Vigili del fuoco: CF 80219290584, Dipartimento dei Vigili del fuoco, collegato a `m_it`, 29 unità.
  - Nessuno dei due corpi è in IPA, quindi il CF è quello dell'ufficio di vertice in SFE.
- **Forze armate.** Esercito (97175430582), Marina (97447760584) e Aeronautica (97981460583) sono enti autonomi
  separati dal Ministero della Difesa.
  - **CF.** È quello dell'Ufficio generale del Centro di responsabilità amministrativa di ciascuna forza in SFE.
  - **Base.** Sito e sezione AT propri (`esercito.difesa.it`, `marina.difesa.it`, `aeronautica.difesa.it`) e un
    centro di responsabilità amministrativa proprio.
  - **Reparti.**
    - Si classificano risalendo l'albero delle unità organizzative IPA (`Codice_uni_uo_padre`, solo codici e
      denominazioni): «Stato Maggiore dell'Esercito» e «Ufficio Generale CRA - Aeronautica Militare».
    - Gli altri per denominazione (Marina: «Marina», `MARI…`, «Nave», «Navale», «Arsenale»…).
    - Esito: Esercito 228, Marina 96, Aeronautica 79.
    - Restano al Ministero gli uffici interforze e centrali (Stato maggiore della Difesa, Segretariato generale,
      giustizia militare, contingenti all'estero…). L'Agenzia Industrie Difesa resta autonoma.
    - L'Arma dei Carabinieri resta `cc`.
- **Uffici con sezione AT su un dominio proprio** (regola di Fabio: «proprio sito con sezione AT», anche senza
  autonomia giuridica documentata).
  - 28 CF: archivi di Stato, SABAP Venezia, direzioni regionali e segretariati MiC, uffici scolastici, Tribunale di
    Cuneo, Motorizzazione di Verona, Protezione civile, Consiglio di presidenza della giustizia tributaria…
  - Sono esclusi i casi con la sola prova di una coppia PVL dubbia, cioè una sezione su un dominio di un altro ente
    (`anticorruzione.it`, `prefettura.interno.gov.it`…) o su piattaforme generiche (`trasparenza-pa.net`,
    `trasparenzapa.it`). L'elenco degli esclusi è nella decisione.
- **Tecnica.** Le unità di un ente autonomo sono righe `aggregate`/`office` con `parent_cf` = ente autonomo; queste
  righe prevalgono su SFE. Nella scheda dell'ente IPA l'ente autonomo collegato mostra i CIG con le sue
  articolazioni, senza sommarli.

**0.2 — l'autonomia prevale su SFE e IPA** (seconda decisione di Fabio del 1/12). Un ufficio con autonomia
propria, cioè con un sito istituzionale proprio e quindi una sezione AT propria, oppure che per legge dovrebbe
averla anche se manca, è un **ente a sé** qualunque cosa dicano SFE o IPA.
- **Come si registra.** Riga di `visibilita_pa/registry/office_overrides.csv` con `autonomy = autonomous`
  (`action = separate`), l'ente IPA collegato (`parent_*`), il corpo o la rete (`group`), la base (`basis`: norma
  o sezione AT propria) e la fonte (`source`: `legal_basis`, `at_map: <URL>` dalla mappa AT o dalle coppie PVL,
  `manual_check <data>: <URL>`). Prevale anche su SFE.
- **Criterio prudente.** Si marca autonomo solo con una base: personalità giuridica o autonomia speciale per legge,
  oppure un corpo con sito e AT propri su un dominio suo. Una sezione AT sul dominio dell'ente (sottodominio o
  pagina, es. `esercito.difesa.it`, `prefettura.interno.gov.it`, `trasparenza.cultura.gov.it`) è la sezione
  dell'ente, non prova di autonomia. Gli uffici con sezione AT su un dominio proprio ma senza autonomia giuridica
  documentata (archivi di Stato, soprintendenze, uffici scolastici, tribunali…) restano articolazioni e sono nella
  lista dei casi incerti della decisione.
- **Al 1/12:** 182 CF autonomi:
  - 99 uffici della Guardia costiera (`guardiacostiera.gov.it`);
  - 30 del Corpo nazionale dei vigili del fuoco (`vigilfuoco.it`, `trasparenza.vigilfuoco.it`);
  - 47 musei, parchi e istituti centrali del Ministero della cultura dotati di autonomia speciale (elenco da
    verificare sul testo vigente del DPCM 57/2024);
  - l'Agenzia Industrie Difesa (d.lgs. 300/1999 art. 22);
  - 4 commissari straordinari della Presidenza del Consiglio con sito proprio;
  - PromoFirenze (azienda speciale della CCIAA di Firenze, con AT propria).
- **Effetto.** L'ente autonomo tiene CIG e AT propri e non si somma. Nella scheda dell'ente compare come «ente
  autonomo collegato», con un link se ha una pagina, senza essere contato. Fuori da IPA, in indicepa-expand torna
  alla classificazione normale (metodo indicepa-expand-extension-0.3).

**0.1** (prima versione, ancora valida per le articolazioni):


Molte stazioni appaltanti ANAC/AUSA hanno un codice fiscale proprio ma sono **uffici di un ente già in IndicePA**:
reparti di Esercito, Marina e Aeronautica (Ministero della Difesa), comandi dei Carabinieri, Questure e reparti
della Polizia di Stato, Prefetture e comandi dei Vigili del fuoco (Ministero dell'Interno), uffici giudiziari,
soprintendenze, capitanerie… Decisione e motivazione: `decisions/office-aggregation-2026-12-01.md`.

- **Regola.** Il CF di un'articolazione si **aggrega all'ente IPA di appartenenza** e non è mai un ente a sé: né
  nel Monitor né in indicepa-expand.
- **Fonte primaria** (`match = ipa_sfe`): dataset IndicePA «Unità organizzative che ricevono fatture
  elettroniche» (SFE, `indicepa.gov.it/ipa-dati`, risorsa `57bd2be0-…`, scaricato il 1/12/2026 in
  `lavoro/ipa/sfe-2026-12-01/` con SHA256SUMS). Ogni UO ha il CF usato per la fatturazione (`Codice_fiscale_sfe`)
  e l'ente IPA (`Codice_IPA`, `Codice_fiscale_ente`): se i due CF sono diversi, il primo è un'articolazione del
  secondo. Un CF che SFE attribuisce a più enti è ambiguo e non si aggrega (0 casi al 1/12).
- **Eccezioni** (`match = override`): solo per CF che SFE non conosce, elenco rivisto a mano
  `visibilita_pa/registry/office_overrides.csv`, una riga per CF con il motivo. `aggregate` aggrega, `separate`
  registra un candidato esaminato e respinto (società in house, corpi di vigili del fuoco volontari, CF non validi,
  appartenenza non determinabile). Una ricerca per nome serve solo a proporre i candidati.
- **Mai aggregato** un CF che è esso stesso un ente del dump IPA «enti» (quello del perimetro).
- **Codice.** `visibilita_pa/registry/ipa_offices.py`; mappa `tools/build_office_map.py` →
  `lavoro/ipa/office-map-2026-12-01.csv` (+ `.json` con sha256 degli ingressi e copertura).
- **Monitor** (`tools/make_real_data.py`), solo per enti del perimetro IPA:
  - CIG e stati PVL (livello 0 e livello 1) delle articolazioni si sommano all'ente; la scheda dell'ente ha
    l'elenco delle articolazioni con CIG, C1-bis, C1, link irraggiungibili e sezioni AT di ciascuna;
  - AT: la sezione dell'ente conta una volta. Le sezioni trovate dai link PVL delle articolazioni si attaccano
    all'ente come risorse (stesso URL = una sola risorsa): **contano** per lo stato dell'ente se stanno sul dominio
    del suo sito istituzionale (`office_scope = parent_site`, es. `prefettura.interno.gov.it` per il Ministero
    dell'Interno); su un altro dominio (`office_scope = elsewhere`) restano nella scheda ma non decidono;
  - i totali «fuori perimetro» scendono di conseguenza.
- **Copertura al 1/12/2026** (stazioni appaltanti fuori dal perimetro IPA con CIG nel livello 0 PVL: 3.188 CF,
  368.378 CIG). Con la 0.2:

  | fonte | CF | CIG |
  |---|---:|---:|
  | SFE | 1.621 | 199.471 |
  | eccezioni | 68 | 1.061 |
  | enti autonomi | 133 | 41.072 |
  | non risolti | 1.366 | 126.774 |

  Con la 0.1 erano SFE 1.747 / 240.418 ed eccezioni 75 / 1.186. Contando anche i CF assenti dal file del
  perimetro, nel Monitor entrano 1.899 articolazioni di 67 enti, per 211.845 CIG.
- **Limiti.** Un ufficio che non riceve fatture elettroniche con il suo CF e non è tra le eccezioni resta ente a
  sé. SFE dice a quale ente un ufficio fattura, non la sua natura giuridica: alcuni casi da rivedere (commissari
  delegati presso le Regioni, Agenzia Industrie Difesa, musei autonomi del Ministero della Cultura) sono elencati
  nella decisione.

## Estensione di IndicePA, versione indicepa-expand-extension-0.5.2 (2/12/2026, proposta; 0.5.1, 0.5 e 0.4 sotto)

**0.5.2 — esclusioni tolte e casi particolari** (Fabio, 2/12: «dobbiamo solo creare cose utili, non cose inutili»;
`decisions/indicepa-expand-pruning-2026-12-01.md`, sezione «Versione 0.5.2»). Run `indicepa-expand-extension-2026-12r2`,
che sostituisce `indicepa-expand-extension-2026-12r1` senza riscriverlo; righe che cambiano in
`changes-from-2026-12r1.csv`. Incluse 967 → 966.
- **Nessuna riga tolta o mascherata.** Il nome di 01467250245 torna quello della fonte (via `WITHHELD_NAMES`).
  Persone fisiche (CF di 16 caratteri) e imprese individuali (natura «imprese individuali») non escono più dai file:
  sono non incluse con i motivi nuovi `natural_person` e `individual_enterprise` (precedenza 0, il motivo del
  criterio resta in `other_reasons`) e restano fuori dal conteggio delle organizzazioni (`summary.organisations`;
  `summary.not_organisations` per motivo). Le colonne copiate dalle fonti (`cf`, `name`, `category_source`, `region`,
  `website`, `at_section_url`, `ausa_code`) si pubblicano come sono; il Redactor vale solo per le colonne derivate.
- **Un ente autonomo per ufficio scolastico regionale** (d.lgs. 300/1999 art. 75 c.3: «autonomi centri di
  responsabilità amministrativa»). Teste: 18 righe `separate` in `office_overrides.csv`, CF = quello della UO SFE
  «RicezioneFattureContabilitaGenerale-<regione>» di `m_pi`; l'USR è incluso (regola `school_regional_office`).
  Ambiti territoriali, ex provveditorati, USP e CSA sono `office_of_autonomous_entity` del loro USR, scelto da SFE
  («Ambito Territoriale di <provincia>»: provincia AUSA, nome, host del sito o della sezione AT) o dalla regione AUSA,
  anche con una sezione AT su un dominio proprio (prima Foggia, Brindisi, Bari e Vercelli erano enti a sé).
- **Enti con personalità giuridica per legge** che SFE mette sotto un ministero (regola `legal_person_by_law`): ente
  autonomo collegato al ministero e incluso. Fondo edifici di culto (L. 222/1985 artt. 55-56, unità a sé nell'elenco
  ISTAT S13) e Fondo di assistenza per il personale della Polizia di Stato (d.P.R. 244/2010 art. 1); il codice
  controlla a ogni esecuzione le frasi della norma congelata e la riga S13.
- **Fonti nuove** in `lavoro/release/2026-12/inputs-r2/` (SHA256SUMS e SOURCES.md propri): la cartella della 0.5.1
  resta identica, così il run 0.5.1 si riproduce ancora dal suo commit.


**0.5.1 — correzioni delle verifiche indipendenti del run 0.5** (dati, riproduzione, pagina; decisione
`decisions/indicepa-expand-pruning-2026-12-01.md`, sezione «Correzioni 0.5.1»). Run `indicepa-expand-extension-2026-12r1`,
che sostituisce `indicepa-expand-extension-2026-12` senza riscriverlo (il run 0.5 resta pubblicato e immutabile);
le righe che cambiano rispetto al run 0.5 sono in `changes-from-2026-12.csv`. Incluse 982 → 967.
- **Scuole.** Annesse a un convitto anche quando la sede MIM è «convitto nazionale» o i plessi sono «annesso a
  convitto»; riconosciute anche dal sito (host o etichetta uguali a quelli di una scuola MIM o di un ente IPA L33,
  piattaforme escluse) e dalle abbreviazioni `ISTIT.TEC`, `ISTIT.PROF`, `IPSSS`, `S.S.S.`; `AZIENDA` esclude solo a
  parola intera; numero romano in fondo ai nomi MIM delle direzioni didattiche («NOCERA INFERIORE IV»); tra i codici
  MIM del sito vale prima quello il cui ente IPA ha lo stesso sito.
- **Uffici scolastici.** «Ambito territoriale» anche senza preposizione (non «ottimale», «sociale», «integrato»);
  padre da SFE (la UO «Ambito Territoriale di …» di `m_pi` fattura con il CF dell'ufficio regionale autonomo), poi dalla
  sezione AT identica, poi dall'ufficio regionale della stessa regione; tolta la convenzione del «CF più basso».
  Lo stesso criterio SFE corregge 4 righe riviste a mano (Asti, Cuneo, Torino, Modena) in `office_overrides.csv`.
  Nomi canonici degli enti autonomi in `office_overrides.csv` (non più la descrizione di una UO SFE).
- **Già in IndicePA dopo l'11/11.** Regola `ipa_registered_after_reconcile` (`pruning/reconcile.py`): CF che nel
  dump IPA del 1/12 è già un ente → `already_in_ipa`, legame `same_entity` (9 righe, 7 erano incluse).
- **Fonti.** Fonti con più file (anagrafi MIM, CIG ANAC) con elenco esplicito di nome, URL, data e sha256 in
  `pruning/sources.py`, errore se un file manca o ce n'è uno in più, elenco pubblicato nel manifest; `SHA256SUMS` e
  `SOURCES.md` scritti da `python -m pruning.sources --write` e controllati con `--check`; id `ipa_ou_20261201`
  per le UO lette dalle regole sugli uffici statali (prima citate con il file di un'altra fonte con lo stesso id) e
  export che si ferma se un id indica due file; sha256 di `office_map` ed `entity_status` dal file passato;
  `laws.csv` con gli sha256 reali; registrate le fonti congelate senza URL (L. 121/1981, DM MEF 55/2013, TUSP art.
  1, DM MISE 16/2/2018, L. 197/2022, d.lgs. 169/2016, DPCM 57/2024 art. 24, testo S13 estratto con `pdftotext
  -layout`, nota ISTAT); `school_office_mim` cita `at_map` e `base_run`. Bastano `python3` e la libreria standard.
- **Pagina.** Stato nel link conservato dalle ancore interne e dal pulsante «Copia»; ricerca a inizio parola con le
  abbreviazioni anche nella query e i codici IPA come codice dell'ente; filtro «uscite dalle incluse»; attesa di
  150 ms tra i tasti; contrasto delle voci attenuate; legenda per grafico e un solo ordine degli esiti; ARIA
  (imbuto `ol/li/a`, nomi dei pulsanti dell'albero, tabelle scorrevoli raggiungibili, pannello dei filtri modale sul
  telefono); `page.json` 257 KB compressi (sito, sezione AT e AUSA in `links.json`).

**0.5 — sfoltimento con regole riproducibili** (richiesta di Fabio del 1/12 sera: «sfoltire gli enti riconducibili a
polizia, esercito o scuole del Ministero dell'istruzione», con autonomia di decisione; decisione dell'agente su
delega: `decisions/indicepa-expand-pruning-2026-12-01.md`). Run `indicepa-expand-extension-2026-12`; il run 0.4
`indicepa-expand-extension-2026-11` resta pubblicato e immutabile ed è il run di confronto.
- **Regole per famiglia** (`tools/indicepa_expand/pruning/`): Interno (host del file L.190 su `poliziadistato.it` o
  `vigilfuoco.it`), Difesa (host su `esercito`, `marina`, `aeronautica.difesa.it`, `www.difesa.it`,
  `carabinieri.it`, `gdf.gov.it`, `guardiacostiera.(gov.)it`), Giustizia e uffici statali (denominazione per tipo
  di ufficio, UO IPA omologa nel comune), scuole e MIM (storico IPA, anagrafi MIM 2015/16-2026/27, sito, nome e
  comune), enti cessati (ISTAT comuni soppressi, storico IPA con CIG 2024-2025, tabelle riviste per legge), enti non
  PA (MEF 2023, elenco ISTAT S13 2026). Ogni regola ha `rule_id`, fonti (URL, data, sha256 della copia congelata in
  `lavoro/release/2026-12/inputs/`, SHA256SUMS accanto) e verdetto della verifica indipendente; i verdetti
  «respinto» (controllate da quotate, enti «dormienti», scuole attive tenute) non si applicano.
- **Registro.** Le regole scrivono due tabelle versionate: `visibilita_pa/registry/office_rules.csv`
  (articolazioni, stesso formato di `office_overrides.csv` più `rule_id` e `confidence`; entrano nella mappa degli
  uffici con `tools/build_office_map.py --rules`) e `visibilita_pa/registry/entity_status.csv` (altri motivi e
  segnalazioni, una riga per CF). Una riga rivista a mano prevale sempre su una regola; un CF non sta in due file.
  `python -m pruning.run --check` (da `tools/indicepa_expand/`) rifà le regole dalle fonti e controlla le tabelle.
  Tabelle per nome riviste, con la fonte per riga: `visibilita_pa/registry/pruning/` (leggi, riforme sanitarie,
  enti locali soppressi, alias di comuni, abbinamenti S13). La riga `separate` del «9 Reparto volo» è sostituita dalla
  regola della Polizia di Stato.
- **Motivi nuovi**: `merged_into_ipa_entity` (soppresso, fuso o accorpato, successore in IPA nelle colonne
  `parent_*`) e `private_law_body` (fondazione o associazione: il CAD art. 2 c.2 lett. c vale solo per le società).
  `ceased` comprende anche le soppressioni senza successore unico; `already_in_ipa` anche lo stesso ente con un altro
  CF; `listed_company` anche gli emittenti di strumenti quotati; un ordine professionale assente da IPA entra come
  `public_administration_category`.
- **Ordine del criterio**: articolazione (mappa) → già in IPA alla riconciliazione → motivo di una regola
  (`entity_status.csv`) → cessato AUSA/MEF → inclusione → esclusioni MEF e di categoria. Tra regole: articolazioni,
  già in IPA, successore o cessazione per legge, scuole, cancellazioni da IPA, controllo pubblico
  (`pruning/rules.py`, `PRECEDENCE`).
- **Colonne nuove**: `rule_id`, `rule_evidence` (prova per riga, senza caselle di posta), `parent_relation`
  (`office_of`, `unit_of`, `linked_to`, `successor`, `same_entity`), `flags` (segnalazioni che non cambiano il
  motivo: cancellato da IPA senza seconda fonte, azienda speciale camerale, liquidazione senza CIG, controllo di
  minoranza, successore incerto…). File nuovo del run: `changes-from-2026-11.csv`.
- **Effetto** (run 2026-12 rispetto al run 2026-11): incluse 2.768 → 982; articolazioni 2.127 → 2.485; altre non
  incluse 2.037 → 3.465; 2.504 motivi cambiati, 1.788 esiti. Dettaglio per regola nel README del run e nella
  decisione.
- **Pagina pubblica** (`build_public_page.py`, CSS e JS in `public_page/`): ricerca con suggerimenti, faccette con
  conteggi disgiuntivi, grafici cliccabili (motivo, mappa delle regioni, province, categoria, ente di riferimento per
  ramo, regole, prove), elenco paginato, scheda dell'ente con la prova, cambiamenti rispetto al run 0.4, regole con le
  fonti, stato nell'URL; tre esiti con colori validati (incluse, articolazioni, altre).

**0.4** (1/12/2026, proposta):

Risponde alla richiesta di Fabio (1/12): quali enti fuori IndicePA dovrebbero starci, e perché; oppure perché no.
Codice: `tools/indicepa_expand/export_extension.py` (run `indicepa-expand-extension-2026-11`), pagina pubblica
`tools/indicepa_expand/build_public_page.py` → `build/public/indicepa-expand/`. Base normativa:
`diagnosi/indicepa-expand/OBLIGATION-CLASS-2026-11.md`. Classificazione **proposta**, in attesa della
validazione giuridica (R2.5).

- **Universo.** I CF di `expand.sqlite` (stazioni appaltanti ANAC L.190 assenti da IPA alla riconciliazione
  dell'11/11). Le persone fisiche escono dai file: CF di 16 caratteri o natura «imprese individuali»; una
  denominazione che può essere un nome di persona si toglie (elenco rivisto a mano nel codice). Le altre denominazioni
  si pubblicano come le danno le fonti (IndicePA, ANAC), anche nel Transparency Monitor: la regola del 1/12/2026 sera
  che toglieva quelle di società di persone, imprese di famiglia e condomini (`core/privacy.py`) e i siti che ne
  ripetevano il nome è revocata da Fabio il 2/12 (integrità e originalità dei dati pubblici,
  `decisions/publication-2026-12-01.md`).
- **Categoria.** Quella del registro ANAC (anagrafe tributaria); se vuota, la natura AUSA.
- **Regole, in ordine** (il primo motivo che vale decide; tra i motivi di inclusione vince la prova più solida e
  gli altri restano in `other_reasons`):
  0. (dalla 0.2) articolazione di un ente già in IPA (mappa `office-aggregation-0.2`, sezione sopra) → non
     incluso `office_of_ipa_entity`, con l'ente in `parent_ipa_code`, `parent_cf`, `parent_name` e la fonte in
     `office_match`; livello `measured` da SFE, `candidate` da un'eccezione rivista a mano. Prevale su ogni altro
     motivo, anche su «cessato». Dalla 0.3 un ente autonomo collegato (`autonomy = autonomous`) non è
     un'articolazione: segue le regole 1-7 come ogni altro ente; le colonne `autonomy` e `autonomy_basis` dicono
     l'ente collegato e la base dell'autonomia. Dalla 0.4 un'unità di un ente autonomo (corpo, forza armata) esce
     con `office_of_autonomous_entity`, con l'ente autonomo nelle colonne `parent_*`;
  1. già in IPA alla riconciliazione → non incluso `already_in_ipa`;
  2. AUSA «CESSATO» o stato MEF cessato → non incluso `ceased`;
  3. `obligation_class=controllo_pubblico` (MEF 2023, non quotata) → incluso `public_control_mef`, livello della
     classe (`confirmed` con la seconda validazione sul sito, altrimenti `measured`);
  4. categoria tra enti pubblici non economici, amministrazioni pubbliche, comune, unione di comuni, scuola
     pubblica, ente ospedaliero → incluso `public_administration_category`, `candidate` (inferenza dalla
     categoria: OBLIGATION-CLASS §1 punto 3, «in larga parte» art. 1 c.2 d.lgs. 165/2001);
  5. categoria «enti pubblici economici» → incluso `public_economic_entity_category`, `candidate`;
  6. MEF quotata → `listed_company`; MEF partecipata di minoranza → `minority_stake` (livello MEF);
  7. categoria di diritto privato (società, associazioni, fondazioni, consorzi, cooperative…) senza dati MEF →
     `no_public_control_evidence`, `unknown`; ogni altro caso → `undetermined_category`, `unknown`.
- **In liquidazione** (stato MEF in liquidazione o procedura concorsuale): restano inclusi, con `in_liquidation`.
- **Basi normative per riga:** `transparency_basis` e `ipa_basis`; dove il repository non documenta la base
  dell'iscrizione in IPA (enti pubblici economici, enti non societari in controllo pubblico) il valore è
  «da verificare».
- **Sito e sezione AT:** sito al livello più alto disponibile; sezione AT dalla mappa dei link PVL
  (`cross-pvl-2026-11`, risorse `at_section` che contano secondo `products/at/rules.py`, prima la primaria),
  altrimenti l'URL candidato della sonda della beta.
- **Riproducibilità:** nessuna data di esecuzione nei file; `generated` è l'ultima osservazione del DB; il
  manifest riporta sha256 dei file e dei due database di ingresso e il comando.

## Domini .gov.it scaduti, link scritti male e host interni, versione legacy-govit-0.4.1 (2/12/2026, correzioni della verifica di W1-5; 0.4 dello stesso giorno; 0.3, 0.2 e 0.1 del 1/12, decisioni di Fabio)

**0.4.1 — «host vivo dell'ente» come nel piano, host dismessi, lato IPA** (correzioni della verifica di W1-5,
2/12/2026). Nessun dato delle fonti cambia: cambia solo quali refusi per `www.` hanno la prova per essere tipizzati.
- **Host corretto «vivo dell'ente».** Il piano chiede «usato in altri link ok oppure dichiarato in IPA»; la 0.4
  accettava qualunque uso in un link PVL purché l'host risolvesse. Dalla 0.4.1 un refuso della regola (a) si tipizza
  solo con almeno una di queste basi, scritte nella colonna `alive_basis` (unite da `+`):
  - `ipa_site`: l'host corretto è il sito dichiarato in IPA dall'ente aggregato;
  - `server_ok`: almeno un URL `ok_reachable` sull'host corretto nel livello 1 di novembre (dal server);
  - `home_ok`: almeno un URL sull'host corretto accettato da casa nella controprova (`home_accepted = 1`), per gli host
    bloccati al datacenter;
  - `typo_list`: elenco esplicito rivisto a mano (regola (b), non dipende dagli esiti).
  Senza basi il refuso non si tipizza (`no_alive_basis`): il link resta col suo esito del livello 1. I casi stanno in
  `lavoro/pvl-govit/link-untyped-<giorno>.csv` con il motivo, perché si possano rivedere.
- **Host dismessi.** Un host scritto che nel livello 1 o da casa aveva link ok non è stato scritto male: ha smesso di
  risolvere. Non si tipizza come refuso (`was_reachable`) e resta senza tipo finché Fabio non decide come chiamarlo
  (2/12: `comune.vittorio-veneto.tv.it`, 8 CIG).
- **Seconda fotografia DNS.** Per host, `host_dns_previous` riporta lo stato del server in un calcolo precedente (per
  l'elenco `-r2` del 2/12, quello del 1/12 alle 23:38Z): prova in più, non condizione. I 175 host tipizzati con la
  regola (a) non risolvevano in nessuna delle due fotografie.
- **Lato IPA.** Anche `cmd_ipa` usa il «non risolve» della 0.4 (risposta definitiva del server confermata dal
  resolver pubblico, per entrambe le varianti); senza risposta definitiva lo stato è `dns_unknown`, mai «scaduto».
  L'elenco IPA del 1/12 (`lavoro/ipa/legacy-govit-2026-12-01.csv`) è ancora della 0.1 e non è stato ricalcolato.
- **Conti e file.** Le righe senza CIG non contano come un CIG; nel confronto col file precedente un campo vuoto e
  uno assente sono uguali (prima comparivano transizioni finte). Un elenco datato che esiste non si riscrive (salvo
  `--force`): un secondo calcolo nello stesso giorno va in `…-r2.csv`. Il precedente di default è l'ultimo elenco
  prima di `--out`. Si lancia come mxmap.it, perché legge la controprova (SQLite in WAL). Il DNS di ogni nome
  interrogato sta in `link-dns-<giorno>.csv`. Gli URL nuovi si contano anche normalizzati (`dedup.url_id`), l'unità
  del livello 1 e della stima del piano.
- **Risultato del 2/12, elenco `-r2`** (DNS del server il 2026-12-02T06:46:37Z; `link-defects-2026-12-02-r2.json`),
  link ai documenti di gara, tutti i CF:
  - refusi: 4.140 CIG, 388 URL, 200 host, 422 CF; fuori da `.gov.it` 3.758 CIG, 318 URL, 157 host;
  - nuovi rispetto all'elenco del 1/12: 320 URL grezzi, cioè 273 URL normalizzati, su 159 host, 3.760 CIG di 357 CF,
    tutti con la prova. Dei 273, 253 sono nel livello 1 di novembre (244 `dns_error`, 9 `tool_error`) e 20 no;
  - basi dei 273: `server_ok` 117, `ipa_site+server_ok` 72, `home_ok` 52, `ipa_site+server_ok+home_ok` 12,
    `ipa_site+home_ok` 12, `ipa_site` 5, `typo_list` 2, `server_ok+home_ok` 1;
  - la stima del piano («≤ 190 URL su 128 host») si riproduce così: URL normalizzati del livello 1 in `dns_error`, su
    host fuori `.gov.it`, la cui variante `www.` ha un URL `ok_reachable`. Sono 190 su 128 host, e 176 sono
    nell'elenco. Il resto viene dalle basi `ipa_site` e `home_ok`, che il piano ammette ma la stima non contava, e da
    20 URL fuori dal livello 1. Il limite di 190 non è rispettato: va ribasato da Fabio;
  - non tipizzati: `no_alive_basis` 24 host e 999 CIG (i più grandi `sg.adr.it` 540, `marina.difesa.it` 199,
    `aeronautica.difesa.it` 112: host corretti bloccati al datacenter e non ancora visti da casa); `was_reachable` 1
    host e 8 CIG; 26 host con errore DNS non definitivo e 1 in disaccordo col resolver pubblico;
  - host interni 2.432 CIG, `.gov.it` scaduti 223 CIG.
- **Nel Monitor.** `make_real_data` legge ancora l'elenco del 1/12; il passaggio lo fa W2-1, sull'elenco `-r2`. Con la
  stessa logica, a sola lettura, nel perimetro i refusi passerebbero da 356 a 3.573 CIG (da 15 a 293 enti), gli host
  interni resterebbero 2.227 (70 enti) e i `.gov.it` scaduti passerebbero da 214 a 213 (34 enti).


**0.4 — refusi «senza www» su tutti i domini, con la prova per riga** (pacchetto W1-5, 2/12/2026; gap PVL-18).
- **Regola (a) estesa.** Un host che non risolve e differisce solo per `www.` da un host vivo dello stesso ente
  aggregato (usato in altri link PVL dall'ente o da un suo ufficio aggregato, o dichiarato in IPA) è
  `invalid_link_host_typo` su **ogni dominio**, non solo `.gov.it`. Esempi del 2/12: `www.start.toscana.it` per
  `start.toscana.it`, `sintel.regione.lombardia.it` (il nome esiste ma non ha indirizzi) per
  `www.sintel.regione.lombardia.it`, `carabinieri.it` per `www.carabinieri.it`, `www.www.acquistinretepa.it`.
- **«Non risolve» = risposta DNS definitiva, da due origini.**
  - Resolver del server (`getaddrinfo`, record A e AAAA): `nxdomain` (il nome non esiste) o `nodata` (esiste ma
    senza indirizzi). Gli errori temporanei (`temporary`, `servfail`) si riprovano due volte a 5 s; se restano,
    l'host non si tipizza.
  - Controprova con un resolver pubblico (`1.1.1.1`, poi `8.8.8.8`, dnspython) per ogni host che si tipizza perché
    non risolve (refusi per `www.`; domini `.gov.it` scaduti, con la variante): se non dà anche lui una risposta
    definitiva l'host è `disagree` e non si tipizza.
  - Nessuna richiesta HTTP. Host interni ed elenco esplicito dei refusi non dipendono dal DNS dell'host scritto.
- **Quali host si interrogano.** Gli host `.gov.it` con la variante, gli host corretti dell'elenco esplicito e ogni
  altro host la cui variante `www.` è un host dello stesso ente: 11.706 nomi il 2/12. Gli altri host non
  possono essere refusi secondo la regola (a).
- **Prova per riga** in `lavoro/pvl-govit/link-defects-<giorno>.csv`: `entity_cf` (ente aggregato del legame),
  `host_dns`, `host_dns_public`, `correct_host_dns`, `evidence` (`ipa_site`, `pvl_link` o entrambi; `typo_list`;
  `internal_label`; `dns_both_variants`) e `method`. In `link-hosts-<giorno>.csv`, per host, anche gli esiti del
  livello 1 di novembre sull'host scritto e gli URL `ok_reachable` sull'host corretto: prova in più, non condizione.
- **Un file per giorno.** `tools/legacy_govit.py pvl --day <giorno>` scrive un elenco nuovo e confronta il
  precedente (`--previous`): l'elenco letto dal Monitor non si riscrive.
- **Elenco esplicito dei refusi.** Due righe con la virgola nell'host (`trasparenza,cultura.gov.it`,
  `prefettura,interno.gov.it`) si leggevano spezzate e i due host finivano fra i `.gov.it` scaduti: ora sono fra
  virgolette e `read_typos` rifiuta le righe con campi in più.
- **Link malformati (D4), solo la mappatura.** `link_violation_type`: prima il tipo dell'host; poi un URL non
  normalizzabile (`dedup.normalise` → `invalid:`) o con esito `invalid_url` del livello 1 diventa
  `invalid_link_malformed`. Il nome è la proposta di D4 e attende Fabio (`PENDING_TYPES`): il tipo non entra ancora in
  `LINK_DEFECTS` né nei conteggi. La classificazione degli URL è di W1-3, il Monitor lo porta W2-1.
- **Risultato del 2/12** (DNS alle 00:38 ora italiana, 23:38 UTC del 1/12; `link-defects-2026-12-02.json`), link ai
  documenti di gara, tutti i CF:
  - refusi: 5.148 CIG e 452 URL; fuori da `.gov.it` 4.766 CIG, 382 URL e 182 host;
  - nuovi rispetto all'elenco del 1/12: 384 URL su 184 host, 4.768 CIG di 411 CF, tutti con la prova (DNS del
    server e pubblico, host corretto vivo, legame con l'ente);
  - fra i nuovi URL, confrontati col livello 1 di novembre per URL normalizzato (`dedup.url_id`): 384 link grezzi
    sono 326 URL; 360 link (302 URL) sono nel livello 1, con 282 `dns_error`, 18 `tool_error` e 2 `ok_reachable`; 24
    link non ci sono. (Corretto il 2/12: la prima stesura diceva «130 misurati, 129 `dns_error` e 1 `tool_error`,
    254 fuori dal campione», da un confronto sul testo grezzo del link, che nel livello 1 è normalizzato.)
  - host interni 2.433 CIG, `.gov.it` scaduti 223 CIG (2 passano ai refusi: le righe con la virgola);
  - non tipizzati: 26 host con errore DNS non definitivo, 1 host in disaccordo col resolver pubblico.
- **Nel Monitor.** `make_real_data` legge ancora l'elenco del 1/12 (legacy-govit-0.3); il passaggio all'elenco del 2/12
  lo fa W2-1. Con la stessa logica, a sola lettura, nel perimetro del Monitor i refusi passerebbero da 356 a 4.404 CIG
  (da 15 a 308 enti), gli host interni resterebbero 2.227 e i `.gov.it` scaduti passerebbero da 214 a 213.

**0.2 — un link PVL scritto male È una violazione** (decisione di Fabio del 1/12 sera), con un tipo esplicito, mai
un semplice «irraggiungibile». Il tipo si decide per (ente, host), in quest'ordine
(`legacy_govit.classify_link_host`):

| tipo | regola |
|---|---|
| `invalid_link_internal_host` | sotto il dominio registrato c'è un'etichetta `int`, `intranet`, `*-val`, `redazione-*`, `editing*` o che contiene `cms-prod` (dalla 0.3) |
| `invalid_link_host_typo` | l'host non risolve nel DNS e (a) differisce **solo per `www.`** (su ogni dominio dalla 0.4) da un host vivo dello stesso ente, cioè un host usato in altri link PVL dall'ente o da un ufficio aggregato allo stesso ente, o dichiarato in IPA; oppure (b) è nell'elenco esplicito `visibilita_pa/registry/link_host_typos.csv`, 25 varianti riviste a mano con l'host corretto vivo |
| `invalid_link_legacy_govit` | host `.gov.it` che non risolve né con né senza `www.` e non è un refuso |

- **«Non serve».** Vuol dire solo «non risolve nel DNS»: ai refusi non si fanno richieste HTTP. Dalla 0.4 è una
  risposta definitiva (`nxdomain` o `nodata`) del resolver del server confermata da un resolver pubblico.
- **Ambito della regola (a).** Fino alla 0.3 valeva per gli host `.gov.it`; dalla 0.4 vale per tutti i domini.
- **Effetto.** Il tipo prevale sullo stato del livello 1 per il link ai documenti di gara del CIG. Ogni tipo ha una
  riga sua nella pagina delle violazioni ed entra nei totali (`link_internal_host`, `link_host_typo`,
  `link_legacy_govit` nel blocco `pvl` di `run.json`, `violation_type` nelle classi).
- **Livello e codice.** Livello `measured`, perché il dato è deterministico. Il codice stabile `violation_type` sta
  anche in `lavoro/pvl-govit/link-defects-*.csv`, riusabile per segnalazioni ed esposti.
- **Sostituti dei siti IPA non trovati, da fonti ufficiali** (`tools/legacy_govit.py ipa-successors`):
  - per le scuole, `SITOWEBSCUOLA` dell'anagrafe MIM delle scuole statali (`lavoro/mim/`, per codice
    meccanografico);
  - per gli altri enti, l'`indirizzo_internet_sa` dichiarato dall'ente negli avvisi ANAC.
  - La conferma sulla pagina segue la stessa regola, e la mappa AT si fa sui siti confermati.
- **Comunicazioni sospese:** decisione dopo i risultati aggregati. Il comando `drafts` è disattivato.

**0.1:**

Il dominio `.gov.it` è riservato alle amministrazioni centrali: scuole e molti enti locali sono passati ad altri
domini (le scuole a `.edu.it`), ma IPA e i link della PVL conservano spesso il vecchio indirizzo. Decisione:
`decisions/legacy-govit-2026-12-01.md`. Codice: `visibilita_pa/registry/legacy_govit.py`, `tools/legacy_govit.py`.

- **Lato IPA** (`ipa_site_legacy_govit`).
  - **Chi.** Enti non centrali, cioè categoria IPA diversa da C1, C2, C10 e C11, che dichiarano un sito `.gov.it`
    tale che né l'host né la sua variante con o senza `www.` risolvono nel DNS.
  - **Sito sostitutivo.** Si prova `<radice>.edu.it` (prima, per le scuole L33) e `<radice>.it`, con una pagina
    per host (≥5 s tra le richieste allo stesso host).
  - **Conferma sulla pagina stessa:** codice fiscale dell'ente, codice meccanografico (scuole) o denominazione
    intera.
  - **Esito confermato:** «sito dichiarato in IPA scaduto, sostituito da X». X è il sito usato per la piattaforma e
    per la mappa AT (`map.py build` sul sito nuovo, registrato con `tools/at/additions.py`).
  - **Esito non confermato:** «sito non trovato».
  - **Mai una violazione, e non si segnala:** la correzione dei siti IPA la cura già un altro canale.
  - `tools/at/ipa_reconcile.py` registra il difetto con il quarto argomento.
- **Lato PVL** (`invalid_link_legacy_govit`, `invalid_link_internal_host`).
  - **Dominio scaduto:** il link ai documenti di gara (o l'indirizzo internet della stazione appaltante) punta a un
    host `.gov.it` che, con o senza `www.`, non risolve. Un refuso su un dominio vivo (es. `guardiacostiera.gov.it`
    senza `www`) non è un dominio scaduto: dalla 0.2 è un refuso (`invalid_link_host_typo`).
  - **Host interno o di collaudo:** sotto il dominio registrato c'è un'etichetta `int`, un'etichetta che finisce in
    `-val` o che comincia con `redazione-`.
  - **Che cosa sono.** Nella 0.1 erano difetti del link contati a parte; dalla 0.2 sono violazioni con tipo
    proprio (vedi sopra).
  - **Mappa AT.** Un host interno non è mai una sezione AT (`products/at/rules.py`, regola `internal_host`).
- **Comunicazioni sospese:** decisione dopo i risultati aggregati (Fabio, 1/12/2026 sera).

## Catena TLS incompleta, versione tls-aia-0.2 (8/12/2026; 0.1 del 1/12/2026, decisione di Fabio)

Decisione e prove: `decisions/tls-incomplete-chain-2026-12-01.md`. Codice: `visibilita_pa/core/tls_aia.py`.

- **Problema.** Un server che non invia il certificato intermedio fa fallire curl (rc 60; openssl 20/21), ma browser e
  motori di ricerca completano la catena scaricando l'intermedio dall'URL «CA Issuers» (AIA) del certificato.
- **Procedura.**
  1. `openssl s_client -verify_hostname` sull'host.
  2. Se manca l'emittente, si scarica l'intermedio AIA e lo si mette in cache in `lavoro/tls-aia-cache/`, con sha256
     e URL di origine.
  3. Si ripete la verifica con le radici di sistema più gli intermedi in cache. È una verifica completa.
- **Esiti.**
  - Riuscita: `tls_incomplete_chain`. La risorsa si classifica secondo la risposta HTTP, con un avviso tecnico; non
    è una violazione.
  - Non riuscita: `tls_invalid`, con sottotipo e codice openssl: `tls_expired` (9, 10), `tls_hostname_mismatch`
    (62), `tls_self_signed` (18), `tls_untrusted_root` (19), `tls_unverifiable_chain` (anche con AIA),
    `tls_handshake_failed` (nessun handshake).
- **Crawler.** PVL livello 1 (`pvl-L1-0.3`, colonna nuova `tls_subtype` nell'export) e mappa AT (`at-map-0.3`,
  tramite `core/probes/checks.curl`) ripetono la richiesta con `--cacert` sul pacchetto e registrano il segnale.
- **Dati di novembre.**
  - Ridiagnosi per host: `tools/tls_recheck.py` → `lavoro/tls-diagnosis-2026-12-01.csv`, un handshake per host a
    ≥5 s, 766 host.
  - Gli URL `tls_invalid` del PVL livello 1 su host con catena incompleta, e con il contenuto letto a verifica
    disattivata (`tls_content_readable`), sono raggiungibili con avviso tecnico. Inferenza per host: gli URL non si
    rileggono.
  - Esito: 191 host, 13.873 URL, 19.252 CIG liberati. Gli host `tls_ok` (60) oggi verificano senza aiuto e restano
    con l'esito di novembre fino alla prossima misura.

### Revisione 0.2: TLS che il browser accetta (8/12/2026; estende la decisione del 1/12)

La regola della catena incompleta (tls-aia-0.1: il browser completa la catena, il contenuto si legge = avviso tecnico,
non violazione) si estende agli host che curl non verifica per altri motivi (catena non verificabile, radice non
attendibile, handshake) ma che **Chrome vero apre senza errori**: un URL per host nel Chrome condiviso
(`lavoro/tls-chrome/pvl-2026-12-08.jsonl`, stessa funzione `chrome_check` di at-tls-0.1), inferenza per host come per
la catena incompleta, e solo per gli URL il cui contenuto si leggeva (`tls_content_readable`). Primo uso: 68 host
(65 «catena non verificabile») su 168 provati; violazioni PVL C2/C3 confermate da 96.054 a 92.476 CIG. Gli host che
Chrome rifiuta (errore di certificato) restano com'erano. È lo stesso principio di at-tls-0.1: «decide il browser».

## Accesso civico, versione foia-pilot-0.1 (1/12/2026, sperimentale)

- **Che cos'è.** Misura sperimentale e **isolata** dell'ufficio per l'accesso civico e del registro degli accessi:
  non entra nel Monitor e non cambia i numeri di PVL e AT.
- **Documenti.** Metodo, esiti, pilota su 200 enti, verifica a mano e limiti: `docs/FOIA-PILOT.md`. Base normativa
  con i marcatori [V]/[I]/[R]: `normativa/FOIA-ACCESSO-CIVICO.md`.
- **Obbligo.** L'ufficio indicato in AT con i recapiti (art. 5 c.3 d.lgs. 33/2013; del. ANAC 1310/2016 all. 1) è un
  obbligo di pubblicazione. `foia_office_missing` del pilota è solo un candidato da verificare, non un'omessa
  pubblicazione accertata: precisione circa 4/10 alla verifica a mano (correzione del 1/12 sera, foia-0.2).
- **Soft law.** Il registro degli accessi è una raccomandazione (LG ANAC 1309/2016 § 9; circolare 2/2017 § 9): si
  conta a parte e non è mai una violazione.
- **Non trovato.** `foia_not_found` non è una violazione: nel pilota è spesso un limite del crawler.

## Accesso civico, regole d'estrazione foia-0.2 (1/12/2026 sera, pacchetto W1-8)

- **Perché.** Nel pilota foia-pilot-0.1 la «violazione» aveva una precisione di circa 4/10 (verifica a mano: 6 dei
  10 «ufficio non indicato» erano errori del crawler) e 14 dei 36 conformi reggevano solo su header, nav o footer.
  Le regole cambiano senza rete (`visibilita_pa/products/foia/rules.py`, `METHOD = "foia-0.2"`); il crawler di W1-9
  le applica e rifà il pilota.
- **Contenuto principale.** Ufficio e recapiti si cercano solo nel contenuto principale: `<main>` o `role=main` se
  c'è e ha testo, altrimenti il body. Si saltano `nav`, `aside`, `footer`, l'`header` fuori da main/article e i
  contenitori con id o classe di menu, intestazione, piè di pagina, briciole o cookie; mai un contenitore con più
  di metà del testo, e mai uno che si dichiara contenuto (`halley-main-sidebar`). I recapiti di header e piè di
  pagina restano a parte (`site_pec`, `site_email`): servono all'instradamento con confidenza bassa, mai
  all'obbligo.
- **Ufficio e recapiti nello stesso blocco** (ACO 06 § 3). Il blocco è l'elemento a blocco più interno. Un recapito
  vale per l'ufficio:
  - se sta nel suo blocco (`block`);
  - se sta entro 300 caratteri (`proximity`);
  - se sta altrove nel contenuto principale (`page`), ma solo quando il blocco dell'ufficio dice dove presentare la
    richiesta («va presentata al…») e non è testo di legge, riesame o potere sostitutivo.

  Le caselle istituzionali nominative contano come recapito ma non si conservano.
- **Ufficio.**
  - Formule più ampie: maiuscole e minuscole, «ufficio protocollo», «Responsabile della Prevenzione della
    Corruzione», forme tedesche.
  - Esclusi: le etichette di menu (Area privata, Domande frequenti, Scuola in chiaro…), gli uffici scolastici
    regionali, i numeri di protocollo («Protocollo 12238/2022»), le formule generiche («ufficio che detiene i
    dati»). Le menzioni nel testo dell'art. 5 c.3 valgono meno e non prendono i recapiti della pagina.
  - Tipo d'ufficio `office_type`: `dedicated`, `urp`, `protocol`, `rpct`, `other`, `not_indicated`. La mappa
    sull'enum `ufficio_tipo` della spec open data 1.0 è in `OFFICE_TYPE_EXPORT`.
- **Esiti.**
  - `foia_office_missing_candidate` prende il posto di «omessa pubblicazione»: è un candidato da verificare. Non si
    conta mai come violazione finché una controprova (pagina resa nel browser o verifica a mano) non lo conferma.
  - Ogni esito ha un motivo (`outcome_detail`):
    - pagina d'errore servita con 200: «non trovato» se è una soft-404, «non decidibile» se è un errore della
      piattaforma;
    - pagina che non parla di accesso civico (link sbagliato): «non trovato»;
    - contenuto statico vuoto (portlet, JavaScript): «non decidibile».
  - `OUTCOMES` resta la tupla del pilota, letta dalla pagina interna; i codici della 0.2 sono in `OUTCOME_CODES`.
- **Navigazione.**
  - Il filtro dei link alla home esclude solo la radice senza query: `/?codcli=…&node=…` di trasparenza-pa.net non
    è la home.
  - Regola di conoscenza di trasparenza-pa.net: «Accesso civico» è il node 26178, «Altri contenuti» il node 68.
    Verificata su 2.739 link di 1.427 codcli nei corpi archiviati, con un'eccezione. Si usa solo se la pagina non
    ha il link (`access_how=knowledge_rule`).
- **Tedesco** (Alto Adige, piattaforma GVCC). Bürgerzugang (einfacher, allgemeiner), Sonstige Inhalte,
  Zugangsregister, Ersatzbefugnis, uffici (Sekretariat, Bürgerschalter, Protokollamt, Gemeindesekretär),
  Formular, mesi. Le dieresi perse nella decodifica (U+FFFD) sono ammesse. Le etichette della pagina d'accesso
  GVCC sono da verificare sul primo giro in Alto Adige: la fixture della pagina è sintetica.
- **Moduli e canale online.** `has_form` vale solo con un link. I moduli scaricabili sono tipizzati (semplice,
  generalizzato, documentale, riesame) con il formato; il canale online (istanze online, sportello telematico) sta a
  parte. Nessun modulo si compila.
- **Registro.**
  - Si cerca anche in «Altri contenuti» e nell'indice AT (`register_candidates`).
  - Fra più file vince il più recente per anno e semestre (`pick_register_file`), non più il primo.
  - La data dell'ultima voce esclude le date di servizio della pagina: «aggiornato il», «pubblicato il», «inserito
    il» (`latest_entry_date`).
- **Sotto-pagine** (contratto con W1-9). `subpage_links` è una lista di {kind, url, text}: semplice, generalizzato,
  documentale, riesame, altra pagina d'accesso. I link al registro e ai moduli non sono sotto-pagine.
- **RPCT e potere sostitutivo.** Solo il ruolo e il recapito istituzionale vicino, mai il nome (ENT-R41). Il potere
  sostitutivo mancante resta un elemento mancante, non una violazione: la spec pubblica 0.1 dice il contrario, va
  deciso con D12.
- **Confidenza per campo** (`fields`, ENT-R52).
  - `high`: stesso blocco, regola esatta, o PEC uguale a una PEC IPA dell'ente (ENT-R34, `field_confidence` con
    le PEC IPA).
  - `medium`: vicinanza nel testo.
  - `low`: pagina intera, piè di pagina, modello linguistico.

  I valori 0,9, 0,75 e 0,4 sono a priori e vanno sostituiti con la calibrazione sul gold set (W1-10). La soglia
  d'instradamento è 0,7.
- **Modello linguistico sul residuo** (spec open data § 5). Il punto d'innesto è pronto ma non attivo:
  `llm_residual` dà i campi non risolti nel contenuto principale; `merge_llm` li aggiunge con via `llm`, livello
  `low`, modello e sha256 del prompt e della pagina, e l'esito non cambia. Il passaggio è lavoro aperto (W1-8b:
  modello e prompt registrati, solo pagine archiviate, PROBING P6).
- **Limiti per ente** (ENT-R12, ENT-R13). Sono costanti per il crawler: 30 pagine, 10 documenti, 20 MB per
  documento; stop di 7 giorni per l'host su 403, 429 o CAPTCHA (`host_block_signal`).
- **Valutazione offline** sui corpi archiviati del pilota (`archivio/blobs`, 14:20-14:33Z del 1/12). Sono due analisi
  diverse e i loro numeri non si sommano (correzione del 2/12, verifica di W1-8).
  - **Per pagina**, sulle 115 pagine dell'accesso civico archiviate (i 36 conformi e i 79 «ufficio non indicato»
    del pilota):
    - i 14 conformi «da piè di pagina» non sono più conformi. Degli altri 22, 18 restano conformi e 4 diventano
      candidati: hanno solo il testo di legge e la PEC nel piè di pagina, fuori dai tag `<footer>`;
    - i 79 «ufficio non indicato» diventano 61 candidati, 12 non decidibili (9 portlet di
      trasparenza-valutazione-merito.it, 3 pagine senza contenuto statico), 5 non trovati (pagina sbagliata:
      dag.mef.gov.it, schede di bandi Halley) e 1 conforme (Regione Lazio). Dei 61, 19 sono indici con
      sotto-pagine, che W1-9 apre;
    - trasparenza-pa.net, dei 26 «non trovato»: 20 hanno il link «Accesso civico» scritto nell'HTML (sulla
      partenza o su «Altri contenuti»), 4 lo ricavano solo dalla regola di conoscenza, 2 partono da una pagina
      d'errore di un'altra piattaforma (Argo).
  - **Sul flusso del pilota** (stessa navigazione, senza rete), sui 193 enti rigiocabili: conformi 36 → 19,
    candidati (prima «omessa pubblicazione») 76 → 78, cioè 60 dagli «ufficio non indicato» e 18 dai conformi; non
    trovati 53 → 58; non decidibili 28 → 38.
    - Gli altri 7 enti (Assisi, Castelli Calepio, Chiavenna, Farindola, Foresto Sparso, Rogolo, Tavullia) non sono
      rigiocabili perché manca il corpo della pagina di partenza. Nel pilota erano 3 «ufficio non indicato» e 4
      «non trovato»; non si contano fra i non decidibili.
    - Nel flusso la regola di conoscenza scatta già sulla partenza. Dei 24 enti di trasparenza-pa.net che trovano
      la pagina, il crawler registra `knowledge_rule` per 14 e `link_text` per 10. Per 10 di quei 14 il link
      scritto c'è su «Altri contenuti»; per gli altri 4 «Altri contenuti» dà error.html (3) o non è archiviata
      (1). La prova scritta prima della regola è nella foia-0.2.1.
    - La pagina node=26178 non è archiviata, quindi nel replay quei 24 enti restano «non trovato». I numeri veri
      vengono dal pilota rifatto da W1-9 (`foia-pilot-2026-12b`), che apre le pagine nuove e le sotto-pagine.
- **Test.** `tests/test_foia_rules.py`: 47 test, 33 su HTML reale. Le fixture sono in `tests/fixture/foia/real/`:
  23 pagine del pilota e un indice GVCC, ridotte, con sha256 e URL in `SOURCES.json` e con caselle nominative e
  nomi di persona sostituiti. A queste si aggiungono due pagine GVCC sintetiche.

## Accesso civico, regole d'estrazione foia-0.2.1 (2/12/2026 notte, correzioni della verifica di W1-8)

- **Perché.** La verifica indipendente di W1-8 ha trovato una confidenza troppo alta per i recapiti associati
  all'ufficio solo a livello di pagina, falsi soft-404 e altri difetti minori. Le regole cambiano senza rete
  (`visibilita_pa/products/foia/rules.py`, `METHOD = "foia-0.2.1"`).
  - Sui corpi archiviati del pilota gli esiti non cambiano. Sulle 115 pagine dell'accesso civico restano 19
    conformi, 79 candidati, 12 non decidibili e 5 non trovati; il flusso del pilota dà gli stessi esiti della
    foia-0.2.
  - Cambiano il tipo d'ufficio, la confidenza e la provenienza dei campi.
- **Confidenza per campo.** Il livello dei recapiti dell'ufficio segue l'associazione:
  - `high` nello stesso blocco;
  - `medium` entro 300 caratteri;
  - `low` a livello di pagina («va presentata al…» con il recapito altrove).

  Una PEC uguale a una PEC IPA dell'ente resta `high` (ENT-R34). Nella foia-0.2 la PEC associata a livello di
  pagina era `medium` (0,75, sopra la soglia 0,7 di ENT-R52), contro la tabella dei livelli. Sulle 115 pagine i
  recapiti d'ufficio sopra la soglia passano da 18 a 14: sono 4 scuole con l'associazione a livello di pagina.
- **Pagine d'errore.** Il «404» da solo vale solo nel titolo e nell'h1. Nel corpo delle pagine corte servono frasi:
  «errore 404», «404 not found», «pagina non trovata»… Un telefono («0783 404 111»), una delibera n. 404 o la
  dimensione di un allegato non fanno più una pagina d'errore. Il caso reale del pilota è «(404 KB)» nel registro
  dell'USP Brindisi.
- **Tipo d'ufficio.**
  - «Responsabile della trasparenza» (anche «per la trasparenza», «Responsabile Trasparenza») è l'RPCT: l. 190/2012
    art. 1 c. 7, ruoli unificati dal d.lgs. 97/2016. Non è un ufficio dedicato, e questo conta per la regola G2 di
    ACO, che instrada sull'ufficio dedicato. «Ufficio Trasparenza» resta `dedicated`.
  - Sulle 115 pagine cambia il tipo di 9 pagine (6 conformi e 3 candidati). Fra i conformi gli uffici `dedicated`
    passano da 6 a 0 e gli `rpct` da 10 a 16.
  - `other` («altro») viene dalla mappatura di ACO (06 § 3) e non dalla spec open data 0.1, il cui enum è dedicato,
    urp, protocollo, rpct, non_indicato. Lo schema dell'export di W1-9 dichiara la differenza.
- **Ufficio legato alle richieste.** Un ufficio con il recapito nel suo blocco o vicino vale solo se la menzione sta
  entro 400 caratteri da una parola d'azione o da «accesso civico». In alternativa basta che lo stesso ufficio
  (stesso tipo, o stesso nome se il tipo è `other`) sia menzionato così altrove nella pagina.
  - Il caso reale è un indice AT che manda le richieste all'RPCT e ne dà il recapito nel blocco dei contatti in fondo.
  - Su una pagina corta (fino a 400 caratteri) con il `<title>` sull'accesso civico tutto il contenuto è in tema.
  - Nella foia-0.2 bastava un blocco «Ufficio X – email» qualsiasi. Sui corpi del pilota nessun esito cambia; la
    precisione va misurata sul gold set (W1-10).
- **Contenuto principale.** L'`<header>` dentro una `<section>` (fuori da main e article) è il titolo della sezione,
  quindi è contenuto, salvo `role=banner` o una nav al suo interno; nei 384 corpi archiviati non ce n'è nessuno.
  Una pagina corta con ufficio e recapito non è più «contenuto vuoto» (non decidibile).
- **Dati personali** (ENT-R41).
  - Le PEC nominative contano come recapito ma non si conservano, come già le email nominative: né per l'ufficio,
    né per RPCT e potere sostitutivo, né fra le PEC del sito. Sono nominative le PEC con due parole di sole lettere
    («nome.cognome@pec…») senza indizi d'ufficio o d'ente. Nei corpi del pilota non ce n'è nessuna; le 7 PEC con
    quella forma sono d'ente (istituzionale.verbania, sigle come dg-a) e restano.
  - L'estratto del blocco (`contact_block.text`) non tiene le caselle nominative né i nomi preceduti da un titolo.
  - Dal modello linguistico (W1-8b) dei ruoli resta solo il ruolo; il nome dell'ufficio passa per i filtri delle
    regole e un valore con forma di nome di persona si scarta.
- **Provenienza del link su trasparenza-pa.net.** `find_access_link(…, knowledge=False)` non usa la regola di
  conoscenza. Un crawler che la chiama così sulla partenza e su «Altri contenuti», e chiama
  `knowledge_url(partenza, "access")` solo alla fine, registra la prova scritta quando c'è.
  - Sui 26 «non trovato» del pilota: 20 `link_text` (10 sulla partenza e 10 su «Altri contenuti»), 4 dalla regola
    (3 con «Altri contenuti» che dà error.html, 1 con «Altri contenuti» non archiviata), 2 senza link.
  - Il crawler attuale (W1-9) chiama la funzione senza parametro e registra 14 `knowledge_rule` e 10 `link_text`:
    adottare la nuova chiamata è lavoro di W1-9. Senza parametro il comportamento è quello della foia-0.2.
    La pipeline foia-pipeline-0.3 adotta la nuova chiamata: nel replay registra 20 `link_text`, 4 `knowledge_rule` e
    2 senza link, come previsto qui.
- **Test.** `tests/test_foia_rules.py`: 53 test. Le fixture reali sono 26: in più l'indice AT di unich.it e il
  registro dell'USP Brindisi, con sha256 e URL in `SOURCES.json` e caselle nominative e nomi sostituiti.

## Accesso civico: pipeline, replay, instradamento ed export, versione foia-pipeline-0.3 (2/12/2026, pacchetto W1-9; la 0.2 è della notte del 2/12, la 0.1 del 1/12)

- **Perché.** Il crawler del pilota non era pronto a un giro (FOIA-06, OPS-22): campione e base dati fissi,
  `TODAY = 1/12`, nessun `run_id`, eccezioni registrate come esiti, prove non collegabili alle tracce (FOIA-14),
  sotto-pagine mai aperte (FOIA-M1), partenza dal primo URL in ordine alfabetico (FOIA-02), registro preso da
  `files[0]` e date dal testo della pagina (FOIA-08, FOIA-M3), nessun instradamento tipizzato (FOIA-11), nessuno
  schema né export (FOIA-12), moduli non scaricati (FOIA-13). Le regole d'estrazione restano quelle di `rules.py`
  (foia-0.2, W1-8); qui cambia come si naviga, si registra e si esporta. Codice:
  `visibilita_pa/products/foia/{crawl,fetch,routing,export}.py`, `PIPELINE = "foia-pipeline-0.3"`.
- **Cosa cambia nella 0.3** (punti lasciati aperti dalla correzione di W1-8, foia-0.2.1):
  - **Provenienza del link all'accesso civico.** Partenza, radice della sezione e «Altri contenuti» si leggono
    con `find_access_link(…, knowledge=False)`. La regola di conoscenza della piattaforma
    (`knowledge_url(pagina, "access")`, trasparenza-pa.net node=26178) si applica solo alla fine, se nessuna pagina
    letta ha il link scritto. Così `access_how` registra la prova scritta quando c'è. Quando la pagina
    dell'accesso civico non si legge, la provenienza del link resta in `access_link_how`.
  - **Pagina d'errore della piattaforma.** Una partenza, una radice o un «Altri contenuti» che, dopo il rinvio,
    finisce su `…/error.html` (anche `errore.html` e `404.html`, come `ERROR_PAGE` della mappa AT, revisione R1.4)
    è un errore tecnico, non una pagina letta. Si registra il segnale `platform_error_page`.
    - Sulla partenza l'ente è «non decidibile» con `not_decidable_reason = at_error_page`. Prima era «non trovato».
    - Su radice o «Altri contenuti» il passo entra negli errori tecnici: se l'esito sarebbe «non trovato»,
      l'ente diventa «non decidibile» (`technical_error:other_contents`).
  - `export.py` usa la mappa del tipo d'ufficio delle regole (`rules.OFFICE_TYPE_EXPORT`), non più una copia.
  - Il flusso del pilota (`--flow pilot`, replay di confronto) resta quello di allora.
  - **Replay del pilota** (foia-0.2.1, pipeline 0.3, `--with-units`, senza rete), confrontato con la pipeline 0.2:
    - non trovati 33 → 31 e non decidibili 118 → 120: sono i 2 enti di trasparenza-pa.net che partono da una
      pagina d'errore (Argo), ora `at_error_page`;
    - conformi 19 e candidati 30, invariati;
    - dei 26 enti di trasparenza-pa.net, la provenienza del link è `link_text` per 20 (10 dalla partenza, 10 da
      «Altri contenuti»), `knowledge_rule` per 4 (con «Altri contenuti» che dà error.html) e nessun link per 2.
      Con la 0.2 erano 14 dalla regola e 10 scritti.
    - La pagina node=26178 resta non archiviata, quindi 24 di quei 26 enti restano non decidibili nel replay.
      I numeri veri vengono dal pilota rifatto `foia-pilot-2026-12b`.
- **Cosa cambia nella 0.2** (correzioni della verifica di W1-9, prima del pilota rifatto):
  - un errore tecnico su una sotto-pagina che poteva dare l'ufficio rende l'ente «non decidibile» (prima restava
    «candidato» o «non trovato»);
  - l'ufficio si prende dalla prima pagina che dà ufficio e recapito (prima vinceva la pagina dell'accesso civico
    anche senza recapito);
  - un registro «fermo» letto dal solo testo della pagina, con il file più recente non scaricato, è «data non
    leggibile»;
  - la confidenza per campo segue la pagina da cui viene il campo;
  - i manifest registrano il commit del codice; l'export conta le righe in errore; guardia contro il giro completo.
- **Giri.** Ogni giro ha un `run_id` e una cartella `lavoro/foia/runs/<run_id>/`:
  - `entities.json`: universo congelato da `crawl universe`; `manifest.json`: sha256 del perimetro di partenza
    (`build/real/run.json`), del file IPA e delle unità SFE, versioni, limiti, stato `draft` e `published: false`;
  - `foia.sqlite`: un esito per ente, ripartibile; `finished` a fine giro.
  - La data di misura è quella reale della visita (nel replay, quella della visita rigiocata): nessuna data fissa.
- **Partenza** (`start_source`): ricetta validata dell'imbuto (`recipes.at_url` di `discovery.sqlite`, aperto in
  sola lettura), poi la sezione trovata dalla home, poi quella dai link PVL, scegliendo la più vicina alla radice
  «trasparenza» sul sito dell'ente.
- **Secondo livello.** Le sotto-pagine semplice, generalizzato, altra pagina d'accesso, documentale e riesame
  (`subpage_links` delle regole, al massimo 5) si aprono e se ne leggono i fatti.
  - L'ufficio si prende con il suo blocco di recapiti da una sola pagina, nell'ordine accesso civico,
    generalizzato, semplice, altra pagina d'accesso (mai documentale o riesame): la prima che dà ufficio e recapito
    (come li conta l'esito: PEC, email funzionale o casella nominativa nel blocco); se nessuna li dà entrambi, la
    prima che nomina l'ufficio. Nella 0.1 vinceva sempre la pagina dell'accesso civico, anche senza recapito: un
    ufficio con PEC indicato solo nella sotto-pagina dell'accesso generalizzato restava «candidato».
  - Gli altri campi uno per uno; i moduli si uniscono.
  - Ogni campo porta la pagina da cui viene (`field_sources`: pagina, URL, sha256), e la sua confidenza a priori
    (`fields`, quindi `field_confidence_prior` dell'export) è quella della stessa pagina.
- **Registro.** Link dalla pagina dell'accesso civico o, se manca, dall'indice AT e da «Altri contenuti»
  (`register_candidates`). Nella pagina del registro si sceglie il file più recente (`pick_register_file`), lo si
  scarica e la data dell'ultima voce si legge dal file (`latest_entry_date`), poi dal testo. Un errore tecnico sul
  registro lascia «presente, data non leggibile» con `register_error`, mai «assente». Se il file più recente non si
  scarica e la data viene dal solo testo della pagina, un registro che risulterebbe «fermo da più di sei mesi»
  resta «data non leggibile» (`foia_register_undated`, segnale `register_stale_not_verified`): il file non letto
  poteva avere voci più recenti. Nel replay foia-0.2 del pilota sono 10 enti su 29 con `register_error`.
- **Moduli.** I link a file si scaricano e si archiviano (sha256, formato, tipo semplice/generalizzato/documentale/
  riesame); i link a pagine web non si scaricano; il canale online è quello delle regole. Nessun modulo si compila.
- **Errori.** Un'eccezione del codice lascia la riga `status=error`, senza esito, e si riprova alla ripresa (al
  massimo 3 tentativi). Un errore tecnico lungo la navigazione (rete, 5xx, 403/429, limiti, host fermo, pagina non
  archiviata nel replay) rende l'ente `foia_not_decidable` con `not_decidable_reason`, mai «non trovato». Un link
  rotto (404) resta «non trovato», che non è una violazione.
  - **Secondo livello** (dalla 0.2). Una sotto-pagina generalizzato, semplice o altra pagina d'accesso che non si
    legge per un errore tecnico (`technical`, segnale `subpage_error`) poteva dare ufficio e recapito. Se l'esito
    sarebbe «candidato» o «non trovato», l'ente diventa `foia_not_decidable` con
    `not_decidable_reason = technical_error:subpage:<tipo>` e l'esito senza l'errore in `outcome_without_errors`.
    Con «conforme» l'esito resta (la sotto-pagina non poteva toglierlo). Documentale e riesame non contano: non
    dicono nulla dell'ufficio. Nella 0.1 l'errore si registrava ma l'esito restava «candidato» o «non trovato».
- **Prove.** Ogni passo registra ruolo, URL, status, URL finale, `trace_sha256` (log curl con il corpo, in
  `archivio/blobs`), `body_sha256`, codice ed errore curl, content-type, Last-Modified. Per registri e moduli si
  archiviano il corpo e una traccia con le sole intestazioni.
- **Limiti per ente e per host** (ENT-R12 ed ENT-R13 di accessociviconline). Al massimo 30 pagine, 10 documenti e
  20 MB per ente e per visita: il limite di 20 MB è per ente, quindi più stretto dei 20 MB per documento della
  spec. Su 403, 429 o CAPTCHA (`host_block_signal`) l'host si ferma per 7 giorni, o di più se Retry-After lo
  chiede. Il blocco è registrato in `lavoro/foia/host-blocks.sqlite` ed è condiviso fra i giri. Ritmo: Pacer
  condiviso (≥ 5 s per IP, ops-pace-0.1), UA del progetto, verifica TLS con completamento AIA.
- **Replay offline** (`crawl replay`, FOIA-M5). Rigioca un giro dalle pagine archiviate, con lo stesso flusso e
  senza rete:
  - nei giri nuovi segue gli hash dei passi;
  - per il pilota foia-pilot-0.1, che non li registrava, cerca la traccia per URL e ora della visita. Una traccia
    precedente vale solo per i server che non mandano Date: lì l'archivio conserva un solo blob per byte identici.
  - Pilota del 1/12 rigiocato con le regole e il flusso di allora (`--flow pilot --rules-ref 815a162`):
    - esiti identici 200 su 200, e così l'URL della pagina dell'accesso civico e lo sha256 della prova;
    - stato del registro identico 192 su 200: gli 8 file del registro non erano stati archiviati dal pilota, e
      ora lo sono;
    - 417 delle 425 pagine sono nell'archivio; le 8 mancanti sono richieste fallite senza risposta.
  - Con le regole foia-0.2 e il nuovo flusso (anteprima senza rete):
    - pilota 0.1 → foia-pipeline-0.1 → foia-pipeline-0.2: conformi 36 → 19 → 19, candidati 79 → 79 → 30, non
      trovati 57 → 37 → 33, non decidibili 28 → 65 → 118;
    - dei 118 non decidibili, 53 lo sono per sotto-pagine non archiviate (49 candidati e 4 «non trovato» con la
      pagina fuori tema) e 24 perché il pilota non scaricò la pagina dell'accesso civico;
    - sotto-pagine elencate 127 su 62 enti: 124 mai scaricate dal pilota (generalizzato 49, semplice 43, altra
      pagina d'accesso 24, documentale 8), 3 lette;
    - registro: 10 «fermo» diventano «data non leggibile» (file più recente non archiviato).

    È un'anteprima: il pilota non apriva le sotto-pagine. I numeri veri vengono dal pilota rifatto dal server,
    `foia-pilot-2026-12b`.
  - **Riproducibilità.** I manifest di universo, giro (`runs[]`) e replay registrano `code`: commit (`git rev-parse
    HEAD`) e file modificati o nuovi della pipeline e degli schemi (`git status --porcelain`). Il replay registra
    anche `rules_commit` (il commit di `--rules-ref`, o quello del codice). L'instradamento del replay
    (`routing.py`) usa sempre le regole del codice corrente, anche con `--rules-ref`: lo dice `routing_rules` nel
    report e nel manifest. Le uscite in `lavoro/foia/runs/*-replay-*` sono rifatte da un commit pulito.
  - **Protezione dei giri.** Il replay scrive solo in un giro di replay (`kind: replay`): rifiuta `--out-run` uguale
    a `--run` o una cartella con `entities.json` o con un manifest di un altro tipo.
  - **Lettura delle tracce e indice per URL** (scostamento dal piano, che chiedeva `core/evidence` di W1-12). Il
    replay legge le tracce con `fetch.from_trace`/`trace_requests` e cerca le pagine del pilota con `UrlIndex`,
    non con `evidence.parse_curl_trace` e `evidence.find_by_url`, perché:
    - deve ricostruire lo stesso dizionario di `checks.curl` (status, URL finale, intestazioni tenute, firme,
      noindex, sha256 del corpo) da cui dipende la misura, che `parse_curl_trace` non dà;
    - cerca l'URL richiesto normalizzato (host minuscolo, porta di default, senza frammento) e deve sapere se la
      risposta aveva l'intestazione Date, per decidere se un blob precedente può essere la stessa risposta;
      `find_by_url` confronta l'URL esatto, anche quello finale, e l'indice non registra Date;
    - legge l'archivio direttamente, senza dipendere dall'aggiornamento a mano dell'indice delle prove.

    Un test confronta `trace_requests` e `from_trace` con `parse_curl_trace` su tracce curl vere (stessi URL
    richiesto e finale, stesso status).
- **Instradamento** (`routing.py`, test a tabella). Catena: ufficio dedicato (G2), poi altro ufficio indicato in
  AT (G3), poi URP indicato in AT o unità organizzativa IPA che si chiama URP (G4), poi domicilio digitale IPA (G5).
  - **ENT-R34.** Una PEC trovata in AT si accetta se è una PEC IPA dell'ente (Mail1-5) o di una sua unità
    organizzativa (dataset SFE del 1/12). Altrimenti serve una precisione tarata sul gold set ≥ 0,7 per quella
    regola; senza taratura resta un'alternativa `needs_review` e la catena prosegue.
  - Enti autonomi senza fonte accettabile: `not_routable`. Accesso semplice: recapito del RPCT dalla pagina,
    altrimenti PEC IPA «alla c.a. del RPCT».
  - Le AOO (G4b) non sono applicate: il dataset non è in locale.
  - Nel replay del pilota con foia-0.2: PEC IPA 169, non instradabili 20, ufficio dedicato 5, URP 4, altro ufficio
    indicato 2.
  - Con le regole foia-0.2.1 (pipeline 0.2 e 0.3, stessi numeri): PEC IPA 169, non instradabili 20, ufficio
    indicato 7, URP 4, ufficio dedicato 0. Con la 0.2.1 il «Responsabile della trasparenza» è `rpct` e non più
    `dedicated` (fra i conformi, dedicati 6 → 0). Fra i 19 conformi i tipi sono rpct 16, protocollo 1, URP 1,
    altro 1, quindi la regola G2 (ufficio dedicato) non instrada nessun ente del pilota.
- **Export** (`export.py`). Scrive solo in `lavoro/foia/runs/<run_id>/export/`, niente va online:
  - **Schema interno** `schemas/civic_access/1.0` (chiavi in inglese, nessun nome di persona) e `datapackage.json`
    Frictionless: `civic_access.json`/`.csv`, `forms.csv`, `changes.csv`.
  - **Export per Accesso Civico Online** `schemas/civic_access_aco/1.0` (`aco/enti.json`, `enti.csv`, `moduli.csv`,
    `moduli/<sha256>.<ext>`, `cambiamenti.csv`). Le chiavi italiane sono un'eccezione dichiarata alla regola dei
    nomi: sono il contratto esterno della spec 0.1 (analisi-spesa-ict #87, § 4), letto da ACO (ENT-R51).
  - **Differenze dalla spec 0.1**, da riportare nelle due spec con l'ok di Fabio (D12):
    - niente `rpct_nome` e `potere_sostitutivo_nome` (D12(ii), ENT-R41);
    - `ufficio_tipo` ha anche `altro`;
    - in più `instradamento_recapito` e `instradamento_motivazione`;
    - niente parquet;
    - «violazione» solo dopo la validazione sul gold set (`violation_validated` nel manifest del giro),
      altrimenti `non_verificabile`;
    - `confidenza` vuota finché non c'è la taratura (ACO allora usa `pec_ipa`, ENT-R52). La confidenza a priori
      delle regole resta nello schema interno (`field_confidence_prior`);
    - struttura: l'export di un giro è il contenuto di `giri/AAAA-MM-GG/` della spec; `ultimo/` (con `LEGGIMI.md`)
      e `cambiamenti.csv` nella radice si compongono solo alla pubblicazione, che non c'è (D8, D12); qui
      `cambiamenti.csv` sta dentro il giro.
  - **Validazione:** `core.contracts` più campi non dichiarati, pattern e intervalli. Anche i risultati del pilota
    0.1 si esportano.
  - **Copertura.** Le righe in errore (eccezioni del codice, `status=error`) non si esportano. `export-manifest.json`
    dichiara `entities_in_universe`, `rows`, `error_rows`, `exported` ed `entities_without_row`, e l'export lo
    stampa: un giro incompleto non esporta meno enti senza dirlo.
  - **`aco/LEGGIMI.md`** (spec 0.1 § 3): giro, date di misura, versioni, copertura, commit del codice, metodo e
    limiti.
  - **Pagine condivise** fra più enti: `shared_page` e `shared_with` (FOIA-16). A chi va l'omissione dipende da
    D12(v).
  - **Cambiamenti fra giri** (`--previous`, FOIA-18).
- **Comandi** (come mxmap.it):
  - `.venv/bin/python -m visibilita_pa.products.foia.crawl universe|run|replay|status`;
  - `.venv/bin/python -m visibilita_pa.products.foia.export --run <run_id> --validate [--previous <run_id>]`;
  - `scripts/foia_run.sh <run_id> [entities-from] [workers]`: universo, attesa dei processi di rete senza Pacer
    condiviso, misura, export.

  Solo il pilota: il giro completo aspetta D8. `crawl universe` senza `--entities-from` (cioè tutto il perimetro)
  si rifiuta senza `--full-run-approved <riferimento al via di Fabio>`, che finisce nel manifest.
- **Limiti dichiarati.**
  - Gold set e richiamo misurato con intervallo: W1-10.
  - Estrazione con modello linguistico sul residuo: W1-8b, non attiva.
  - Telefono solo se è nel blocco dell'ufficio.
  - trasparenza-valutazione-merito.it (FOIA-04): il contenuto della voce «Accesso civico» arriva via JavaScript da
    `data-mainurl` (griglia «papca») e da un portlet wiki. La «ESPORTA CSV» della piattaforma è solo il contatore
    degli accessi alle voci AT, non il contenuto (prova: blob 7c2b4451…, pagina del Comune di Enna del 1/12).
- **Test.** `tests/test_foia_crawl.py`, `tests/test_foia_routing.py`, `tests/test_foia_export.py`. Il replay si
  confronta con tracce curl vere, prese da un server HTTP locale.

## Scoperta della sezione AT dalla home, versione at-discovery-0.2 (1/12/2026, decisione di Fabio; 0.2 dopo il pilota)

Decisione: `decisions/at-discovery-funnel-2026-12-01.md` (scelte 1-13). Pilota, precisione e run completo: in fondo a
questa sezione. Codice: `visibilita_pa/products/at/discovery.py`; lancio: `scripts/at_discovery_run.sh` (datacenter,
L0-L4) e `scripts/at_discovery_l5.sh` (residenziale, di notte). Le versioni dei livelli sotto sono quelle della 0.1;
nella 0.2 ogni livello è `-0.2` per le correzioni elencate in «Revisione 0.2».

- **Regola.** Un ente è «AT non raggiungibile dalla home» solo dopo che **tutti** i livelli dell'imbuto sono falliti.
  Ogni tentativo è registrato in `lavoro/at-discovery/discovery.sqlite` (tabella `attempts`): livello, versione del
  metodo del livello, uscita (`datacenter`/`residential`), ora, secondi, esito, URL d'arrivo, tipo di link, percorso
  dei clic, sha256 del DOM, screenshot.
- **Livelli** (dal più semplice al più costoso; ci si ferma al primo che trova la sezione dalla home):
  - **L0 statico** (`L0-static-0.1`): curl della home con lo User-Agent dichiarato; link per testo, href, title,
    aria-label, alt e nome file dell'immagine (`locate.link_score`); fino a 3 candidati.
  - **L1 statico con conoscenza** (`L1-knowledge-0.1`): URL nell'HTML della home fuori dai link (script, JSON,
    `data-*`, `onclick`) e indirizzi delle piattaforme AT note (raggiungibili dalla home); poi sitemap (robots.txt
    «Sitemap:» o `/sitemap.xml`) e 9 percorsi noti sull'host della home. Questi ultimi provano che la sezione
    **esiste** (`found_not_linked`), non che la home la colleghi: l'imbuto continua.
  - **L2 browser headless** (`L2-headless-0.1`): Chromium di Playwright, DOM dopo JavaScript e rete quieta (max 12 s),
    shadow DOM, iframe della stessa origine; si apre l'href del candidato.
  - **L3 interazione** (`L3-interaction-0.1`): come L2, più il pulsante di consenso del banner dei cookie (CMP note:
    OneTrust, Cookiebot, iubenda, Didomi, CookieYes, Complianz, Bootstrap Italia, Klaro, Usercentrics…, poi
    «Accetta»/«OK» dentro un banner), menu e hamburger aperti, voci di menu sorvolate, scorrimento fino al piè di
    pagina, iframe di altra origine, elementi non link con gestore JavaScript; si fa **clic** sul candidato e si
    segue la pagina nuova (anche `window.open`).
  - **L4 Chrome desktop stealth** (`L4-stealth-chrome-0.1`): Google Chrome vero (canale `chrome`, con finestra sotto
    Xvfb), profilo temporaneo pulito, 1366×768, it-IT, Europe/Rome, UA reale senza «Headless», niente
    `--enable-automation`, patch `playwright-stealth==2.0.3` (`navigator.webdriver`, plugin, mimeTypes, WebGL,
    permessi, client hints); mouse con traiettoria verso il bersaglio, rotella e pause casuali brevi. Motivo:
    i WAF che respingono un Playwright senza patch lasciano passare gli utenti; un fallimento visto solo dal bot
    non è una violazione dell'ente (autorizzazione esplicita di Fabio).
  - **L5 residenziale** (`L5-residential-0.1`): L4 attraverso il tunnel di casa (SOCKS 127.0.0.1:1080, DNS da casa);
    solo 00:00-07:00 Europe/Rome, al massimo 3 connessioni, tunnel provato con una richiesta vera prima di partire e
    prima di ogni ente (se è giù ci si ferma: fail closed). In coda solo gli enti che L0-L4 non hanno risolto.
- **Validazione della pagina d'arrivo.** Un candidato vale solo se la pagina è l'indice di una sezione AT (titolo,
  h1/h2 o briciole con «Amministrazione/Società trasparente» e ≥ 3 sotto-sezioni dell'all. A d.lgs. 33/2013; oppure
  ≥ 5 sotto-sezioni non generiche; oppure host di una piattaforma AT nota e ≥ 2 sotto-sezioni) e non è la home.
  Prove: URL finale, percorso dei clic, sha256 del DOM, DOM (gzip) e, dal browser, screenshot PNG, in
  `lavoro/at-discovery/evidence/` (fuori dal repository pubblico).
- **Ricette.** Per ogni ente e sezione la ricetta più economica che ha funzionato (tabella `recipes`: livello, URL
  di partenza, percorso dei clic, selettore CSS, tipo di link, raggiungibile dalla home sì/no, prima e ultima
  riuscita, fallimenti). La rielaborazione (`replay`) rigioca prima quel livello e, se fallisce, rifà l'imbuto da L0.
- **Esiti per ente.** `found_from_home` (con il livello), `found_not_linked`, `not_found_from_home`,
  `home_unreachable`, `captcha_challenge`, `no_home_url`; più `l5_pending` se la prova residenziale è in coda.
- **Che cosa NON è.** Non è la misura dell'indicizzabilità (art. 9, robots/noindex): le sezioni trovate si misurano
  poi con la mappa AT (`map.py build`, con `discovered` nelle entità) ed entrano come misure aggiunte
  (`tools/at/additions.py`), con `discovery` nella risorsa. Il livello raggiunto è un dato («solo con JavaScript»,
  «solo dopo il banner»), non una violazione. «Non raggiungibile dalla home» non è oggi una violazione nel Monitor.
- **Limiti.** Niente CAPTCHA (`captcha_challenge`), niente login, nessun modulo salvo il consenso ai cookie (quindi
  niente ricerca interna), mai il Chrome condiviso della porta 9223, ≥ 5 s per IP. I percorsi delle piattaforme che
  richiedono un codice cliente (trasparenza-pa.net, Gazzetta amministrativa) si riconoscono solo se la home li
  contiene, non si indovinano.

### Revisione 0.2 (1/12 sera, dopo la verifica a mano del pilota)

Ogni punto corregge un difetto trovato nel pilota (scelte 6-13 della decisione, da confermare da Fabio).

- **Tedesco.** Link «Transparente Verwaltung»/«Transparenz» e sotto-sezioni nella forma tedesca della Provincia di
  Bolzano (`link_score_de`, `SUBSECTIONS`). `locate.link_score` resta solo italiano: lo usano at-map e measure.
- **Lettere accentate perse.** curl decodifica in UTF-8 anche le pagine windows-1252: le sotto-sezioni con «à» o
  dieresi accettano il carattere sostitutivo (prima «Attività e procedimenti» non si riconosceva su quelle pagine).
- **Sezione in un iframe.** Se la pagina d'arrivo non vale ma incorpora un iframe con «trasparen» nell'indirizzo o
  di una piattaforma AT nota, si valida l'iframe; la sezione resta la pagina che lo contiene (`iframe_src`,
  passo `read_iframe` nel percorso). Piattaforme aggiunte: Sogi scuola, GVCC, Asmenet, Robyone, Archimede.
- **Titolare.** Su un altro sito che non sia una piattaforma AT nota la pagina vale solo con il codice fiscale
  dell'ente o una parola distintiva del suo nome (≥ 5 lettere, non generica) nel testo o nell'host
  (`validation.owner`: `same_site`, `platform`, `cf`, `name:<parola>`, `name_not_distinctive`).
- **Piano anticorruzione.** «…corruzione e della trasparenza», «programma triennale per la trasparenza» nel titolo
  non contano come intestazione della sezione.
- **Home che non è la home dell'ente.** Pagina predefinita del server, dominio in vendita o parcheggiato
  (`home_access = placeholder_page`; L1-L4 saltati come con il DNS morto) e pagina senza testo, link, script né frame
  (`empty_page`) danno `home_unreachable`, non «non raggiungibile dalla home».
- **CAPTCHA e codici d'errore.** Un muro che dichiara il CAPTCHA (BitNinja «Visitor anti-robot validation») è
  `captcha_challenge` anche se la pagina è lunga. Ai livelli col browser una home con codice ≥ 400 conta come non
  aperta solo se ha meno di 2.500 caratteri di testo: una home completa servita con 401 si è aperta.
- **Esito dell'ente.** Vale l'ultimo tentativo di ogni livello (la storia resta in `attempts`). L1 non apre la home:
  il suo «non trovato» non basta per dire che la home si è aperta. `discovery recompute --run R` ricalcola esiti e
  coda dai tentativi registrati, senza rete.
- **Coda L5** (`l5_reason`, indicazione di Fabio del 1/12 sera: solo home irraggiungibile o bloccata dal datacenter):
  `home_unreachable:<accesso>` salvo `placeholder_page` e `login_required`, `captcha_challenge`, e
  `candidate_blocked:<accesso>` quando un link AT forte della home (punteggio ≥ 95) è respinto dal datacenter (WAF,
  timeout, 5xx, connessione). Ordine: blocchi prima, link bloccati poi, DNS morti per ultimi.
- **Tunnel.** L5 conta le connessioni tenute dagli altri lavori via casa del progetto (controprova 3,
  cross-pvl-residential 1, ripassi indicepa 1) e non supera 3 in tutto; se un altro lavoro parte, L5 si ferma. Un
  tentativo L5 caduto col tunnel diventa `error` (`tunnel_lost`) e l'ente resta in coda.
- **Meno richieste agli host condivisi** (nessun esito cambia): un candidato per indirizzo a ogni livello; nello
  stesso ente un host che ha appena respinto curl non si riprova a L0-L1; L1 non riscarica gli URL già provati in L0.

### Pilota del 1/12 (run `pilot-2026-12-01`, 180 enti: 150 «non misurati» e 30 controlli con sezione nota)

| esito | 0.1 (consegnato) | 0.2 |
|---|---:|---:|
| trovata dalla home | 153 (L0 123, L2 12, L4 18) | 154 (L0 124, L2 12, L4 18) |
| sezione esistente ma non collegata | 2 | 1 |
| home irraggiungibile | 17 | 16 (di cui 1 segnaposto, 1 vuota) |
| CAPTCHA | 0 | 2 |
| AT non raggiungibile dalla home | 8 | 7 |

651 tentativi e 163 ricette dopo la ripresa. Controlli: 27 trovati dalla home (25 in L0, 2 in L2) e 3 home
irraggiungibili. Mediane per tentativo: L0 6 s, L1 71 s, L2 16 s, L3 39 s, L4 17 s.

**Precisione (verifica a mano, 1/12 sera).**
- *Trovati solo in L4*: 18 su 18 corretti. Sono tutte scuole su trasparenzascuole.it (14) e web.spaggiari.eu (4),
  piattaforme che respingono curl e Chromium headless e lasciano passare Chrome stealth. Per tutte la pagina d'arrivo
  porta il nome dell'ente o il suo codice fiscale (2 screenshot visti). Una sola punta a una sotto-pagina della
  sezione invece che all'indice.
- *Trovati dalla home, tutti i livelli*: la prova del titolare, applicata alle 160 pagine valide registrate, trova un
  solo falso positivo: una federazione sportiva che rimanda a una sotto-sezione AT del CONI. Precisione della 0.1
  152/153 (99,3 %); nella 0.2 nessun falso positivo noto.
- *Sezioni non collegate*: 1 falso positivo su 2 (la pagina del PTPCT 2020-2022 di una ASL), corretto nella 0.2.
- *«AT non raggiungibile dalla home» della 0.1*: 8 casi, 3 corretti. Ipogeo Latina srl non ha link AT; il Collegio
  dei geometri di Crotone ha un link AT rotto (404); il sito IPA di una cooperativa era la pagina di prova di
  AlmaLinux e ora è il sito di un'altra scuola, senza link AT. Poi 1 caso limite: l'ATC Perugia 1 ha una pagina
  «Amministrazione Trasparente» ridotta, con 2 sotto-sezioni. Infine 4 errori dell'imbuto, corretti nella 0.2:
  - un link in tedesco (APSP di Laces, piattaforma GVCC);
  - una sezione in un iframe (CPIA di Fermo, piattaforma Sogi);
  - un dominio segnaposto nell'IPA («nomedominio.com»);
  - una home «Errore connessione all'ente».
  Precisione della 0.1 su questa classe: 3/8.
- *«AT non raggiungibile dalla home» della 0.2*: 7 casi.
  - 3 corretti, come sopra.
  - 3 casi limite di struttura, che non sono violazioni senza una decisione: la pagina ridotta dell'ATC; una
    federazione con il solo menu «Federazione trasparente», senza pagina indice; un confidi con pagine AT parziali.
  - 1 in attesa di L5: una ASL il cui link AT (`documentale…/L190/`) va in timeout dal datacenter.
  Precisione stimata: 3/7 certi, 6/7 se i casi di struttura si leggono come «sezione assente».
- *Home irraggiungibili*: le cause registrate tornano tutte a mano (DNS 5, timeout 4, WAF 1, 5xx 1, connessione 2,
  credenziali 1, segnaposto 1, vuota 1). Nella 0.1 i 2 muri BitNinja erano «home irraggiungibile» invece di CAPTCHA,
  e un 401 con la home completa era «irraggiungibile».

**Limite noto.** Una sezione fatta solo di voci di menu, senza pagina indice, o di poche pagine parziali non supera la
validazione. L'esito resta «non raggiungibile dalla home» e il dettaglio è nei candidati del tentativo. Se diventa
una classe propria lo decide Fabio.

### Run completo e L5

- **Enti** (`discovery targets`, 23.813): i 13.645 AT «non misurati» del Monitor e i 10.168 enti misurati la cui
  sezione non viene dalla home (link PVL, ANAC, rimandi). 1.110 non hanno sito (`no_home_url`).
- **Run** `full-2026-12` dal datacenter, L0-L4, 8 in parallelo, ≥ 5 s per IP, ripartibile su `entity_status`:
  `scripts/at_discovery_run.sh` (log `lavoro/at-discovery/full-2026-12.log`, marcatore `full-2026-12.finished`).
- **L5**: `scripts/at_discovery_l5.sh` sulla coda di tutti i run (log `lavoro/at-discovery/l5.log`).

## Invarianza, coerenza e registro delle versioni, versione invariance-0.2 (2/12/2026; 0.1 del 1/12)

Estende ai metodi in uso la regola (3) in testa a questo file (W1-14). Nessuna misura né classificazione cambia.
- **Registro delle versioni** (`visibilita_pa/core/versions.py`). Una tabella per componente: la famiglia delle sue
  versioni in questo registro, le costanti del codice che la dichiarano (lette senza importare i moduli) e la sezione
  di questo file. La versione corrente di una famiglia è la più alta del Registro delle revisioni.
  `tests/test_versions.py` controlla le due direzioni:
  - ogni versione dichiarata nel codice ha una riga qui;
  - ogni componente dichiara nel codice l'ultima versione registrata, ogni famiglia registrata ha un componente e i
    titoli delle sezioni citano la versione corrente;
  - il `method_version` di un run del Monitor si compone con `versions.run_method_version()` (dalla 0.2):
    - per i dati misurati (mappa AT, PVL livelli 0 e 1, controprova, imbuto) vale la versione scritta dai
      loro ingressi (summary e manifest dei run di misura), anche se il registro è andato avanti;
    - per le regole applicate al build (uffici, link scritti male, catena TLS, albo, stato «confermato da
      casa») vale la versione registrata alla data del build.

    `versions.monitor_method_version()`, con tutte le versioni correnti, vale solo per il dummy e per un run i
    cui ingressi sono misurati col codice di oggi. Un run con dati di novembre non si etichetta con versioni
    che non li hanno prodotti; la 0.1 indicava monitor_method_version() anche per il run reale;
  - `scripts/publish_run.sh`, se il summary non dichiara il metodo, ripiega sulla versione del titolo di
    questo file (AT 1.x): il registro lo segnala come differenza nota.

  Le differenze note stanno in `versions.KNOWN`, con il pacchetto che le chiude, e restano visibili (xfail) finché
  non si chiudono. Una voce con più occorrenze (per esempio due titoli della stessa famiglia) risulta risolta
  solo quando lo sono tutte. Il RUP è un'esclusione dichiarata (nessuna comunicazione), non un componente
  mancante. Quadro: `python -m visibilita_pa.core.versions`.
- **Fixture d'invarianza sui dati reali** (`tests/fixture/invariance/`, `tools/invariance/build_fixtures.py`,
  `tests/test_invariance.py`). Campioni reali di novembre con l'esito del codice del 1/12:
  - 200 URL del PVL livello 1 con tutti i tentativi (classificazione, OONI, regola dei 3 giorni);
  - 100 risorse della mappa AT in 62 enti (stato della sezione, albo e pagine escluse, verdetto per ente, stato nel
    Monitor);
  - 50 righe della controprova residenziale (scala di client, stato «confermato da casa»);
  - i 180 enti del pilota dell'imbuto AT (esito per ente, coda L5);
  - un mini-ingresso di `tools/make_real_data.py` (importato, non modificato) con 14 enti scelti per caso, più le loro
    articolazioni: run.json intero.

  Anonimizzazione: entrano solo i campi letti dalle funzioni (niente IP delle origini, responsabili, recapiti,
  intestazioni, origin_id con nomi); URL, host e codici fiscali sono quelli pubblici degli enti. Sul campione gli
  esiti registrati alla misura coincidono con quelli del codice di oggi. Il mini-ingresso riproduce le schede dei
  suoi 15 enti del run.json del 1/12, identiche campo per campo in 14 casi su 15. Nel quindicesimo (80002690487)
  cambia la piattaforma: il Monitor raggruppa in «other_third_party» le piattaforme con meno di 10 enti misurati,
  e nel mini-run toscana.it è fra queste.

  Come per attesi.json, gli attesi si rigenerano solo con un cambio di metodo dichiarato qui, nello stesso commit
  (`build_fixtures.py freeze --reason "<versione>: <motivo>"`). Dalla 0.2:
  - `freeze` ed `extract` rifiutano codice non committato in `visibilita_pa/` o `tools/`: si congela da un
    checkout pulito, oppure con `--allow-dirty`, che registra i file modificati;
  - ogni voce della storia del manifest dice motivo, commit e file non committati (`code`) e le versioni lette
    dal codice. Le voci precedenti registrano le versioni dell'albero di lavoro (`history_note`);
  - nelle classifiche degli articoli si riordinano solo i pareggi, per host dentro ogni gruppo con gli stessi
    conteggi. L'ordine principale resta quello di make_real_data, quindi un suo cambio si vede; la 0.1
    riordinava tutta la classifica.

  L'ordine dei pareggi di make_real_data non è riproducibile: `cig_links` usa SELECT DISTINCT senza
  ORDER BY su 2 thread di DuckDB.
- **Controllo di coerenza dei numeri** (`tools/check_coherence.py --report`, come mxmap.it). Confronta:
  - run.json: somme per classe, note, fonti, versioni;
  - cubo delle esenzioni: famiglie, livello 0, Monitor;
  - manifest dei run pubblicati: sha256, metodo registrato, commit, LATEST;
  - FINALIZATION, hub, pagine pubbliche e Monitor interno.

  Ogni discrepanza è «nuova» oppure «nota», con il pacchetto che la chiude. Pagina RUP, stato delle notifiche e
  rendiconto ANAC sono «esclusi per decisione» («nessuna comunicazione», Fabio 1/12) e non risultano mai mancanti.
  Lo strumento esce con 0 solo se tutto è coerente.

  Dalla 0.2 una discrepanza non sparisce in silenzio:
  - un'affermazione attesa che non si trova più in una pagina esistente (dicitura cambiata) è «nuova», anche
    se la voce è nota;
  - una voce nota che nessun controllo emette più è segnalata come da togliere.

  I DB dei lavori si aprono solo in lettura (`mode=ro`, anche dentro `countercheck.items()`) e solo come il
  loro proprietario (mxmap.it): da un altro utente quelle letture si saltano e il rapporto lo dice.
- **Test e CI.** I `tmp_path` dei test stanno in `lavoro/.pytest/auto-<utente>-<pid>` (`tests/conftest.py`), mai in
  /tmp; il comando dei pacchetti resta `--basetemp=lavoro/.pytest/<pacchetto>`. La CI (`.github/workflows/tests.yml`)
  esegue la suite a ogni push con Chromium di Playwright, quindi anche i 9 test del browser che sul server, per
  l'utente ubuntu, si saltano. Con `VPA_REQUIRE_BROWSER=1` (dalla 0.2) un test del browser saltato perché
  mancano Playwright o Chromium fa fallire la CI.

## Indice delle prove, versione evidence-index-0.2 (1/12/2026, pacchetto W1-12)

Le misure registrano lo sha256 del corpo (`sha256_corpo`, `page_sha256`, `robots_sha256`, `home_sha256`, …), non quello
della traccia che `checks.curl` archivia in `archivio/blobs` (gap AT-08, PUBLIC-11, FOIA-14). L'indice ricostruisce il
collegamento all'indietro, offline e senza rete (`visibilita_pa/core/evidence.py`, `tools/evidence/build_index.py`).
Nessuna misura né classificazione cambia; `store_blob` resta com'è.
- **Che cosa legge.** Ogni file dell'archivio, con la verifica che il nome sia lo sha256 del contenuto. I tipi sono:
  - traccia di `checks.curl`: stderr di `curl -v`, separatore `@@CORPO@@`, corpo troncato a 3.000.000 di byte;
  - dump HTTP e HAR di `probes.extended`;
  - blob grezzo, cioè il corpo stesso.

  Dalla traccia si leggono URL richiesto, URL finale dopo i redirect, status di ogni passo, User-Agent, IP, codice ed
  errore di curl, Content-Type.
- **Chiavi.** Lo sha256 dei byte del corpo e, quando è diverso, lo sha256 del testo decodificato in UTF-8 con
  sostituzione (`text_sha256`). Il secondo è l'impronta che `map.fetch_robots` registra per robots.txt.
- **Run.** I DB e i file di misura si leggono in sola lettura: mappa AT con le copie di sicurezza, `additions` e
  `changes`, imbuto, accesso civico (pilota e, dalla 0.2, i giri della pipeline in `lavoro/foia/runs/<run_id>/`),
  censimento 1.2 e beta. Per ogni sha256 citato si registrano fonte, run, chiave, elemento e ts.
- **Legame fra traccia e run.** Le misure registrano lo sha256 del corpo, non quello della traccia (finché W1-2 non
  aggiunge `traccia_sha256`). Il legame è quindi per corpo: tutte le tracce con lo stesso corpo portano gli stessi
  run. Ogni run dice che cosa cita (`via`):
  - `blob`: proprio quella traccia (`traccia_sha256` del censimento, `trace_sha256` dei giri dell'accesso civico),
    o il blob grezzo che è il corpo stesso (HTML del browser);
  - `body`: lo sha256 dei byte del corpo;
  - `text`: lo sha256 del testo UTF-8 (robots.txt).
- **Scelta della traccia.** Lo stesso corpo (per esempio un robots.txt invariato) sta in molte tracce: il robots
  88fdea8f… di trasparenza-pa.net è in 17, e senza ts la traccia della misura non è la prima. Con
  `find_trace(sha, at=ts)` le tracce si ordinano per distanza fra la mtime del blob (scrittura, cioè richiesta) e il
  ts della misura.
  - Si passa il ts completo della misura: per la mappa AT il `ts` della riga.
  - `measured_on` di run.json è solo la data UTC. Dalla 0.2 è accettata e vale come l'intero giorno UTC: tutte le
    tracce del giorno sono a distanza 0 e restano in ordine di mtime.
  - Uno scostamento (`+01:00`) si converte in UTC, un ts senza scostamento è UTC. Nella 0.1 la data sola dava un
    errore e lo scostamento era ignorato (un'ora di errore).
  - Un ts o un prefisso non validi danno un errore esplicito anche dalla riga di comando (codice 2).
- **Aggiornamento.** Incrementale per mtime delle cartelle foglia `ab/cd` e ripartibile; si esegue come mxmap.it.
  `--stats` riporta la copertura dell'archivio e la quota ritrovata degli sha256 di run.json.
- **Dove sta.** `lavoro/evidence/body-index.sqlite`, fuori da git. Il contenuto dell'archivio non si pubblica:
  pubblicarlo è una decisione di Fabio.
- **Copertura al 1/12, 22:45Z (0.2).**
  - Archivio: 94.607 blob, cioè 92.728 tracce e 1.879 HTML grezzi. Nessun dump né HAR: le prove della beta stanno
    nell'archivio di analisi-spesa-ict. Errori d'integrità 0, corpi troncati 117.
  - Riferimenti ai run 107.471. Dei giri dell'accesso civico, 2.392 sha256 citati, tutti nell'archivio.
  - run.json (`2026-11-review`), `page_sha256`: 12.337 su 12.344 ritrovati (99,94%). I 7 mancanti sono corpi oltre
    3 MB: la traccia c'è, troncata, e si trova per URL.
  - run.json, `robots_sha256`: 11.124 su 11.124 (100%); 4 valori distinti si ritrovano solo con `text_sha256`.
- **Limiti.**
  - I corpi oltre 3 MB non sono verificabili per sha256.
  - DOM e screenshot dell'imbuto (`lavoro/at-discovery/evidence/`) e i file del registro dell'accesso civico non
    sono nell'archivio.
  - Le tracce senza connessione hanno solo l'host, non l'URL.

## Scala di confidenza e doppia statistica, versione confidence-0.3 (15/12/2026, link PVL senza host accessibile confermati; confidence-0.2 del 2/12, decisione di Fabio su D1 e D2; confidence-0.1 del 10/11, approvata con D1)

- **Decisione.** Fabio, 2/12/2026 (`decisions/fabio-answers-2026-12-02.md`, schede D1 e D2): «doppia statistica sia
  con confermato che non conformità candidata, però anche la spiegazione di come verificare la non conformità
  candidata». Nessuna delle opzioni A/B/C di D1 da sola: ogni numero di testa mostra due cifre.
- **Scala (confidence-0.1, `core/confidence.py`).** Il livello non si misura: è una funzione pura dei campi che i run
  registrano già (esito, `ko_days`, conferma, blocco attivo, controprova). `confirmed` = riprodotto secondo la regola
  del suo tipo; `measured` = una misura diretta completa, conferma non ancora maturata; `candidate` = una sola
  origine, inferenza o fonte non probativa; `unknown` = non decidibile, mai una violazione.
- **Le due cifre (confidence-0.2).** In ogni numero di testa AT e PVL del Monitor pubblico (riquadri della
  panoramica, tabella per classe, pagina Violazioni, tabelle per regione e per categoria, scheda ente, elenchi degli
  enti) stanno affiancate, **mai sommate**:
  - **«confermato»**: livello `confirmed`;
  - **«non conformità candidata»**: violazione di livello `measured` o `candidate`, non ancora confermata. Ogni cifra
    candidata porta alla pagina pubblica «Come verificare» (`verifica.html`), che per ogni tipo dice che cosa aprire,
    che cosa guardare, quale esito conferma e quale smentisce.
- **Link PVL senza host accessibile (confidence-0.3).** Fabio, 15/12/2026 (`decisions/fabio-answers-2026-12-15.md`):
  «se l'host non è accessibile, significa che non è possibile fare un controllo automatizzato della trasparenza e
  quindi è una violazione». I difetti letti dal testo del link pubblicato (scritto male, host interno, refuso
  dell'host, dominio .gov.it scaduto; esiti `invalid_link_syntax` e `invalid_link_host`) sono di livello
  `confirmed`; il tipo del difetto ne dice la motivazione.

  In `run.json`: blocco `headline` (`at` e `pvl`, `confirmed` e `candidate`), campi `confirmed` e `candidate` per
  classe in `violations`; `confidence.split()` e `confidence.public_figure()` le calcolano.
- **«Confermato» per l'AT (D1, punto b).** Robots, noindex e WAF: una seconda misura concorde a ≥ 60 minuti (METODO
  1.2.0). Esiti di rete e blocchi per IP: 3 giorni UTC diversi (1.3.0) più la controprova da casa. È la regola di
  METODO, adottata al posto dei «≥ 3 misure in giorni diversi» di SPECIFICA §5.4. Oggi la mappa AT di novembre è un
  solo passaggio dal server: è confermato solo il blocco ai datacenter visto dalla controprova (733 enti); il
  ricontrollo at-map-0.4 (W1-2) porterà gli altri esiti a «confermato» quando entra nel Monitor (W2-2).
- **«Confermato» per il PVL.** C2/C3 irraggiungibile: KO dal server e KO anche dalla controprova da casa (regola
  `pvl-home-check-0.2`, sotto; l'unica eccezione scritta resta il TLS non valido confermato su 3 giorni). C1-bis, C1 e
  link scritti male sono letture del mirror ANAC, livello `measured`: entrano solo come non conformità candidate.
- **C1-bis e C1 (D2, proposta A).** Fra le violazioni entrano **solo** i CIG `candidate_non_compliance` dello stato
  per CIG delle esenzioni (`esiti/pvl-exemptions/2026-12-01/cig_status.parquet`, W1-4, stati proposti). Esenti per
  interpretazione, non decidibili e difetto di sistema sono una riga informativa (`c1_info`), mai una violazione, fino
  alla validazione legale (R2.5). Senza il file dello stato per CIG nessun C1-bis/C1 è contato. Le letture grezze
  restano nella scheda ente e nella nota del perimetro.
- **Elenco verificabile per ente.** `make_real_data` scrive `build/real/cases.csv.gz`, un CIG con violazione per
  riga: `entity_id`, `office_cf` (articolazione, se il CIG è di un ufficio aggregato), `cig`, `figure`
  (`confirmed`/`candidate`), `code` (classe), `violation_type` (codice stabile: `pvl_notice_missing`,
  `pvl_link_missing`, `link_unreachable`, `invalid_link_*`), `detail` (esito del livello 1, sottotipo
  `malformed_kind` o famiglia delle esenzioni) e `link`. Il sito lo divide in `enti/<cf>-cig.csv`, collegato dalla
  scheda dell'ente. Sono dati di fonte pubblica (mirror ANAC), senza RUP né nomi di persona.
- **Indicizzazione (D9).** Dal 2/12/2026 le pagine pubbliche non portano più `<meta name="robots" content="noindex">`
  (generatori: `dashboards/build.py`, `tools/build_hub.py`, dashboard PVL livello 1, accesso civico, controprova,
  estensione di IndicePA) e Caddy non manda più `X-Robots-Tag`. Restano tutte pubbliche.
- **Numeri del Monitor al 2/12/2026** (run `2026-11-review`, ingressi di novembre, controprova al 2/12 mattina):
  - AT, enti con sezione non in regola: **733 confermati**, **1.167 non conformità candidate** (1.156 non
    indicizzabili e 11 solo a browser, un passaggio dal server);
  - PVL, CIG con violazione: **93.758 confermati** (C2/C3 KO anche da casa: 62.403 di rete, 22.441 TLS, 5.448
    HTTP, 3.466 di accesso), **253.636 non conformità candidate**: C1-bis 59.114 e C1 48.697 (107.811 su 756.168
    letture; 648.357 esenti, non decidibili o difetto di sistema), C2/C3 in attesa della controprova 121.955 (40.513
    di rete, 81.442 HTTP), link scritti male 23.870 (malformati 17.648, refusi 3.573, host interni 2.436, .gov.it
    scaduti 213).
  I numeri cambiano a ogni rigenerazione con la controprova in corso; quelli di ogni run stanno in `run.json`.

## Stato «confermato da casa» degli URL PVL, versione pvl-home-check-0.2 (2/12/2026, decisione di Fabio su D15; 0.1 del 1/12)

- **Decisione.** Fabio, 2/12/2026, D15 proposta A: nessuna eccezione per gli esiti HTTP «indipendenti dall'origine»
  (404, altri 4xx che non sono di accesso, login richiesto, soft-404, redirect senza fine). Si confermano solo da
  casa, come ogni altro C2/C3, con la loro fonte della controprova (`pvl-level1-http*`, lista
  `lavoro/residential/sources/pvl-level1-http-2026-12.csv` di pvl-L1-0.4) e il campione già approvato il 24/11, 2 URL
  per host: l'esito del campione vale per l'host, con la stessa regola degli esiti di rete. L'unica eccezione scritta
  resta il TLS non valido (REVIEW §7.1). Alcuni «404» e «login» sono risposte del WAF al datacenter (Difesa, Seeweb).
- **Regola per URL** (`products/pvl/home_check.py`, la stessa per il Monitor e per la dashboard PVL livello 1):
  - esito di rete confermato su 3 giorni dal server: `ko_confirmed` se KO da casa (l'URL o il campione del suo host
    nelle fonti interne), altrimenti candidato (invariato dalla 0.1);
  - esito HTTP indipendente dall'origine: `ko_confirmed` se KO da casa (l'URL, o il campione del suo host nella lista
    `pvl-level1-http*`), `datacenter_blocked` o `ok` se passa da casa, altrimenti **candidato**
    (`ko_confirmed_residential_pending`), qualunque cosa abbia detto il server nelle misure successive. Vale anche per
    un KO di rete «non riprodotto» il cui esito finale è uno di questi: nella 0.1 contava «ok»;
  - risposta di accesso (WAF, CAPTCHA, pagina vuota, 401/403/429; fonte `pvl-level1-access`): `ko_confirmed` solo se
    la controprova ha visto KO **l'URL stesso**, senza inferenza dal campione dell'host (la risposta di un WAF può
    dipendere dal percorso e dal client); altrimenti `ko_pending`, non una violazione, come nella 0.1;
  - TLS non valido confermato su 3 giorni: `ko_confirmed` (eccezione scritta); catena incompleta via AIA: raggiungibile
    con avviso (tls-aia-0.1).
- **Fonti lette.** `pvl-level1`, `pvl-level1-access`, `pvl-level1-tls-waf` (gruppo interno, campione per host comune)
  e ogni lista `pvl-level1-http*` (gruppo a sé, residential-countercheck-0.2).
- **Effetto al 2/12** (Monitor, CIG): i C2/C3 confermati passano da 85.045 (stessa controprova, regola 0.1) a 93.758
  con 3.466 CIG di accesso KO anche da casa e 5.448 HTTP con l'URL già provato da casa, al netto dei CIG che ora hanno
  il tipo dei link scritti male; i candidati da 51.572 a 121.955 con 81.442 CIG HTTP in attesa della controprova. La
  lista HTTP entra nella controprova nel tetto notturno di D8(g) (W1-1).

## IndicePA arricchito, versione indicepa-enriched-1.0 (2/12/2026, primo rilascio mensile, issue #4)

Decisioni di Fabio del 2/12/2026: rilascio mensile «molto arricchito» (temi 1-10 dell'issue #4), sincronizzazione con
versioni e poi convergenza, transparency-monitor fonte canonica della sezione AT, nomi di persone già pubblici
all'origine pubblicati per intero con fonte e data, licenza dell'insieme CC BY-SA 4.0 con le parti OSM (ODbL) in un
file separato. Nessuna misura né classificazione del Monitor cambia: il rilascio **unisce** file già pubblicati.
- **Ingressi** (`tools/indicepa_enriched/inputs.json`): solo file pubblicati o versionati dei progetti, con sha256 e
  commit calcolati a ogni giro (IndicePA dal mirror content-addressed di analisi-spesa-ict; run di indicepa-expand,
  mappa degli uffici, legacy-govit e `run.json` del Monitor; ambito soggettivo, società ICT, PEC, destinatari
  dell'accesso civico, giro art. 9 del 3/11, indisponibilità, SIOPE di analisi-spesa-ict; dataset, esclusioni L6 e
  geocodifica di mxmap.it). Nessuno script scrive negli altri repository.
- **Chiave**: CF dell'ente; `ipa:<codice>` per i codici IPA senza CF. Il **ponte CF ↔ codice IPA** (`cf_ipa_bridge.csv`)
  ha una riga per coppia e fonte: Enti di IndicePA (V), CF delle unità SFE con UO (V), mappa degli uffici e
  indicepa-expand (V se SFE, altrimenti dal livello del run), destinatari dell'accesso civico, abbinamenti per dominio o
  nome dei codici mxmap.it assenti dal dump (candidato).
- **Valori** (`values.csv.gz`): una riga per valore con progetto, ingresso, riferimento puntuale, data, livello e
  versione del metodo. Livelli: V verificato su fonte primaria; R dedotto o misurato automaticamente («measured»);
  candidato («candidate», euristiche, motori di ricerca, LLM).
- **Scelta e conflitti**: in `entities.csv` vale il livello più alto, poi l'ordine dei progetti per campo; per il sito
  vale prima il progetto. I conflitti si cercano fra progetti (IndicePA esclusa) su sito (host), sezione AT (host),
  esito art. 9 (solo fra accessible, blocked_robots, noindex, blocked_waf), categoria art. 2-bis, ente padre e regione;
  le regole sono in `conflict_rules.csv` e restano proposte finché Fabio non decide.
- **Discrepanze con IndicePA** (`ipa_discrepancies.csv`): ente mancante (indicepa-expand incluso), dominio del sito
  inesistente (D1), sito .gov.it scaduto, «Comune» che non è un comune, sito o PEC assenti in IndicePA e trovati da un
  progetto; ogni riga ha evidenza, livello, raccomandazione e metrica.
- **Riproduzione**: `nice .venv/bin/python tools/indicepa_enriched/build.py --release AAAA-MM [--inputs-dir DIR]`;
  `--check` rigenera e confronta gli sha256 di CSV e JSON. I consumatori dichiarano la versione usata;
  `tools/indicepa_enriched/check_consumers.py` segnala chi è indietro (`consumers.json`).

## Sezioni AT con certificato TLS non valido, versione at-tls-0.1 (7/12/2026, decisione di Fabio)

> «se tls non va dobbiamo segnarlo ma dobbiamo comunque vedere se la sezione AT ci sia» (Fabio, 7/12/2026)

Fino alla 0.1 una sezione trovata dall'imbuto ma servita con un certificato TLS non valido restava «non misurata»:
la mappa la leggeva con la verifica del certificato e si fermava. Dalla 0.1 (`tools/at/tls_sections.py`):

- **diagnosi per host** (`tools/tls_recheck.py --at-runs …`): scaduto, di un altro nome, catena non verificabile,
  autofirmato, handshake fallito, catena incompleta (avviso tecnico, decisione del 1/12), tornato valido;
- **lettura oltre il certificato** (curl `-k`, come chi accetta l'avviso del browser); se l'handshake fallisce anche
  così (es. «dh key too small»), una seconda lettura con `DEFAULT@SECLEVEL=0`, registrata come `weak_handshake`;
- **decide il browser**: il difetto si segnala solo se Chrome vero (Chrome condiviso, un URL per host) rifiuta la
  pagina con un errore di certificato o di TLS, cioè se chi visita vede l'avviso. Verifica del 7/12: la piattaforma
  di Gazzetta Amministrativa offre solo DHE con chiave corta, curl rifiuta, Chrome apre la pagina (200): avviso
  tecnico, non difetto; un certificato di un altro nome dà `ERR_CERT_COMMON_NAME_INVALID`: difetto;
- la pagina vale come sezione solo se passa `validate_landing` dell'imbuto, prova del titolare compresa; poi
  robots.txt della home e dell'host della sezione (letti allo stesso modo) e noindex, come nella mappa;
- **stato del Monitor `at_tls_invalid`** («presente, ma con certificato TLS non valido»): sezione presente e
  indicizzabile ma con un difetto TLS vero. Se robots o noindex la bloccano lo stato resta `at_not_indexable`, con il
  difetto TLS fra i segnali (`tls_defect`). Catena incompleta e certificato tornato valido sono solo un avviso
  tecnico (`tls_notice`) e lo stato è quello dell'indicizzabilità. Una sola misura: «non conformità candidata»;
- le sezioni entrano nel Monitor come misure aggiunte (`additions-2026-12.jsonl`, label `at-tls-2026-12`).

Norma indicata in via provvisoria: art. 9 c.1 d.lgs. 33/2013 e Raccomandazioni AgID sul TLS; da confermare.

## Sito istituzionale chiesto alle LLM, versione llm-site-0.1 (7/12/2026, decisione di Fabio)

> «725 senza sito chiedilo alle LLM nei browser» (Fabio, 7/12/2026)

Per gli enti senza sito in IndicePA ancora senza misura AT (`tools/llm_countersearch/run.py sample-nosite`), una LLM
per ente, a rotazione fra ChatGPT, Qwen, Claude, Grok e Mistral nel Chrome condiviso (`ask --one-per-case`; una
seconda LLM sui casi senza proposta con `--retry-missing`), cerca il sito istituzionale e la sezione AT. Le regole
sulla cronologia delle LLM restano quelle del 5/12 (chat temporanea o cancellata, un filo per tipo per Grok e Qwen).
La risposta è solo una pista: la home dell'host proposto diventa un ingresso alternativo dell'imbuto (`export-sites`,
poi `discovery alt-entries --extra-candidates … --extra-only`, fonte `llm_site`) e la sezione vale solo se passa la
validazione di sempre, prova del titolare compresa; la sezione proposta si verifica anche direttamente (`verify`).

## Sezioni respinte a ogni client automatico ma aperte da Chrome, versione at-browser-0.3 (9/12/2026, T-004)

La mappa misura con la scala dei client del server (bot dichiarato, UA da browser, Chromium headless) e, per una
parte, da casa. Per 901 enti non misurati la sezione trovata dall'imbuto risponde 403 con firma WAF a tutti i gradini
(da casa compresa, dove provata): restava `waf_blocked`, cioè «non misurata». L'imbuto però l'ha aperta e validata con
Chrome vero (L2-L4; DOM e screenshot archiviati, sha256 in `attempts`). `tools/at/browser_sections.py` usa quel
tentativo come prova che un browser la apre (stesso ente, stesso URL normalizzato): la sezione è viva, il client che
passa è `chrome_real`, i verdetti di indicizzabilità restano quelli misurati e lo stato è quello della scala dei
client (A3): **«accessibile solo a browser»** (`at_browser_only`), o «non indicizzabile» se a decidere è il robots.
`blocked_waf_ip` senza seconda origine resta una non conformità **candidata** (confidence-0.2). Senza tentativo del
browser corrispondente la sezione resta non misurata. Misure aggiunte con label `at-browser-2026-12`.

Primo giro (8/12): 717 sezioni con la prova del browser, quasi tutte scuole su due piattaforme:
`www.trasparenzascuole.it` (521; il robots.txt della sezione blocca anche Googlebot) e `web.spaggiari.eu` (188).

**0.2 (8/12/2026): prova da casa dell'imbuto.** Le sezioni che l'imbuto ha trovato solo dalla linea di casa (L5,
Chrome via tunnel residenziale) e che la mappa dal server non raggiunge (timeout, WAF, errori di rete:
`--l5-map at-l5-2026-12`) sono **bloccate ai datacenter** (`at_datacenter_blocked`) con la prova L5 (DOM e screenshot,
sha256) al posto della controprova completa; per questo restano una non conformità **candidata** (`inferred`), finché
la controprova (`residential-countercheck`) non le rilegge. Primo giro: 861 sezioni (label `at-l5home-2026-12`); le
408 raggiungibili dal server entrano come misure normali (label `at-l5-2026-12`).

**0.3 (9/12/2026): controprova da casa delle sezioni KO dal server.** Con la linea di casa aperta tutto il giorno
(Fabio, 9/12: «usa la linea di casa H24») le sezioni degli enti AT non misurati che nella mappa dal server danno WAF,
timeout, connessione chiusa, 5xx o rate limit si rileggono da casa con la stessa scala dei client
(`tools/at/l5_countercheck.py --targets`, `map.residential_countercheck`, slot del tunnel). Accettata da casa e
respinta dal server: **bloccata ai datacenter** confermata (`browser_sections.py --homecc-targets`, label
`at-homecc-2026-12`). Bloccata anche da casa o irraggiungibile: resta non misurata. Primo giro: 792 sezioni di 593 enti.

## Conferme del ricontrollo nel Monitor (8/12/2026, W2-2, gap AT-03)

Le conferme del ricontrollo confermabile della mappa (at-map-0.4, `lavoro/at-map/recheck-<run>.sqlite`, tabella
`confirmations`) entrano nel Monitor (`make_real_data.load_recheck`, `recheck_state`): per ogni sezione con
`section_confirmation = confirmed` (≥ 60 minuti fra due misure per robots, noindex e WAF; 3 giorni UTC per gli esiti
di rete) lo stato della sezione è quello confermato e il livello di confidenza è `confirmed`. Una sezione confermata
«non più viva» esce dal calcolo dello stato. `server_confirmed` (serve la controprova da casa), `measured` e
`ko_provisional` non cambiano la misura. Primo uso: run `2026-12` (finito il 7/12) e `2026-12h` (in corso): enti AT
non conformi confermati da 732 a 2.944; 78 dei vecchi «solo a browser» (difetto AT-18) tornano in regola.

## Imbuto di conferma dei negativi AT, versione at-confirm-0.1.4 (8/12/2026, D7, ROADMAP R14.3)

> D7 è una violazione, ma [...] imbuto con ricontrollo di tutti i menu, tutti link, fatto in JavaScript, e ultima
> istanza uno screenshot della pagina completa con analisi del testo visibile (Fabio, 7/12/2026)

`tools/at/confirm_negatives.py`, sugli enti «non trovata dalla home» ancora senza misura, dalla stessa home
dell'imbuto: (1) Chromium come L3, consenso dei cookie, clic su **ogni** interruttore di menu visibile (al più 20) e
passaggio del mouse su **ogni** voce di navigazione (al più 40), scorrimento fino in fondo; (2) estrazione di **tutti**
gli elementi cliccabili (anche shadow DOM e iframe dello stesso sito) e, fra questi, quelli che richiamano la
trasparenza con una regola più larga di quella dell'imbuto (`trasp|transp|anticorr|33/2013|d.lgs. 33`): ognuno (al
più 8) si apre e si valida con `validate_landing`, prova del titolare compresa; (3) screenshot della pagina intera
(archiviato, sha256), testo visibile e OCR dello screenshot (tesseract ita+eng) alla ricerca di «trasparen…».
Esiti: `found_section` (bug dell'imbuto, ticket), `text_hit` (la parola c'è ma nessun link valido: revisione a mano),
`confirmed_negative` (il negativo regge; resta la soglia di persistenza di D7), `home_unreachable`, `captcha`, `error`.
0.1.1: la pagina di un candidato si rilegge fino a 3 volte a 4 s di distanza (elenchi caricati dopo, es. «Caricamento...»);
i casi `text_hit` della 0.1 si rifanno con la 0.1.1.
0.1.2: per ogni pagina provata si registrano intestazione AT, sottosezioni, prova del titolare e titolo (stato «senza struttura», decisione dell'8/12).
0.1.3: su una piattaforma AT nota la pagina vale solo se nomina l'ente (metà delle parole distintive del nome): sette enti fuori IndicePA con il sito del fornitore come home finivano sulla pagina dimostrativa `patrasparente.it/demo.php`.
0.1.4: la regola del nome vale per ogni pagina, non solo sulle piattaforme note (la «home» di quei sette enti è il sito del fornitore, quindi la prova del titolare passava).
**Stato «presente, ma senza la struttura obbligatoria»** (`at_unstructured`, decisione di Fabio dell'8/12): per gli
enti `text_hit` la pagina provata con intestazione AT, titolo o testo del link «Amministrazione/Società/Ente
trasparente», risposta < 400, che nomina l'ente e ha **meno di 3** sotto-sezioni dell'all. A (pagine TARI escluse) è
una pagina AT senza struttura: si misura con la mappa (`discovered_via = unstructured_page`) e lo stato è
`at_unstructured` anche se robots o noindex la bloccano (i motori bloccati restano fra i segnali). Con 3 o più
sotto-sezioni ma prova del titolare fallita è invece una sezione vera su una piattaforma non nota (bug, T-005).
Primo giro: 115 enti «senza struttura», 38 sezioni trovate, 23 sezioni complete scartate dalla prova del titolare.

## Registro delle revisioni
| versione | data | cambiamento |
|---|---|---|
| at-discovery-0.2 (L0-L5 0.3.1, home e rotte) | 2026-12-09 | T-005, verifica dei 38 casi trovati dal D7 (31 ora trovati dall'imbuto): nella validazione «mai la home stessa» le rotte delle pagine a una via (`#!amministrazione-trasparente`, `#/…`) sono pagine distinte dalla home; la home di IndicePA che è già la pagina dell'ente su una piattaforma AT nota (con percorso o query, intestazione AT) vale come sezione |
| at-browser-0.2 | 2026-12-08 | sezioni trovate da casa (L5) e KO dal server: bloccate ai datacenter con la prova L5, non conformità candidata |
| at-discovery-0.2 (L0-0.3, L2-L5 0.3, regola larga) | 2026-12-08 | T-005: i link si raccolgono e si provano anche con la regola larga dell'imbuto di conferma (`trasp|transp|anticorr|33/2013|d.lgs. 33` in testo, attributi, indirizzo e nome dell'immagine), con punteggio basso (40): dopo i link chiari, e valgono solo se la pagina passa la validazione |
| at-discovery-0.2 (piattaforme, 8/12) | 2026-12-08 | T-005: nuove piattaforme AT note per la validazione (urbi.it, pa33.it, enti33.it, onlinepa.info, harnekinfo.it, tisviluppo.net, comuneweb.it, aprilascuola.provincia.tn.it) |
| at-confirm-0.1.4 (stato at_unstructured) | 2026-12-08 | nuovo stato del Monitor «presente, ma senza la struttura obbligatoria» per le pagine AT con meno di 3 sotto-sezioni dell'all. A (decisione di Fabio) |
| at-confirm-0.1.4 | 2026-12-08 | la pagina trovata deve nominare l'ente su ogni sito |
| at-confirm-0.1.3 | 2026-12-08 | sulle piattaforme AT note la pagina deve nominare l'ente (falsi positivi `patrasparente.it/demo.php`) |
| at-confirm-0.1.2 | 2026-12-08 | registrati intestazione, sottosezioni, titolare e titolo delle pagine provate (stato «senza struttura») |
| at-confirm-0.1.1 | 2026-12-08 | il candidato si rilegge fino a 3 volte (elenchi caricati dopo); rifacimento dei `text_hit` |
| at-discovery-0.2 (L0-static-0.3, L1-knowledge-0.3) | 2026-12-08 | dall'imbuto di conferma D7: i candidati con certificato TLS non valido si leggono comunque oltre il certificato (registrato in `tls_bypass`), non solo quando lo è la home; l'handshake con chiave DH corta si riprende come nella mappa (`weak_handshake`, T-004) |
| at-confirm-0.1 | 2026-12-08 | imbuto di conferma dei negativi AT «non trovata dalla home» (D7): tutti i menu, tutti i link in JavaScript, screenshot con testo visibile e OCR |
| at-browser-0.3 | 2026-12-09 | controprova da casa (linea H24) delle sezioni KO dal server degli enti AT non misurati: accettate da casa → bloccate ai datacenter confermate (label `at-homecc-2026-12`) |
| at-map-0.4.2 | 2026-12-09 | T-005: il link della home al testo della legge (normattiva.it, gazzettaufficiale.it, eur-lex) con etichetta «Amministrazione trasparente d.lgs. 33/2013» non è più preso come sezione AT (era misurato come sezione conforme su alcune pagine di piattaforma) |
| at-confirm-0.1.4 (classe at_missing) | 2026-12-15 | T-008 R5: la classe «sezione AT irraggiungibile, assente o introvabile dalla home» ha i suoi numeri: enti che l'imbuto di scoperta non trova a nessun gradino (`not_found_from_home`) e senza una sezione nota da altre vie (stato `at_not_measured`), tutti candidati; diventano violazione confermata solo dopo l'imbuto di conferma sui negativi (D7). Prima la classe era «non misurata» senza cifre |
| at-map-0.4.1 | 2026-12-08 | ripresa dell'handshake TLS con chiave DH corta (SECLEVEL=0, certificato verificato) nelle nuove misure della mappa (T-004) |
| tls-aia-0.2 | 2026-12-08 | host TLS che curl non verifica ma Chrome vero apre senza errori: avviso tecnico come la catena incompleta, non violazione (PVL L1) |
| at-map-0.4 (conferme nel Monitor, 8/12) | 2026-12-08 | le sezioni `confirmed` del ricontrollo danno stato e confidenza `confirmed` nel Monitor (W2-2, AT-03); le altre conferme non cambiano la misura |
| at-browser-0.1 | 2026-12-08 | sezioni respinte a ogni client automatico ma aperte da Chrome vero nell'imbuto: prova del browser dal tentativo L2-L4, stato «accessibile solo a browser» (T-004) |
| at-tls-0.1 | 2026-12-07 | sezioni AT dietro un certificato TLS non valido lette oltre il certificato e validate; nuovo stato `at_tls_invalid` (decisione di Fabio); catena incompleta e certificato tornato valido restano avvisi tecnici |
| llm-site-0.1 | 2026-12-07 | sito istituzionale degli enti senza sito in IndicePA chiesto alle LLM nel browser; il sito proposto è un ingresso dell'imbuto (`llm_site`), mai una prova (decisione di Fabio) |
| indicepa-enriched-1.0 | 2026-12-02 | primo rilascio mensile IndicePA arricchito (`data/releases/indicepa-arricchito/2026-12/`, release `indicepa-arricchito-2026-12`): ponte CF ↔ codice IPA, valori con provenienza, conflitti fra progetti, discrepanze con IndicePA, indicatori; nessuna misura del Monitor cambia (decisioni di Fabio del 2/12, issue #4) |
| confidence-0.3 | 2026-12-15 | decisione di Fabio (T-008 R15): un link PVL che non può portare a un host accessibile, letto dal testo del link pubblicato (scritto male, host interno, refuso dell'host, dominio .gov.it scaduto), rende impossibile il controllo automatico della trasparenza ed è una violazione **confermata**; il tipo del difetto ne dice la motivazione. Prima erano di livello «misurato», mostrati come candidati |
| confidence-0.2 | 2026-12-02 | doppia statistica (decisione di Fabio su D1 e D2): ogni numero di testa AT e PVL del Monitor con due cifre affiancate e mai sommate, «confermato» e «non conformità candidata»; pagina pubblica «Come verificare» per tipo, collegata da ogni cifra candidata; C1-bis e C1 nelle violazioni solo come `candidate_non_compliance` dello stato per CIG, gli altri stati in una riga informativa; tipo `invalid_link_malformed` nel Monitor con la precedenza di D4; elenco dei CIG con violazione per ente (`cases.csv.gz`, `enti/<cf>-cig.csv`); `method_version` del Monitor calcolato con `run_method_version()`; noindex tolto dalle pagine (D9) |
| confidence-0.1 | 2026-11-10 | scala di confidenza derivata (`confirmed`, `measured`, `candidate`, `unknown`), funzione pura dei campi misurati (decisions/confidence-0.1.md); proposta del 10/11, approvata da Fabio con D1 il 2/12/2026 |
| pvl-L1-0.4 (D4 decisa, 2/12) | 2026-12-02 | Fabio ratifica D4, proposta A: nome `invalid_link_malformed`, sottotipi `malformed_kind`, perimetro della 0.4 (spazi nel percorso fuori, rimisurati nella forma del browser) e precedenza fra i tipi; nessun esito del livello 1 cambia |
| residential-countercheck-0.3 | 2026-12-02 | controprova (W1-1), dopo la notte 1-2/12: un errore del proxy SOCKS («connection to proxy closed», handshake SOCKS, «Proxy CONNECT aborted», Chromium `ERR_SOCKS_*`/`ERR_PROXY_*`) non è mai un verdetto: prova del tunnel severa (ogni sito di prova, mai la cache) e, se fallisce, tunnel perso (attesa, nuova prova, URL rifatto); se passa, una riprova e poi rinvio nella tabella `deferred` con la risposta DNS del server (host senza indirizzo nemmeno dal server o rinviato in 3 notti = fermo, gli altri si riprovano); freno: oltre il 60% di errori di rete da casa sugli ultimi 50 URL della sessione (rinvii di host senza DNS esclusi) pausa di 10 minuti con allarme `brake` in `health.json`, al terzo stop (rc 2); fonti PVL L1 lette con la riclassificazione pvl-L1-0.4 (`invalid_url` fuori, `fetch_url` richiesto); requeue `home-proxy` (1.867 righe della notte 1-2/12 su 1.528 host, più 2 del 24/11) e `browser-form` (134 `invalid_url` che la 0.4 apre nella forma del browser), con copia; i verdetti esistenti non cambiano significato |
| at-map-0.4 (pausa per limite di traffico, 2/12) | 2026-12-02 | ricontrollo della mappa AT (W1-2): un 429/509 ferma per un'ora l'IP che lo manda (`RATE_COOLDOWN`), il resto del suo gruppo aspetta; esiti e regola di conferma invariati |
| at-map-0.4 (correzioni della verifica, 2/12) | 2026-12-02 | ricontrollo della mappa AT (W1-2), regola `recheck-confirm-2`: un URL con conferma aperta (`ko_provisional`, `measured`) si rimisura oltre i 3 giorni entro `--max-span`; esiti di rete con ≥ 12 h fra due misure e ≥ 36 h fra la prima e l'ultima della coda (`confirm_series`, parametro `min_span_seconds`); esito di rete confermato dal solo server = `server_confirmed`, confermato per il Monitor solo con la controprova da casa; rinvio anche degli host di `known_at`, `l190_url` e dei tentativi dell'imbuto negli ultimi 30 minuti; `add-ladder` per l'issue #1 (R45 `ice.patisweb.it`, R46); date fisse tolte da `map.py` e `recheck.py` (OPS-05) |
| residential-countercheck-0.2 (seconda passata della verifica, 2/12) | 2026-12-02 | controprova (W1-1): le 173 righe `blocked_everywhere` della 0.1 con «Protocol … not supported» (link scritti male) riclassificate `invalid_url` senza richieste (`reclassify-malformed`, copia del DB e righe precedenti in `results_reclassified`); nessun verdetto cambia significato |
| residential-countercheck-0.2 (correzioni della verifica, 2/12) | 2026-12-02 | controprova (W1-1), prima di ogni misura della 0.2: campione ed escalation per host e gruppo di fonti (interne insieme come nella 0.1, ogni fonte esterna a sé); per le risposte HTTP del sito delle liste esterne (404, 401, altri 4xx tranne 401/403/429) un solo client, quello della prima misura (`browser_ua` per il PVL L1), da casa e nella riprova dal server, colonna `client` facoltativa; «Protocol … not supported» = `invalid_url`; host con il campione tutto respinto non più «da fare»; screenshot WebP ridotti al 75% e al 50% oltre q=20, scartati con errore se ancora ≥ 80 KB (colonna `scale`); origine neutra `residential/line-<n>` nella fascia e negli id; nella riga del watchdog `--screenshots none`, screenshot dopo il `.finished`; allarme `not_running` nella finestra; `status` per motivo e con le escalation che non si rifanno; limite dichiarato sulla riprova dal server col bot (2.841 righe, scheda `decisions/residential-countercheck-2026-12-02.md`) |
| residential-countercheck-0.1 (requeue 2/12, home-network) | 2026-12-02 | controprova: secondo criterio del requeue del periodo conteso, `--criterion home-network`: righe `blocked_everywhere` del 25/11 00:00Z - 30/11 16:43Z con errore di rete visto da casa e qualunque esito dal server, esclusi i link scritti male (99 righe su 71 host alla prova a vuoto del 2/12); esecuzione il 2/12 dopo le 07:00, con copia; nessuna classificazione cambia (W1-1) |
| legacy-govit-0.4.1 | 2026-12-02 | correzioni della verifica di W1-5: refuso per `www.` tipizzato solo se l'host corretto è «vivo dell'ente» come nel piano (`alive_basis`: dichiarato in IPA, URL `ok_reachable` dal server nel livello 1, o accettato da casa nella controprova; elenco esplicito); host scritto che aveva link ok = host dismesso, non refuso (senza tipo); seconda fotografia DNS per host; lato IPA col «non risolve» della 0.4 (`dns_unknown`); CIG vuoti non contati, confronto senza transizioni finte, elenco datato non riscritto; elenco `-r2` del 2/12: refusi nuovi 273 URL normalizzati e 3.760 CIG (limite del piano 190 da ribasare), 24 host senza base e 1 dismesso fuori |
| legacy-govit-0.4 | 2026-12-02 | refusi «senza www» su tutti i domini (W1-5, gap PVL-18), non solo `.gov.it`; «non risolve» = risposta DNS definitiva (`nxdomain`, `nodata`) del server confermata da un resolver pubblico, errori temporanei riprovati e mai prova; prova per riga (`entity_cf`, `host_dns`, `host_dns_public`, `correct_host_dns`, `evidence`, `method`); un elenco per giorno con confronto col precedente; due righe dell'elenco dei refusi con la virgola lette spezzate (finivano fra i `.gov.it` scaduti); mappatura del tipo dei link malformati (nome proposto in D4, fuori dai conteggi). Elenco del 2/12: +384 URL e 4.768 CIG con refuso, tutti con la prova; nel Monitor con W2-1 |
| invariance-0.2 | 2026-12-02 | correzioni della verifica di W1-14, nessuna misura né classificazione cambia: method_version di un run = versioni dei suoi ingressi per i dati misurati + versioni in vigore al build per le regole del build (`versions.run_method_version()`; `monitor_method_version()` solo per dummy e run nuovi); `check_coherence` segnala come nuova un'affermazione non più trovata e come da togliere una voce nota non più emessa, apre i DB solo in lettura e solo come il loro proprietario; il registro segnala il ripiego di `publish_run.sh` sul titolo di METODO e risolve una voce solo quando lo sono tutte le sue occorrenze; fixture: freeze da codice committato (o `--allow-dirty` registrato), commit nella storia, pareggi riordinati solo dentro i gruppi; CI con test del browser obbligatori (W1-14) |
| pvl-L1-0.4 (correzioni della verifica, 2/12) | 2026-12-02 | prima di ogni misura della 0.4 (W1-3): forma del browser come Chromium (non ASCII in UTF-8, `" < > ` { } | ^` nel percorso, `" < > '` nella query) e curl con `--globoff`; domini di primo livello da un'istantanea versionata (`registry/icann_tlds.txt`) invece del file di sistema; `level1_review network-source` (esiti di rete confermati dal server, fuori da sources/ finché W1-1 non li accoda); precedenza proposta fra i tipi dei link (D4); `RUN.alarm` e `RUN.code.log` nel runner; CIG distinti del mirror 23.508 (23.515 era la somma per link); testo corretto: 391 = 421 discordanze meno 30 link scritti male, 22 timeout verso IP interni (non 23) |
| pvl-L1-0.4 (indirizzi interni, 2/12) | 2026-12-02 | correzione della 0.4 prima di ogni sua misura: un host che è un indirizzo IP non pubblico (reti private, loopback, link-local, riservate) è `host_missing`, senza richieste; a novembre +38 `invalid_url`, di cui 23 timeout (richieste dal server verso la rete interna); numeri della riclassificazione e della lista aggiornati (W1-3) |
| pvl-L1-0.4 | 2026-12-02 | PVL livello 1 (W1-3): link scritti male `invalid_url` (C2) con `malformed_kind` (scheme_invalid, scheme_doubled, host_invalid_chars, host_missing, concatenated) e tipo proposto `invalid_link_malformed` (D4), senza richieste né OONI; richiesta nella forma del browser (spazi, controlli, barre rovesciate); curl rc=1 → invalid_url, rc=3 → tool_error da rimisurare; nel campione i link scritti male e quelli che solo il browser apre; colonne `malformed_kind`, `violation_type`, `fetch_url`; riclassificazione offline di novembre (invalid_url 3 → 3.761, tool_error 2.367 → 516 prima della rimisura); seconde misure dal server su 29.263 URL, che per gli esiti HTTP non confermano (D15); lista `pvl-level1-http-2026-12` per la controprova (21.569 URL 4xx) |
| at-map-0.4 | 2026-12-02 | mappa AT (W1-2): firme WAF lette solo sulle risposte respinte (`active_block`; scala con `clients.run_ladder_served`, giudizio served-0.1): 16 sezioni «solo browser» erano pagine servite; stato del robots.txt registrato (`robots_ok`, `robots_absent`, `robots_unreachable`) con verdetto invariato e testo archiviato; tracce di pagina, robots e gradini (`trace_sha256`); controprova di `--ladder` solo con uno slot del tunnel, altrimenti in coda; ricontrollo confermabile `recheck` in un DB a parte (3 giorni UTC, stesso client e UA, catena con il robots dell'host istituzionale, conferma a 60 minuti o 3 giorni con `confirm_series`, storia) e scala dal server su 1.084 + 14 URL; coda residenziale solo come lista |
| residential-countercheck-0.2 | 2026-12-02 | controprova (W1-1): uno slot di `core/tunnel.py` per filo e lock del run; parametri `--run`, `--level1-run`, `--cross-run`; fonte `pvl-level1-tls-waf` (certificato predefinito di un WAF o proxy TLS, 15 URL) e fonti esterne `lavoro/residential/sources/*.csv`; sha256 del corpo da casa e dal server, testo dei gradini browser archiviato; `origin_snapshots` per notte (ASN, IP solo come sha256); screenshot di chiusura WebP < 80 KB da casa e, per `datacenter_blocked`, dal server, uno per host e verdetto, e comando `screenshots` per i casi già chiusi; sorveglianza `health` con allarme in `health.json` e riavvio dopo 40 minuti senza esiti; nessun verdetto cambia significato |
| ops-pace-0.4 (cross-pvl-residential e ripassi indicepa agli slot, 2/12 sera) | 2026-12-02 | cross-pvl-residential (`map cross-pvl-residential`) e i ripassi indicepa (`confirm_sites.py`, `validate_control.py` con `--retry-errors`, `--recheck-home-errors` e il nuovo `--recheck-rc97`) prendono uno slot di `core/tunnel.py` e chiedono ogni URL via casa con `Slot.admit_url()` (finestra, tetto g1 della notte, cessione del posto); stop con rc 2 e ripresa dal punto lasciato; priorità invariata (controprova > cross-pvl-residential > ripassi indicepa e rc97 > AT-04 > …); `--recheck-rc97`: una riprova sola dei 1.061 + 32 `error curl_rc97` del 26/11, fonte `*_residential3`, copia del DB prima; l'export dell'estensione legge `confirm_crawl_residential3` per prima (nessuna riga così oggi); esiti e classificazione invariati |
| ops-pace-0.4 | 2026-12-02 | regola g1 di D8 (Fabio, 2/12) per i lavori via casa oltre la controprova: slot solo dopo `countercheck-2026-11.finished`, uno slot per lavoro, tetto comune di 2.800 URL via casa per notte (`lavoro/residential/night-budget/`, `Slot.consume`/`record`, rifiuto sotto lock), controprova contata ma mai rifiutata; priorità nell'ordine di D8; L5 dell'imbuto con uno slot e un filo; nessuna classificazione cambia |
| ops-pace-0.3 | 2026-12-02 | slot del tunnel adottati dalla controprova (W1-1): chi tiene uno slot, con i suoi lanciatori, e i lanciatori di chi chiede non contano come lavori legacy; `legacy_jobs(base=…)`; ritmo, budget e verifica della lista nera invariati (costanti allineate alla famiglia) |
| foia-0.2.1 | 2026-12-02 | correzioni della verifica di W1-8: confidenza dei recapiti d'ufficio secondo l'associazione (pagina = `low`); «404» da solo solo in titolo e h1; «Responsabile della trasparenza» = `rpct`; ufficio legato alle richieste (400 caratteri, o stesso ufficio legato altrove); header di una section come contenuto; pagina corta con ufficio e recapito non vuota; PEC nominative contate e non conservate; estratto del blocco e valori del modello senza nomi; `find_access_link(knowledge=False)` per la prova scritta prima della regola di conoscenza; esiti del pilota invariati |
| foia-pipeline-0.3 | 2026-12-02 | punti aperti dalla foia-0.2.1 (W1-9): regola di conoscenza di trasparenza-pa.net solo dopo partenza, radice e «Altri contenuti» (`find_access_link(knowledge=False)`, poi `knowledge_url`), così `access_how` registra il link scritto quando c'è (`access_link_how` se la pagina non si legge); pagina d'errore della piattaforma (`…/error.html`) su partenza, radice o «Altri contenuti» = errore tecnico (`at_error_page`, segnale `platform_error_page`), mai «non trovato»; `export.py` importa `rules.OFFICE_TYPE_EXPORT`; flusso del pilota invariato. Replay del pilota: non trovati 33 → 31, non decidibili 118 → 120, conformi 19 e candidati 30 invariati; trasparenza-pa.net 20 `link_text`, 4 `knowledge_rule`, 2 senza link (prima 10/14/2); instradamento PEC IPA 169, non instradabili 20, ufficio indicato 7, URP 4 |
| foia-pipeline-0.2 | 2026-12-02 | correzioni della verifica di W1-9, prima del pilota rifatto: errore tecnico su una sotto-pagina che poteva dare l'ufficio (generalizzato, semplice, altra pagina d'accesso) → «non decidibile» (`technical_error:subpage:<tipo>`) invece di «candidato» o «non trovato»; ufficio dalla prima pagina con ufficio e recapito (nella 0.1 vinceva la pagina dell'accesso civico anche senza recapito); registro «fermo» dal solo testo con il file più recente non scaricato → «data non leggibile»; confidenza per campo dalla pagina del campo; commit del codice nei manifest; replay che non riscrive giri misurati; righe in errore contate nell'export; `aco/LEGGIMI.md`; guardia del giro completo (`--full-run-approved`, D8). Replay foia-0.2 del pilota: candidati 79 → 30, non trovati 37 → 33, non decidibili 65 → 118, conformi 19; con le regole del pilota ancora 200 esiti su 200 identici |
| residential-countercheck-0.1 (requeue 1/12) | 2026-12-01 | controprova: righe `blocked_everywhere` del periodo conteso (25/11 00:00Z - 30/11 16:43Z) con esito dal server di rete o 5xx spostate in `results_requeued` dopo una copia (711 righe, 330 host) e rifatte per prime; nessuna classificazione cambia (W1-1) |
| evidence-index-0.2 | 2026-12-01 | indice delle prove, interrogazioni: `at` di `find_trace` in ISO 8601 con lo scostamento convertito in UTC e la data sola come giorno UTC (nella 0.1 errore o scostamento ignorato); ogni run porta `via` (`blob`, `body`, `text`), perché il legame traccia → run è per corpo finché le misure non registrano la traccia; riferimenti anche dai giri della pipeline dell'accesso civico (`lavoro/foia/runs/*/foia.sqlite`); errori espliciti dalla riga di comando; lettore dei blob invariato (0.1), nessuna misura né classificazione cambia (W1-12) |
| ops-pace-0.2 | 2026-12-01 | correzioni della verifica di W1-0: la finestra 00-07 si guarda prima di ogni connessione via casa (`Slot.expired`, `should_yield`; `blacklist_check` si ferma e libera lo slot con `window_closed` o `yielded`), comando `tunnel pids`; `map … --ladder` e `run_cases_tunnel.py` contati fra i lavori legacy (3 connessioni), anche dall'L5 dell'imbuto; ripieghi in memoria del Pacer registrati (tabella `fallback`) e file del DB in `pacing status`; nel budget il lavoro non prende più il nome di un file; limiti dichiarati (lavori col ritmo proprio, DB scritto anche da ubuntu, fermata delle 07:00, verifica della lista nera lanciata solo dal giro FOIA); nessuna classificazione cambia (W1-0) |
| foia-pipeline-0.1 | 2026-12-01 | pipeline dell'accesso civico (W1-9): giri con `run_id`, universo congelato con sha256 degli ingressi e data reale di misura; eccezioni come righe in errore e mai esiti, errori tecnici «non decidibile» e mai «non trovato»; partenza dalla ricetta validata dell'imbuto; secondo livello (sotto-pagine) con provenienza per campo; registro: file più recente e data dal file; moduli scaricati; traccia sha256 per passo; limiti ENT-R12/R13 (30 pagine, 10 documenti, 20 MB per ente, stop di 7 giorni per host); replay offline (pilota rigiocato: 200 esiti su 200 identici); instradamento con tipo d'ufficio, catena G2-G5 ed ENT-R34; schema interno civic_access/1.0 ed export ACO civic_access_aco/1.0, solo in `lavoro/` |
| evidence-index-0.1 | 2026-12-01 | indice delle prove dell'archivio: sha256 del corpo (e del testo UTF-8) → traccia, URL, status, run che la citano; incrementale per mtime, offline, fuori da git; nessuna misura né classificazione cambia (W1-12) |
| foia-0.2 | 2026-12-01 | regole d'estrazione dell'accesso civico (W1-8): contenuto principale senza header, nav e footer; ufficio e recapiti nello stesso blocco; `foia_office_missing_candidate` al posto di «omessa pubblicazione», con motivo dell'esito; pagine d'errore, fuori tema o vuote; link di trasparenza-pa.net con query e regola di conoscenza (node 26178/68); tedesco; moduli tipizzati e canale online; registro più recente senza date di servizio; sotto-pagine; ruoli senza nomi; confidenza per campo a priori; innesto del modello linguistico non attivo |
| invariance-0.1 | 2026-12-01 | fixture d'invarianza sui dati reali di novembre (PVL livello 1, mappa AT, controprova, pilota dell'imbuto, mini-ingresso del Monitor), registro delle versioni (`core/versions.py`) e controllo di coerenza dei numeri (`tools/check_coherence.py`); test fuori da /tmp e CI; nessuna misura né classificazione cambia (W1-14) |
| ops-pace-0.1 | 2026-12-01 | ritmo per IP condiviso fra processi (`lavoro/pacing/pacing.sqlite`, ripiego in memoria), budget per IP e giorno registrato con tetto opzionale; slot del tunnel di casa (3, finestra 00-07, priorità; l'L5 dell'imbuto somma gli slot); verifica della lista nera prima di ogni giro; nessuna classificazione cambia (W1-0) |
| at-discovery-0.2 | 2026-12-01 | imbuto AT dopo la verifica a mano del pilota: link e sotto-sezioni in tedesco, lettere accentate perse, sezione in un iframe, prova del titolare per le pagine su altri siti, PTPCT escluso dall'intestazione, home segnaposto o vuota come `home_unreachable`, muri CAPTCHA dichiarati, home con 401 completa aperta, esito sull'ultimo tentativo per livello e L1 che non apre la home, coda L5 solo per home irraggiungibili o bloccate dal datacenter (max 3 connessioni contando gli altri lavori), meno richieste agli host condivisi; pilota 0.1 → 0.2 e precisione stimata |
| at-discovery-0.1 | 2026-12-01 | imbuto di scoperta della sezione AT dalla home a livelli L0-L5 (statico, conoscenza, headless, interazione, Chrome stealth, residenziale), tentativi e ricette registrati, validazione della pagina d'arrivo, pilota su 180 enti; sezioni trovate come misure aggiunte con il livello (decisione di Fabio) |
| foia-pilot-0.1 | 2026-12-01 | misura sperimentale dell'accesso civico (ufficio, recapiti, modulo, potere sostitutivo, registro) su 200 enti; esiti separati obbligo/soft law; isolata dal Monitor (richiesta di Fabio) |
| tls-aia-0.1 | 2026-12-01 | catena TLS incompleta completata via AIA: `tls_incomplete_chain` raggiungibile con avviso tecnico; sottotipi dei difetti TLS con codice openssl; ridiagnosi per host dei dati di novembre (decisione di Fabio) |
| pvl-L1-0.3 | 2026-12-01 | crawler PVL livello 1: completamento AIA e sottotipo TLS (`tls_subtype` nell'export) |
| at-map-0.3 | 2026-12-01 | mappa AT: completamento AIA in `checks.curl`, segnale `tls_incomplete_chain` nell'evidenza; sezione AT dell'Esercito rimisurata |
| legacy-govit-0.3 | 2026-12-01 | host interni anche per etichette `editing*`, `*cms-prod*`, `intranet` sotto il dominio registrato (es. `editingei.difesa.it`, `portei-cms-prod.difesa.it`, `intranet.esercito.difesa.it`) |
| office-aggregation-0.4 | 2026-12-01 | enti autonomi non in IPA nel perimetro del Monitor, con pagina, etichetta e riquadro esplicativo; elenco MiC verificato sul DPCM 57/2024 art. 24 (Normattiva) e sulla pagina MiC, con comma, lettera e numero per riga; Bargello articolazione della Galleria dell'Accademia; 41° Stormo all'Aeronautica, DEPOMUNI e VLF Tavolara alla Marina (risposte di Fabio) |
| legacy-govit-0.2 | 2026-12-01 | link PVL scritti male come violazioni tipizzate (`invalid_link_internal_host`, `invalid_link_host_typo`, `invalid_link_legacy_govit`), livello measured, nei totali; regola dei refusi (solo `www.` su host vivo dell'ente, elenco esplicito); sostituti dei siti IPA da MIM e avvisi ANAC; comunicazioni sospese (decisione di Fabio) |
| office-aggregation-0.3 | 2026-12-01 | un ente autonomo per corpo (Guardia costiera, Vigili del fuoco) con le unità; Esercito, Marina e Aeronautica autonomi dal Ministero della Difesa con i loro reparti (albero IPA e denominazione); uffici con sezione AT su dominio proprio autonomi (decisione di Fabio) |
| indicepa-expand-extension-0.5.2 | 2026-12-02 | esclusioni tolte (decisione di Fabio del 2/12): nome di 01467250245 come nella fonte, persone fisiche e imprese individuali tra le non incluse con i motivi `natural_person` e `individual_enterprise` e fuori dal conteggio delle organizzazioni, colonne delle fonti senza sostituzioni; un ente autonomo per ufficio scolastico regionale (d.lgs. 300/1999 art. 75) con gli ambiti come articolazioni; Fondo edifici di culto e Fondo di assistenza per il personale della Polizia di Stato enti autonomi per legge (`legal_person_by_law`); run `indicepa-expand-extension-2026-12r2`, incluse 967 → 966 |
| indicepa-expand-extension-0.5.1 | 2026-12-02 | correzioni delle verifiche indipendenti del run 0.5: scuole annesse ai convitti e scuole riconosciute dal sito e da altre abbreviazioni, ambiti territoriali senza preposizione, padre degli uffici scolastici da SFE (niente «CF più basso»), nomi canonici degli enti autonomi, CF iscritti in IPA dopo l'11/11 (`already_in_ipa`), elenco esplicito dei file delle fonti con più file, fonti citate con il file giusto; run `indicepa-expand-extension-2026-12r1`, incluse 982 → 967 |
| indicepa-expand-extension-0.5 | 2026-12-02 | sfoltimento con regole riproducibili per famiglia (Interno, Difesa, Giustizia e uffici statali, scuole e MIM, enti cessati, enti non PA), fonti congelate con sha256, tabelle del registro `office_rules.csv` ed `entity_status.csv`; motivi `merged_into_ipa_entity` e `private_law_body`; colonne `rule_id`, `rule_evidence`, `parent_relation`, `flags`; file dei cambiamenti; pagina pubblica con ricerca, faccette e grafici; incluse 2.768 → 982 (decisione su delega di Fabio, richiesta del 1/12) |
| indicepa-expand-extension-0.4 | 2026-12-01 | motivo `office_of_autonomous_entity` per le unità di corpi e Forze armate (decisione di Fabio) |
| legacy-govit-0.1 | 2026-12-01 | siti IPA .gov.it scaduti (`ipa_site_legacy_govit`, sito sostitutivo confermato sulla pagina o «sito non trovato», mai violazione); link PVL a .gov.it scaduti o host interni come difetti del link contati a parte; host interni mai sezioni AT (decisione di Fabio) |
| 1.0.0 | 2026-11-03 | prima versione (pilota 2 × 200 enti, censimento completo) |
| 1.1.0-beta | 2026-11-04 | verifica estesa: identità, due origini, conferma in due giri, log grezzi, caratterizzazione, terza via PVL |
| 1.2.0 | 2026-11-04 | correzioni dalla diagnosi della beta (DIAGNOSI-BETA.md): ritmo per IP nel giro, conferma per esito a ≥ 60 min, niente ripiego sull'host L.190, TLS mai WAF, tls_finale dopo redirect, firme Seeweb, UA nuovi, errori completi |
| 1.2.1 | 2026-11-05 | ricerca interna valutata solo su pagine accettate (Playwright anche dove la sezione è accettata); home con certificato non valido = «tls invalido» con rilettura senza verifica e navigazione se il contenuto si legge (decisione di Fabio); pacing per IP unificato (core/pacing.py, /64 per IPv6, backoff 429/509); attesi.json rigenerato, nessun esito di fixture cambiato |
| at-map-0.1 (bozza) | 2026-11-06 | mappa e indicizzabilità delle sezioni AT: discovery a 5 vie (incluso l'incrocio con i link PVL), condizioni anomale come esiti, catena di indicizzabilità (robots dell'host istituzionale E dell'host della sezione, per identità), verdetti per risorsa × identità; da provare sul pilota (richiesta di Fabio, 6/11) |
| at-map-0.2 | 2026-11-06 | ruolo delle sezioni (`primary` dal sito istituzionale, `secondary` altrove, tipizzate con `discovered_via`) e verdetto aggregato per ente: se anche una sola sezione viva non è indicizzabile dai motori c'è violazione (`violation_art9`); ogni sezione si valida individualmente (decisione di Fabio, 6/11 sera); pilota A5 eseguito sui 223 enti (diagnosi/at-map-pilot-2026-11) |
| 1.3.0 | 2026-11-05 | esiti di rete (irraggiungibile, tls invalido, blocco silenzioso per IP): KO solo dopo ripetizione in ≥ 3 giorni UTC diversi, prima «ko_provisional»; nuovo comando `recheck` e campo `ko_days` (decisione di Fabio); classificazione invariata, attesi.json rigenerato per la sola versione, nessun esito di fixture cambiato |
| residential-countercheck-0.1 | 2026-11-22 | controprova dall'IP di casa dei KO del server (cross-pvl, PVL L1); 24/11: tunnel verificato con 3 prove e attesa, nuova fonte `pvl-level1-access`, campione 2 URL per host confermato da Fabio; 30/11: errori del proxy = guasto del tunnel, verdetto `invalid_url`, finestra notturna |
| indicepa-expand-extension-0.1 | 2026-12-01 | estensione di IndicePA: per ogni ente fuori IPA motivo di inclusione (controllo pubblico MEF, categoria di PA, ente pubblico economico) o di esclusione (quotata, minoranza, nessuna prova di controllo, natura non determinabile, cessato, già in IPA), livello, basi normative; persone fisiche escluse; export riproducibile e pagina pubblica (proposta, richiesta di Fabio) |
| office-aggregation-0.2 | 2026-12-01 | l'autonomia prevale su SFE/IPA: uffici con sito e AT propri o autonomi per legge (Guardia costiera, Vigili del fuoco, musei e istituti MiC con autonomia speciale, AID, commissari straordinari, PromoFirenze: 182 CF) restano enti a sé, collegati all'ente («ente autonomo collegato»), con base e fonte; misure AT aggiunte da run separati (`additions-2026-12.jsonl`, Ministero della Difesa) (decisione di Fabio) |
| indicepa-expand-extension-0.3 | 2026-12-01 | gli enti autonomi collegati tornano alla classificazione normale; colonne `autonomy`, `autonomy_basis` (decisione di Fabio) |
| office-aggregation-0.1 | 2026-12-01 | articolazioni con CF proprio di enti già in IPA (dataset SFE di IndicePA, eccezioni riviste a mano): aggregate all'ente di appartenenza nel Monitor (CIG, PVL, sezioni AT come risorse dell'ente; contano solo sul dominio dell'ente) ed escluse come enti a sé (decisione di Fabio) |
| indicepa-expand-extension-0.2 | 2026-12-01 | nuovo motivo di esclusione `office_of_ipa_entity` («articolazione di un ente già in IPA», con l'ente), prima di ogni altro; colonne `parent_ipa_code`, `parent_cf`, `parent_name`, `office_match` (decisione di Fabio) |
| at-map-0.2 (regole 1/12) | 2026-12-01 | perimetro del verdetto AT: errori e URL di ricerca fuori dalla mappa, albo pretorio registrato ma escluso dal verdetto (decisione di Fabio); comando `remeasure` con storia delle misure e registro dei cambi (rimisura trasparenza-pa.net dopo il robots.txt del 29/11) |
| albo-1 | 2026-12-01 | riconoscimento dell'albo pretorio da percorso (segmento più specifico, parola `albo` anche dentro un segmento composto), titolo registrato della pagina e nome dell'host; solo la sezione AT decide lo stato dell'ente, l'albo mai, anche se bloccato o irraggiungibile su piattaforme di terzi (decisione di Fabio, 1/12 sera, caso Podenzana): 166 risorse albo invece di 109, 41 enti cambiano stato |

## Metodo 1.2.0 (visibilita-pa, 4/11/2026)

Nasce dalla diagnosi della beta su un campione stratificato di 223 enti (`DIAGNOSI-BETA.md`). Codice:
`nucleo/sonde/{verifica,misura,trova}.py`, `nucleo/diagnosi/esito.py`, `profili/at/giro.py`.

**Misura per ente** (log completi: traccia `curl -v` con intestazioni e corpo nell'archivio sha256):
1. home (sito IndicePA o radice dell'host L.190), `https` e, se non si connette, `http`; si seguono meta refresh,
   `location.href` in pagine piccole e frameset; il link alla sezione si cerca nel testo, in `alt`/`title`/`aria-label`
   e nell'indirizzo, poi nel DOM renderizzato (Chromium) se l'HTML statico non lo ha;
2. per l'host della sezione: DNS dal resolver di sistema e da due resolver pubblici (NXDOMAIN solo se tutti concordano),
   TCP IPv4/IPv6, TLS con SNI e verifica, senza verifica, senza SNI, SECLEVEL=0 (tipo di errore), robots.txt;
3. identità: bot dichiarato `visibilita-pa/1.2 (+URL)`, UA del Chrome installato + URL del progetto (curl, IPv4);
   se il bot è respinto e il browser no, il bot si ripete dopo 30 s (un rifiuto isolato non basta); con 429/509
   si attende 60 s e si riprova;
4. browser: Chromium headless (Playwright) se un client HTTP è respinto; **Chrome reale con undetected-chromedriver**
   («browser normale», con finestra su Xvfb) se anche Chromium è respinto. La via «browser normale» si registra a parte.

**Classificazione** (funzione pura, test di invarianza): TLS non valido non è mai un blocco; un errore di rete del bot non
è un rifiuto; 509/429 = «limite di traffico»; 5xx a tutti = errore del server; «WAF/anti-bot» con meccanismo:
per User-Agent (bot respinto due volte, browser accettato), solo browser reale (client HTTP respinti, Chromium accettato),
solo browser normale (anche Chromium headless respinto, Chrome reale accettato), pagina di blocco riconosciuta;
«accesso negato a tutti i client» se nessuno passa senza firma.

**Ritmo:** un filo per indirizzo IP (non per nome host: un hosting serve centinaia di siti dallo stesso IP) e ≥ 5 s fra
due richieste allo stesso host. **Conferma:** gli enti non accessibili si rimisurano ≥ 60 minuti dopo; l'esito
finale è quello del secondo giro, con `conferma` = confermato / non riprodotto (esito1 -> esito2).

**Scelta del plugin anti-rilevamento: undetected-chromedriver 3.5.5** (non selenium-stealth). Motivi: modifica il
binario di chromedriver (toglie le tracce `cdc_`) e avvia il Chrome installato come un processo normale, quindi
l'impronta TLS/HTTP2 è quella di Chrome vero; selenium-stealth applica solo ritocchi JavaScript (navigator, WebGL) ed è
fermo dal 2022. uc scarica da sé il chromedriver della versione giusta nella cartella dell'utente (nessun sudo).
User-Agent: uc non lo cambia; il suffisso del progetto si aggiunge con `Network.setUserAgentOverride` (CDP), quindi
l'URL del progetto è dichiarato anche in questa via. `navigator.webdriver` resta falso (è lo scopo del plugin): lo si
dichiara qui come limite di trasparenza. Nessun CAPTCHA si risolve: se compare, si registra.

---

# Metodo PVL — livello 0, versione pvl-0.1.2 (2/12/2026; regole R1-R8 di pvl-0.1 del 6/11/2026 invariate)

Misura **senza rete**, dal mirror degli open data ANAC, quali CIG dovevano avere un avviso di pubblicità legale
(PVL) con il link ai documenti di gara, e quali non lo hanno. Codice: `visibilita_pa/products/pvl/level0.py`;
test: `tests/test_pvl_level0.py` (un caso per regola); base giuridica: [`normativa/PVL.md`](normativa/PVL.md).
Versione del metodo nel campo `method_version` di ogni output.

## Fonti
- **CIG BDNCP** (`analisi-spesa-ict/lavoro/cig_completo/`): file mensili `cig_csv_AAAA_MM.csv` (2024-2025) e
  **lotti di aggiornamento** `AAAAMMGG-cig_csv.csv` (dal 2026), che contengono anche CIG vecchi rivisti.
- **Avvisi PVL** (`analisi-spesa-ict/lavoro/pvl/link_cig.csv`, da `pvl_avvisi.py estrai`): una riga per avviso
  × CIG, con la scheda (`codice_scheda`) e il campo `documenti_di_gara_link`.

## Regole (in ordine di applicazione: ogni CIG riceve un solo esito)
| regola | che cosa | perché |
|---|---|---|
| R1 | per ogni CIG vale la **versione più recente**: i lotti di aggiornamento vincono sui mensili, i file più recenti sui più vecchi (ordine esplicito, non alfabetico) | i lotti 2026 rivedono CIG già pubblicati |
| R2 | universo = data di pubblicazione ≥ 1/1/2024 | regime BDNCP: art. 225 c.2 [V], archiviato in `normativa/prove/dlgs36-art225.html` e letto in `normativa/ESENZIONI-PVL.md` §1 (rinvio corretto il 2/12/2026: prima diceva «da archiviare: v. `normativa/PVL.md` §4»; nessun esito cambia) |
| — | `excluded_cancelled`: stato «CANCELLATO» o data di cancellazione | un CIG cancellato non ha obblighi |
| R3 | `not_decidable_too_recent`: pubblicato meno di 90 giorni prima della data più recente del mirror | l'avviso di esito può legittimamente non esserci ancora |
| R4 | `not_decidable_framework_adhesion`: procedure «in adesione ad accordo quadro/convenzione» | nel mirror non hanno mai un avviso PVL: l'obbligo per questi CIG va verificato prima (R30) |
| R8 | `not_decidable_non_pcp_series`: CIG che non inizia con «B» | la serie «A» (es. 7.017 «procedura negoziata per affidamenti sotto soglia», mai in PVL) è di natura non verificata |
| R5 | `to_verify_direct_award_under_5k`: affidamento diretto < 5.000 € senza avviso | regime transitorio dell'interfaccia web PCP, non ancora verificato |
| R6 | **`C1bis_no_pvl_notice`**: nessun avviso PVL | caratteristica C1-bis (il caso della del. ANAC 529/2025) |
| R7 | `not_applicable_schema_without_link`: tutti gli avvisi su schede **senza campo link** (regola empirica: 0% con link su ≥ 1.000 CIG; oggi solo A3_6, in house) | il link non si può pretendere dove la scheda ANAC non lo prevede (raccomandazione ad ANAC, R30) |
| R7 | **`C1_no_link`**: avvisi presenti, nessuno con il link | caratteristica C1 |
| — | `ok_has_link`: almeno un avviso con il link | passa al livello 1 (raggiungibilità) |

## Riconciliazione
Con `pvl_analisi.py` di analisi-spesa-ict (4/11/2026): stessi CIG «in PVL» (2.611.389) e «con link» (2.431.252);
universo 3.734.844 contro 3.734.845. Lo scarto di 1 CIG nasce da R1: pvl_analisi tiene una versione
qualunque del CIG (`any_value`), qui vale l'ultima, e per un CIG l'ultima versione ha una data che lo
porta fuori dall'universo.

## Limiti dichiarati
- Il mirror è degli **open data**: un CIG che non vi compare non è misurabile.
- C1-bis dice che **nel mirror** non c'è un avviso PVL per quel CIG. Prima di ogni uso verso un ente, il caso
  va confermato sulla PVL stessa (livello 1) e con l'esito della procedura (`by_result.csv`).
- Le regole R4, R5 e R8 tolgono dal conteggio intere famiglie di CIG finché la norma o la natura del CIG non
  sono verificate: i numeri di C1/C1-bis sono quindi **per difetto**.

## Avviso e link: che cosa misuriamo
- L'**avviso** è la scheda che la stazione appaltante trasmette alla BDNCP tramite la piattaforma di
  approvvigionamento (PCP). ANAC la pubblica sulla PVL e ne dà data, CIG, importo, tipo di procedura
  (`codice_scheda`). Senza avviso la procedura non ha pubblicità legale: è C1-bis.
- Il **link** è un campo dentro l'avviso: `documenti_di_gara_link`, l'indirizzo dove leggere bando,
  disciplinare e capitolato. Per l'art. 85 c.4 i documenti devono essere accessibili attraverso quel
  collegamento fino all'esecuzione del contratto. L'avviso c'è, ma se il campo è vuoto non porta ai documenti:
  è C1.
- Perché un avviso può non avere il link [I]: il campo non è bloccante in tutte le schede, alcune schede non lo
  prevedono affatto (R7, ad es. A3_6) e alcune piattaforme non lo compilano. Le cause per singolo caso vanno
  accertate al livello 1 e non si presumono.
- Il link presente non dimostra nulla da solo: può essere irraggiungibile, generico (la stessa pagina per
  migliaia di gare) o privo dei documenti. Questo è il livello 1 (C2-C9).

## Esenzioni per CIG, verifica A4, C7 e C9, versione exemptions-0.2.1 (2/12/2026, correzioni della verifica di W1-4; 0.2 del 1/12; livello 0 pvl-0.1.2)

Pacchetto W1-4 del piano `docs/MEASUREMENT-GOAL-2026-12.md`. Gap coperti:
- PVL-02 e PUBLIC-01, parte dati;
- PVL-13 e PVL-20;
- PUBLIC-06 (provenienza e parquet);
- OPS-06, parte codice.

**Nessuno stato di esenzione cambia.** `FAMILIES` e `FAMILY_SQL` sono quelli del 5/11 (`exemptions-0.1`) e restano
proposte (`decisions/pvl-0.2.md`). Come contare C1-bis e C1 nei totali lo decide Fabio (D2); questa versione dà i
dati per CIG per farlo.

### Stato per CIG (`cig_status.parquet`)

**Righe e colonne.** Una riga per ogni CIG C1-bis o C1 del mirror, con `outcome`, `family`, `status`, `hypothesis`
(ipotesi E1-E15 di `normativa/ESENZIONI-PVL.md`) e `pub_month`. Il CIG ha due identificativi d'ente:
- `entity_cf`: il codice fiscale grezzo della stazione appaltante;
- `entity_id`: l'ente aggregato, con la stessa regola del Monitor (office-aggregation-0.4).

**Regola di aggregazione.**
- Il perimetro comprende gli enti IPA con perimetro «in» e gli enti autonomi non in IPA.
- Un ufficio va nell'ente padre solo se il padre è nel perimetro (`registry.ipa_offices.parents_in`).
- Gli enti autonomi restano a sé.

**Colonne di contesto.** `entity_relation` dice quale caso si applica:
- `self`: il CF è un ente a sé;
- `office`: ufficio aggregato al padre;
- `office_parent_outside`: ufficio con il padre fuori dal perimetro, lasciato com'è, come fa il Monitor;
- `autonomous`: ente autonomo.

`in_perimeter` dice se l'ente aggregato è nel perimetro del Monitor.

**Persone fisiche.** I codici fiscali di persone fisiche diventano `redacted_natural_person`, con lo stesso schema di
`tools/release/export_runs.py`. Il modulo verifica che non ne resti nessuno.

**Riproducibilità.** Il file è ordinato per CIG: stessi ingressi danno lo stesso file. Uscita in
`esiti/pvl-exemptions/2026-12-01/`; la cartella del 5/11 non si tocca. `--expect <summary>` confronta i numeri con
quelli di un run precedente ed esce con errore se differiscono.

**Numeri sul parquet d64078b3, quello letto dal Monitor.** Sono uguali al cubo del 5/11 (stesso sha256 di
`cube.csv`):

| stato | CIG | di cui C1-bis |
|---|---:|---:|
| candidate | 114.304 | 60.785 |
| difetto di sistema | 76.064 | — |
| esenti [I] | 487.084 | 474.081 |
| non decidibili | 119.374 | 115.059 |

Nel perimetro del Monitor ci sono 619.241 C1-bis e 136.927 C1, gli stessi di `build/real/run.json`.

### Due parquet del livello 0: differenza dichiarata

- **d64078b3** è il file di lavoro `lavoro/pvl-level0/cig_level0.parquet`, letto dal Monitor e dalle esenzioni.
- **760adca4** è l'export pubblicabile `pvl-level0-2026-11`.

Il confronto (`--compare-level0`, scritto in `level0_difference.json`) dà:
- gli stessi 3.734.844 CIG e le stesse colonne;
- differenze solo in `entity_id` ed `entity_name`, in 38 righe: le persone fisiche oscurate nell'export;
- `cig_status` ricalcolato sul 760adca4 identico, con lo stesso sha256.

### Livello 0, pvl-0.1.1: nessun esito cambia

**C7, finestra dell'obbligo** (art. 85 c.4 [V]; art. 8 c.3 d.lgs. 33/2013):
- `c7_window_start`: data del primo avviso PVL (data UTC dell'API), oppure data di pubblicazione del CIG se l'avviso
  non c'è;
- `c7_window_end_min`: 1° gennaio del sesto anno dopo l'inizio, cioè cinque anni dal 1° gennaio dell'anno successivo;
- `c7_in_window`: se la finestra è aperta alla data del mirror.

La fine dell'esecuzione del contratto non è nel mirror: `DURATA_PREVISTA` c'è in 640 CIG su 796.826, con unità
incerte. Per questo la fine della finestra è un minimo [I]. Un CIG fuori finestra è un dato, mai una violazione. Oggi
tutti i CIG dal 2024 sono in finestra: la fine minima cade fra il 2030 e il 2032.

**C9, decorrenza** (art. 27 c.1-2):
- `c9_effective_from`: data del primo avviso PVL;
- `c9_link_from`: data del primo avviso con il link;
- `c9_status`: `no_notice`, `notice_without_link`, `notice_with_link` oppure `not_assessed`, derivato dall'esito.

È un dato. La rottura del link (C2-C4) si legge al livello 1.

**Provenienza.** Il summary riporta sha256 e dimensione di ogni file CIG, nell'ordine di R1, e di `link_cig.csv`:
32 sha256 al 1/12.

**Uscita per ciclo.** `--cycle <ciclo>` scrive in `lavoro/pvl-level0/<ciclo>/`.
- Un run esistente, cioè una cartella con `summary.json`, non si sovrascrive mai.
- Senza `--cycle` né `--out` il comando non parte.
- Il file letto dal Monitor (d64078b3) resta quello di novembre.

**Run `2026-11-r1`** (1/12, stessi ingressi di novembre). I totali sono identici a pvl-0.1, campo per campo. Il
summary è versionato in `esiti/pvl-level0/2026-11-r1/summary.json`.

### Verifica A4 (`tools/pvl/a4_sample.py`, parte di exemptions-0.2.1)

Serve alla decisione D5, ancora proposta: «B6 candidata, con A4 prima di ogni uso».

**Campione.** Per ogni famiglia `candidate_non_compliance` (B4, B6, L5, L6) e per ogni mese di pubblicazione si
prende il CIG con lo sha256 più basso di «a4-2026-12:<cig>». Sono 97 CIG. Lo stesso seme dà lo stesso campione,
qualunque sia l'ordine delle righe.

**Fonti: solo il mirror locale.** PIANO §RUP vieta l'API della scheda CIG (dietro CAPTCHA) e Superset. Le fonti sono:
- tutte le versioni del CIG nei 31 file;
- le aggiudicazioni BDNCP (opzione `--awards`);
- `link_cig.csv`;
- le risposte grezze dell'API PVL archiviate da analisi-spesa-ict: 3.121 pagine, 4,9 GB, con lo sha256 ricalcolato
  su ognuna (nessuna difforme).

**Regole, in ordine** (vale la prima):
1. `explained_extraction_gap`. Per C1-bis: il CIG è lotto di un avviso archiviato. Per C1: un avviso grezzo ha il
   link. Un CIG solo citato in un altro avviso non spiega nulla.
2. `explained_sda`: appalto specifico di un sistema dinamico (E15). Il segnale può essere:
   - una gara `CONSIP_FARMACI`;
   - «sistema dinamico», «SDA», «SDAPA» o «appalto specifico» nell'oggetto;
   - il campo `sistema_dinamico_acquisizione` dell'avviso con un valore affermativo: «Sistema dinamico…»,
     `dps-list` o `dps-nlist`. Il vocabolario dell'archivio comprende anche «Nessun…» (640.922 occorrenze) e «none»
     (35.346), che dicono che il sistema dinamico non c'è.
3. `unresolved_inactive_notice`: tutti gli avvisi del C1 non attivi oppure oscurati.
4. `unresolved_other_lot_in_pvl`: un altro CIG della stessa gara ha un avviso.
5. `unresolved_no_outcome`: per C1-bis, nessun esito, nessuna data di comunicazione e nessuna aggiudicazione. Il
   mirror non dice perché manca l'avviso: gara deserta, revocata, non ancora aggiudicata, mai partita, oppure avviso
   davvero mancante. La regola è **prudente, non neutrale**: il CSV riporta le prove contro «mai partita»
   (`perfected_on`, `offer_deadline` e `offer_deadline_passed` alla data del mirror). Per questo i tassi hanno un
   limite basso e uno alto.
6. `unexplained_in_mirror`: nessuna delle regole precedenti. Fino al 1/12 (exemptions-0.2) si chiamava `confirmed`.
   Il nome è cambiato perché nella scala di confidenza del Monitor «confirmed» vuol dire controprova fatta, mentre
   qui vuol dire solo che il mirror locale non spiega il caso.

`tender_group`, dal prefisso di `numero_gara`: `consip_rdo` (RdO del MePA), `consip_farmaci` (SDAPA farmaci),
`consip_other`, `other`.

**Tassi (exemptions-0.2.1).**
- **Per famiglia.** Limite basso = `unexplained_in_mirror` / campione. Limite alto = (`unexplained_in_mirror` più
  tutti gli `unresolved_*`) / campione. Per ciascuno c'è l'intervallo di Wilson al 95%: il campione di un CIG per mese
  è trattato come un campione semplice della famiglia. Come controllo c'è anche il tasso pesato per mese (un CIG per
  cella, senza intervallo).
- **Nessun tasso grezzo complessivo.** Il campione non è proporzionale: B6 pesa 31 casi su 97, ma 46.626 CIG su
  114.304. Il 64,9% (63 su 97) dato il 1/12 con exemptions-0.2 non stima l'universo e non va citato.
- **Sull'universo delle candidate**: stima stratificata Σ N_f/N · tasso_f, con l'intervallo MOVER (Zou e Donner,
  2008) costruito dai Wilson per famiglia.

**Esito (2/12: stesso campione e stesse prove del 1/12; cambiano solo il nome dell'esito e i tassi).**

| famiglia | senza spiegazione | limite basso (Wilson 95%) | limite alto (Wilson 95%) | altri esiti |
|---|---:|---|---|---|
| B4 | 8/8 | 100% (67,6-100%) | 100% (67,6-100%) | — |
| L5 | 29/29 | 100% (88,3-100%) | 100% (88,3-100%) | — |
| L6 | 25/29 | 86,2% (69,4-94,5%) | 86,2% (69,4-94,5%) | 4 SDA |
| B6 | 1/31 | 3,2% (0,6-16,2%) | 71,0% (53,4-83,9%) | 9 SDA, 21 `unresolved_no_outcome` |

Sull'universo delle 114.304 candidate la quota senza spiegazione è fra il **54,6%** (46,2-61,0%) e l'**82,2%**
(71,3-88,6%). Pesando anche i mesi viene fra il 50,0% e il 76,6%. Nessun caso è un'estrazione mancata. Il dettaglio
per CIG, con le prove, è in `a4_sample.csv`.

**B6 senza esito: che cosa dice il mirror** (`mirror_population`, su tutti i 46.626 B6, non solo sul campione).
- Sono tutti perfezionati: nel regime PCP il perfezionamento non distingue le procedure partite da quelle abbandonate.
- 46.446 non hanno esito né aggiudicazione (99,6%); di questi, 45.724 hanno la scadenza delle offerte prima del
  1/10/2026.
- Per gruppo di gara: 20.624 RdO del MePA (`CONSIP_RDO_*`, 44%), 10.206 SDAPA farmaci (22%, E15), 74 altre gare
  Consip e 15.722 altre.
- Nel campione i 21 `unresolved_no_outcome` sono tutti perfezionati e con la scadenza passata; 7 sono RdO del MePA.

**Lettura.**
- Per B4 e L5 il mirror non spiega nessun caso; per L6 spiega solo i 4 SDA.
- Per B6 il mirror non decide: fra il 3% e il 71% del campione resta senza spiegazione.
  - La lettura «procedura mai partita» non è sostenuta dalle prove, perché il CIG è perfezionato e la scadenza è
    passata. Ma il mirror non dice nemmeno che l'avviso manchi davvero.
  - Le RdO del MePA, il 44% di B6, sono un gruppo da chiarire in D5: il mirror non dice se quel flusso genera un
    avviso PVL.
  - B6 non si usa verso un ente senza un'altra verifica. Va portato in D5 (`decisions/pvl-0.2.md`) e in D2.

**Limiti.**
- Il mirror dei CIG è al 1/10/2026, le aggiudicazioni al 26/10, l'archivio PVL al 3/11.
- A4 non guarda la PVL di oggi né i documenti.
- «unresolved» non è un'esenzione: è un caso che il mirror non decide.

**Registrazione.** Il metodo è documentato nello stesso commit del codice (SPECIFICA §0-bis), senza ritardo.

### Livello 0, pvl-0.1.2: file deterministici (2/12)

Nessun esito e nessun conteggio cambia. Cambiano solo l'ordine dei valori e la scelta di un rappresentante:
- `schemas` elenca le schede PVL in ordine alfabetico; prima l'ordine dipendeva dai thread;
- `by_entity.csv` prende denominazione e regione dal CIG più recente dell'ente (data di pubblicazione, poi CIG),
  invece di un valore qualsiasi;
- ogni classifica ha uno spareggio (valore, `entity_id` o scheda), e `cig_level0.parquet` è ordinato per CIG.

**Verifica del 2/12, sugli stessi ingressi.**
- Due run consecutivi danno file identici byte per byte, tranne `summary.json`, che ha l'ora.
- Rispetto al run 2026-11-r1 (pvl-0.1.1), totali, C7/C9 e sha256 degli ingressi sono identici.
- `schemas` cambia ordine in 90.031 CIG, con le stesse schede.
- `by_entity.csv` ha gli stessi conteggi; cambia la denominazione in 303 enti e la regione in 44.

Il limite valeva anche per pvl-0.1 e pvl-0.1.1: «totali identici» voleva dire conteggi identici, non file uguali byte
per byte. Nessun run nuovo: il prossimo ciclo userà pvl-0.1.2. I run di riferimento restano 2026-11-r1 e quello del
5/11.

**exemptions-0.2.1, stesso principio.** Le righe a pari merito dei `dim_*.csv` sono in ordine di valore, e
`signals.csv` segue l'ordine di `SIGNALS`; prima dipendevano dai thread (il contenuto era identico al 5/11). Nessuno
stato cambia: `cig_status.parquet` resta quello del 1/12 (exemptions-0.2).

### Pubblicazione dei file per CIG e versione del Monitor (2/12)

- **File per CIG pubblici.** `esiti/pvl-exemptions/2026-12-01/` è nel repository pubblico dal commit `b14e48c`.
  - Contiene `cig_status.parquet` (796.826 CIG con il CF dell'ente, lo stato proposto e `in_perimeter`) e
    `a4_sample.csv`.
  - STATE del 6/11 voleva i dati per ente e per CIG solo sul server fino alla validazione di R1-R8. La decisione del
    1/12 sera (`decisions/publication-2026-12-01.md`) riguarda le pagine di `build/`, non questi file.
  - Gli stati restano «proposti, non validati». La storia non si riscrive: se tenerli nel repository o toglierli dal
    ramo lo decide Fabio, insieme a D2.
- **Versione del Monitor.** Il registro (`core/versions.py`, `monitor_method_version()`) dà per il livello 0 la
  versione del codice, pvl-0.1.2.
  - Il Monitor legge ancora il run del 5/11 (`lavoro/pvl-level0/cig_level0.parquet`, pvl-0.1), e `run.json` lo
    dichiara correttamente in `sources`, dal `summary.json` della fonte.
  - Quando W2-6/W2-7 prenderanno il `method_version` di `run.json` dal registro, la parte PVL L0 va presa dal summary
    della fonte. In alternativa il Monitor passa a un run per ciclo.

# Metodo PVL — livello 1, raggiungibilità C2-C4, versione pvl-L1-0.4 (2/12/2026; 0.1 del 5/11/2026, 0.2 OONI, 0.3 TLS)

Misura in rete i `documenti_di_gara_link` dei CIG `ok_has_link` del livello 0. Codice:
`visibilita_pa/products/pvl/level1.py`; origini: `visibilita_pa/core/origins.py`; test: `tests/test_pvl_level1.py`.
Stato: **scritto e provato su 8 URL**. Il primo giro su campione (ROADMAP R3.4) parte solo con il via di Fabio
sulla dimensione del campione.

**Come si misura**
- Una GET con curl per URL e per origine, con lo User-Agent del browser più l'URL del progetto.
- Redirect seguiti fino a 10. Seguito anche il *meta refresh* delle pagine piccole (al massimo 3 salti), che
  curl non segue ma un browser sì.
- Timeout 15 s per la connessione e 45 s in totale.
- Dopo un errore di certificato, una seconda lettura senza verifica dice se il contenuto è comunque leggibile.
- Ritmo unico per IP di destinazione, qualunque sia l'origine: ≥ 5 s, un filo per IP, attesa dopo 429/509.

**Origini**
- `server`.
- `tor/<slot>`: circuito isolato per slot. Il paese dell'uscita non si può scegliere senza root. Halley/Boxxapps
  scarta in silenzio le uscite Tor (DIAGNOSI-BETA, 5/11).
- Un errore del proxy (curl 5/97) è `origin_error`. Si riprova una volta su un circuito nuovo e non dice nulla
  del sito.

**Esiti** (funzione pura `classify`, uno per misura):

| esito | caratteristica | regola |
|---|---|---|
| `invalid_url` | C2 | link scritto male: il browser non può fare la richiesta, oppure due indirizzi incollati con un errore HTTP (`dedup.malformed`, sottotipo `malformed_kind`, dalla 0.4: vedi sotto); fino alla 0.3, URL non normalizzabile |
| `login_required` | C2 | HTTP 401/407, oppure pagina con campo password **e** titolo o percorso di accesso. Un riquadro di login su una pagina pubblica è solo il segnale `login_form_present` (caso bandi-altoadige.it, 5/11) |
| `captcha` | C2 | firma CAPTCHA su una pagina di blocco |
| `dns_error`, `connect_error`, `timeout`, `connection_closed` | C3 | errore di rete, nessuna risposta HTTP |
| `tls_invalid` | C3 | certificato non valido; `tls_content_readable` dice se il contenuto c'è |
| `http_5xx`, `rate_limited` | C3 | 5xx; 429/509 |
| `waf_blocked` | C3 | firma WAF/anti-bot (403/405/406/428/503 o pagina di blocco) |
| `http_not_found`, `http_4xx` | C3 | 404/410; altri 4xx |
| `soft_404` | C3 | HTTP 200 con titolo d'errore («pagina non trovata», «bando non disponibile»…) |
| `empty_page` | C3 | HTTP 200 sotto i 512 byte, non PDF, senza meta refresh |
| `redirect_loop` | C3 | più di 10 redirect, o 3xx come stato finale |
| `ok_reachable` | — | raggiungibile; passa al livello 2 (C5-C6) |

- Segnali, che non sono esiti:
  - `not_https`: buona pratica, non obbligo;
  - `redirect_to_home`: indizio di link generico, per C5;
  - `redirects:n`, `meta_refresh:n`, `login_form_present`.
- **Regola dei 3 giorni** (1.3.0) per `dns_error`, `connect_error`, `timeout`, `connection_closed`, `tls_invalid`,
  `http_5xx` e `rate_limited`: KO solo dopo 3 giorni diversi; il comando `recheck` va lanciato una volta al giorno.
- **C4, stabilità:** `export --previous <run>` confronta per URL e origine l'esito, l'URL finale e lo sha256 del
  corpo. I valori sono `first_measure`, `stable`, `outcome:a->b`, `final_url_changed` e `content_changed`.
  Un cambio di contenuto non è una violazione: è un dato per il livello 2.
- **Campionamento** (sezione seguente): comando `sample --seed S`; seme, soglia e conteggi vanno nel manifesto
  del run.

**Prova di fumo (5/11, 8 URL, server e Tor)**
- Dal server: 7 raggiungibili. sintel.regione.lombardia.it rimanda con meta refresh ad arca e poi ad ariaspa.it,
  che va in timeout: resta provvisorio.
- Da Tor sono emerse risposte diverse da quelle del server:
  - dati.anticorruzione.it risponde con F5 ASM (WAF);
  - acquistinretepa.it e start.toscana.it non rispondono.
- Conseguenza: un esito negativo che compare **solo da Tor** è un dato sull'origine, non sul sito. L'esito
  verso un ente si basa sull'origine `server`, più la conferma di un'origine che il sito non blocca.

### Link scritti male, forma del browser e seconde misure, versione pvl-L1-0.4 (2/12/2026, pacchetto W1-3)

- **Regola.** Decisione di Fabio del 1/12: un link PVL scritto male è una violazione con un tipo esplicito. Il tipo è
  `invalid_link_malformed`, caratteristica C2, esito `invalid_url` con il sottotipo `malformed_kind`. Nome, perimetro e
  precedenza decisi da Fabio il 2/12 (D4, proposta A, `decisions/pending-2026-12/d04-malformed-link-type.md`). Nel
  Monitor il tipo viene dal testo del link e dalla riclassificazione di novembre (sezione «Scala di confidenza e
  doppia statistica»).
- **Quando un link è scritto male.** Quando un browser non può nemmeno fare la richiesta. Le regole seguono il WHATWG
  URL Standard, cioè quelle dei browser, e la sintassi dei nomi a dominio. Sono una funzione pura dell'URL,
  `dedup.malformed`, con test sui link reali:
  - `scheme_invalid`: schema diverso da http/https (`htps://`, `ttps://`, `tender://`, `chrome-extension://`,
    `www.https://`, `mailto:`);
  - `scheme_doubled`: un secondo schema al posto dell'host (`http://https//x`, `//https//x`, `https://www.https//x`);
  - `host_invalid_chars`: nell'host spazi, virgole o altri caratteri che nessun dominio può avere. Valgono anche
    etichette vuote, dominio di primo livello non alfabetico (`uniroma2`, `it_5886861`), porta non numerica e quadre
    che non contengono un IPv6;
  - `host_missing`: host vuoto, senza lettere né cifre, o di una sola parte (`https://www/`, `https://acquisirete/`,
    `localhost`, percorsi di rete `\\fileserver\…`). Vale anche un dominio di primo livello assente dalla sezione ICANN
    della Public Suffix List (`acquisti.retiambiente`, `.local`). Vale anche un indirizzo IP non pubblico, cioè reti
    private, loopback, link-local o riservate (`http://\\10.62.240.106\documenti`, `http://192.168.0.198/`): il
    link porta alla rete interna dell'ente, e una richiesta dal server finirebbe nella rete del datacenter;
  - `concatenated`: due indirizzi incollati. Se la colla rompe l'host (`dati.anticorruzionhttps//…`), il browser non
    apre nulla. Se sta nel percorso (`…/garehttps://www.x.it/…`, `https://a.it/; https://b.it/`), il browser apre il
    primo host: il link è scritto male solo se il server risponde con un errore HTTP (404, un 4xx diverso da 403,
    soft-404, redirect senza fine). Con una pagina, un errore di rete o un accesso negato l'esito resta, col segnale
    `concatenated_url`. La pagina vuota non basta: legnaro.boxxapps.com rispondeva vuoto a novembre e poi con la
    pagina (controprova `recovered`).
- **Che cosa non è un difetto del link.** Il browser corregge questi casi, quindi decide la misura:
  - spazi e controlli nel percorso o nella query;
  - barre rovesciate;
  - il trattino basso nell'host.

  Dalla 0.4 si chiede la stessa forma del browser (`dedup.browser_form`), registrata in `fetch_url` quando cambia.
  Fino alla 0.3 curl rifiutava questi link come `tool_error`. La codifica è quella che Chromium fa davvero, osservata
  su un server locale il 2/12: nel percorso `%XX` per controlli, spazio, caratteri non ASCII (UTF-8) e `" < > ` { } | ^`;
  nella query solo controlli, spazio, non ASCII e `" < > '`; i `%` già presenti restano. curl gira con `--globoff`:
  `[ ]` e `{ }` sono caratteri dell'URL, non intervalli. Senza, 6 dei 516 `tool_error` da rimisurare davano ancora
  rc=3 («bad range in URL») e un `{x}` diventava `x`.
- **Misura.**
  - Un link scritto male non riceve richieste né passaggi OONI.
  - `normalise` e `url_id` non cambiano: `normalise_strict` è una funzione nuova.
  - curl rc=1 («Protocol not supported») è `invalid_url` (`scheme_invalid`).
  - curl rc=3 su un link che il browser apre resta `tool_error`, con l'indicazione di rimisurarlo nella forma del
    browser.
- **Campione (`sample`).** Dal prossimo run entrano tutti i link scritti male, con motivo `malformed` e senza
  richieste. Entrano anche i link che `normalise` rifiuta ma il browser apre: motivo `browser_form`, 182 link e 617 CIG
  (`https:\\www.x.it`, `https:www.x.it`). Lo stesso seme dà lo stesso campione, più queste righe.
- **Export.** Tre colonne nuove in coda: `malformed_kind`, `violation_type`, `fetch_url`. Le altre non cambiano.
  `export --previous` legge del run precedente solo gli URL del run.
- **Riclassificazione di novembre, senza rete** (`python -m visibilita_pa.products.pvl.level1_review reclass --run
  2026-11-pvl`). L'export del run non si tocca. Le sole righe che cambiano o vanno rimisurate stanno in
  `lavoro/pvl-level1/2026-11-pvl/level1-reclass.csv`, i conteggi in `level1-reclass.summary.json` (ingresso con
  sha256).
  - `invalid_url` passa da 3 a 3.761 URL (+3.758). Per sottotipo: `host_invalid_chars` 1.966, `host_missing` 1.177,
    `scheme_doubled` 283, `scheme_invalid` 251, `concatenated` 84.
  - Esito di partenza: `tool_error` 1.851, `dns_error` 1.812, errori HTTP di indirizzi incollati 40,
    `network_disagreement` 30, `timeout` 23, altri 5. Dei 23 timeout, 22 erano richieste dal server verso indirizzi IP
    interni; l'altro è `http://www.ariaspa.it,/`.
  - `tool_error` passa da 2.367 a 516, prima della rimisura: 501 nella forma del browser, 15 indirizzi incollati.
  - Mirror, nei CIG `ok_has_link` del livello 0: 4.186 link scritti male, pari a 23.515 CIG sommati per link (23.508
    CIG distinti, `cigs_malformed_distinct` nel riepilogo). Di questi, 2.362 CIG
    erano già «non normalizzabili» per la deduplica del 5/11; gli altri 617 di quei 2.981 il browser li apre.
  - Rispetto alla stima di D4 (2.317 URL) entrano due gruppi: i 1.050 `dns_error` con host di una sola parte o dominio
    inesistente, che D4 lasciava a W1-3, e i domini di primo livello non validi.
  - Controllo con la controprova: nessun altro URL scritto male secondo la regola è passato da casa.
- **Seconde misure dal server** (run `2026-12-recheck`, lista di `level1_review select`). 29.263 URL su 3.752 host,
  misurati una volta in un giorno diverso dalla prima misura. Il client è lo stesso: curl, UA del browser, OONI sugli
  esiti non diretti. I motivi:
  - 516 `tool_error` da rimisurare;
  - 391 discordanze OONI (`network_disagreement`) senza verdetto da casa. Il piano ne contava 421: 30 di queste sono
    link scritti male, classificati senza rete;
  - 3.493 `tls_invalid` sui 60 host che la ridiagnosi TLS del 1/12 trova oggi validi;
  - 50 URL della Difesa, campione deterministico a turno sui 4 host;
  - 24.113 esiti HTTP «indipendenti dall'origine» (404, altri 4xx, login, soft-404, redirect) e 700 `not_reproduced`
    con un esito finale HTTP KO.

  Il run applica la regola dei 3 giorni agli esiti di rete: il TLS si conferma dal server, come dice l'eccezione
  scritta. `export --previous 2026-11-pvl` dà la stabilità C4 per URL; `level1_review compare` scrive il confronto in
  `second-pass.csv` e nel suo riepilogo.
- **La seconda misura non conferma un C2/C3 HTTP.** Lo dice la correzione del critico del piano (§5 A), e vale la
  decisione di Fabio del 1/12: «confermato» solo dopo la controprova da casa, ovunque. Fabio l'ha confermato con D15
  (proposta A, 2/12): gli esiti HTTP sono candidati fino alla controprova (`pvl-home-check-0.2`). Il piano prevedeva
  `export --confirm-with`: non c'è.
  - **Lista per la controprova** (`level1_review http-source`): `lavoro/residential/sources/pvl-level1-http-2026-12.csv`,
    letta da `tools/residential/countercheck.py` 0.2 come fonte `pvl-level1-http-2026-12`. Contiene 21.569 URL su
    3.311 host con una risposta 4xx dal server. Dopo la seconda misura la lista si riscrive senza gli URL tornati
    raggiungibili.
  - **Fuori dalla lista** 3.244 URL a cui il server ha dato una pagina (2xx/3xx: login servito, soft-404, redirect).
    La controprova giudica «accettata» proprio una pagina servita: per questi URL non distingue la casa dal server e
    passerebbe a tutto l'host. Servono un confronto del contenuto e una decisione (W1-1, D15). Stanno in
    `lavoro/pvl-level1/2026-11-pvl/pvl-level1-http-2026-12-served.csv`.
- **Runner** `scripts/pvl_level1.sh RUN [PREV]`, senza cron. Fa campione con seme o lista d'ingresso (`INPUT`),
  misura, recheck una volta al giorno, `export --previous PREV`, confronto e lista.
  - Opzioni: `WAIT_FOR` (niente rete finché un file non esiste), `BLACKLIST` (verifica della lista nera prima della
    misura), `LOOP` (ripete al posto del cron), `DRY_RUN` (stampa i comandi).
  - La prova a secco di `scripts/pvl_level1.sh 2026-12-pvl 2026-11-pvl` stampa `export --run 2026-12-pvl --previous
    2026-11-pvl` (test).
- **Limiti.**
  - I domini di primo livello vengono da un'istantanea versionata, `visibilita_pa/registry/icann_tlds.txt` (1.473
    domini della sezione ICANN della Public Suffix List, pacchetto Ubuntu `publicsuffix` 20231001, sha256 della fonte
    `02074b85…` nell'intestazione). Non dal file di sistema: un aggiornamento la cambierebbe in silenzio e sul runner
    della CI non c'è. Se il file manca è un errore. Un dominio di primo livello nato dopo risulterebbe `host_missing`;
    fra i link raggiungibili di novembre non ce ne sono. Il riepilogo e il manifest riportano path e sha256.
  - Il trattino basso nell'host lo decide la misura.
  - La 0.4 vale per le misure nuove. Il Monitor usa ancora l'export di novembre: tipo e sottotipo li porta W2-1.
- **Correzioni della verifica, prima di ogni misura della 0.4** (2/12; nessuna misura 0.4 era stata fatta).
  - Forma del browser come Chromium e `--globoff` (sopra); istantanea dei domini di primo livello (sopra). La
    riclassificazione di novembre ha gli stessi conteggi; cambia solo `fetch_url` in 7 righe.
  - **Precedenza fra i tipi** (decisa con D4 il 2/12): un CIG ha un solo `violation_type`. Vince il più specifico:
    `invalid_link_internal_host` (anche gli IP non pubblici e gli host `.local`/`.lan`, che la 0.4 dice
    `host_missing`), poi `invalid_link_host_typo` e `invalid_link_legacy_govit`, poi `invalid_link_malformed`. Sui file
    di legacy-govit del 1/12 e del 2/12 le sovrapposizioni sono 14 e 55 righe. La applica W2-1.
  - **Esiti di rete verso la controprova.** `level1_review network-source` elenca gli esiti di rete confermati dal
    server con la regola dei 3 giorni (il TLS no, per l'eccezione scritta) e senza verdetto da casa, nel formato delle
    fonti della controprova. Per default il file sta fuori da `lavoro/residential/sources/`: lo sposta W1-1, che
    regola l'ordine (le fonti esterne dopo quelle interne, `countercheck` 0.2) e il tetto notturno.
  - **Runner.** Attesa scaduta o lista nera scrivono `RUN.alarm`. Prima di ogni measure e recheck una riga in
    `RUN.code.log` registra git HEAD, i file non committati e lo sha256 dei moduli che misurano: il job li importa a
    ogni passo.

# Metodo PVL — livello 2, versione pvl-L2-0.3 (2/12/2026, decisione di Fabio su D5; 0.2 dello stesso giorno, pacchetto W1-6, solo campione; 0.1 della notte 1-2/12)

Il livello 2 misura la qualità del `documenti_di_gara_link` (SPECIFICA §3.1): **C5**, il link porta all'atto o alla
pagina della procedura e non a una home o a un elenco; **C6**, da quel link si scaricano documenti della procedura.
Codice `visibilita_pa/products/pvl/level2.py` (`METHOD = "pvl-L2-0.3"`), WARC `visibilita_pa/core/warc.py`.

**Decisione D5 (Fabio, 2/12/2026, proposta A).**
- **(a) «C5 statica».** Un link condiviso da procedure diverse (≥ 2) che porta alla dashboard generica degli open
  data ANAC (`https://dati.anticorruzione.it/superset/dashboard/appalti`, senza filtro salvato) o al dettaglio del
  CIG con un segnaposto al posto del CIG (`…/dettaglio_cig/?cig=CODICECIG`, `?cig=`, `?cig=0000000000`) è un link
  generico: C5 `generic`, motivo `anac_generic_dashboard`, funzione pura del link (`static_c5`), prima di ogni altra
  regola e senza leggere la pagina. Nel mirror sono 63.885 CIG col solo link alla dashboard (dedup del 5/11). Per i
  bandi l'art. 88 c.1 d.lgs. 36/2023 [V] chiede «il collegamento ipertestuale presso il quale i documenti di gara sono
  accessibili»; per avvisi di esito e affidamenti diretti C5 resta [I] e si presenta come rilievo (`normativa/PVL.md`
  §3).
- **(b) Modello linguistico sul residuo.** Approvato, sulle sole pagine già archiviate, con modello e prompt
  registrati con la versione del metodo e un campione umano che dichiara il tasso d'errore. Non è ancora fatto: fino
  ad allora il residuo resta `not_decidable`.
- **(c) Soglia di pubblicazione.** Nessun C5 o C6 in pubblico sotto il 95% di precisione su un campione umano
  stratificato di almeno 200 casi (`PUBLISH_MIN_PRECISION`, `PUBLISH_MIN_SAMPLE`, `publishable`). La verifica alla
  cieca di W1-6 (sotto) è fatta da agenti, non da persone, su 50 casi per classe: non basta. Nel Monitor la classe C5
  resta fuori dalle pagine con questa motivazione.

**Perimetro.** Nessun giro pieno senza D8. Ciò che le regole non decidono resta `not_decidable`, con il motivo.
Nessun esito di livello 2 è pubblico. La 0.3 non riclassifica il campione `2026-12-sample`: la regola statica vale
dal prossimo `classify`.

**Campione** (run `2026-12-sample`, manifest `lavoro/pvl-level2/2026-12-sample.manifest.json`).
- Popolazione: gli URL `ok_reachable` dal server del livello 1 di novembre (`2026-11-pvl/level1.csv`, sha256
  `329ed227…`; 499.038 URL), con i CIG e le procedure di `link_cig.csv` (sha256 `fa5b5f1f…`) e gli oggetti dei CIG
  dal mirror (31 file, l'ultima versione per CIG).
- Sei strati, nell'ordine: `document` (il link è un file), `home`, `shared_10` (≥ 10 procedure), `shared_2`,
  `template` (modello con ≥ 20 URL), `single`; allocazione 150/300/450/600/900/600. Seme `pvl-L2-2026-12`, ordine
  sha256(url_id + seme), al più 10 URL per IP.
- IP e host del run AT `full-2026-12` (che non usa il Pacer condiviso; 5.251 chiavi) esclusi al campionamento e
  prima di ogni richiesta; 275 URL trovati occupati alla misura sostituiti nello stesso strato (`supplement`,
  tabella `sample_changes`). 14 URL restano `skipped_busy_ip`.

**Misura** (dal server; Pacer condiviso, ≥ 5 s per IP fra tutti i processi; stesso client del livello 1: curl con lo
User-Agent da browser).
- Pagina con `checks.curl` (traccia e corpo nell'archivio), meta refresh fino a 3 salti. Corpo tagliato a 20 MB
  (`--max-filesize`, rc 63, `too_large`): un link che è uno scaricamento senza fine (cartella Nextcloud servita come
  zip) il 2/12 aveva riempito la memoria (10,7 GB, OOM del kernel). Nessuna pagina misurata prima superava 20 MB
  (massimo 9,8 MB): nessun esito cambia.
- Documenti: al più 2 per pagina (prima gli atti chiave: determina, bando, disciplinare…), 15 MB ciascuno, scritti da
  curl su file e copiati nel WARC a pezzi (`WarcWriter.resource_file`): in memoria non c'è mai un documento intero.
  Se la pagina non ha documenti si legge una scheda «Documentazione»/«Allegati»/«Pubblicazioni» della stessa
  procedura.
- **Novità della 0.2** (dalla verifica a mano della 0.1, vedi sotto):
  - un link a script con un URL fra apici nel gestore (`href="#"`, `onclick="onDownloadSignedDoc('…')"` di Maggioli
    PortaleAppalti) vale come link;
  - se al posto del documento arriva una pagina HTML che porta il file (la pagina «Info firma digitale» di Maggioli,
    con `det_….pdf.p7m` e `det_….pdf`), un salto verso il suo primo link a documento (`via` nel record);
  - `revisit` rilegge le pagine e le schede già archiviate con le regole del giorno e scarica solo ciò che manca
    (per la 0.2: 162 pagine in tre passate, nessuna nuova richiesta alle schede già lette).

**C5, regole in ordine** (vale la prima; motivo in `c5_reason`): pagina non letta → `not_decidable`; sfida anti-bot o
login senza la procedura → `not_decidable`; il link è un documento → `specific` se contiene CIG o oggetto, altrimenti
`not_decidable`; risultati di un motore di ricerca → `generic`; home → `generic` (`not_decidable` se cita la
procedura); registro di atti numerati (≥ 5 link, ≥ 80% numerati) → `generic`; CIG della procedura in pagina →
`specific`, ma con ≥ 10 CIG di altre procedure è un elenco (`generic` se il link è di ≥ 3 procedure); procedura «non
disponibile» → `not_decidable`; oggetto in pagina (intero o primi 60 caratteri) → `specific`, con ≥ 3 CIG estranei è
un elenco; pagina vuota da JavaScript, cartella di file sharing → `not_decidable`; ≥ 3 CIG estranei → `generic`;
titolo di sezione → `generic`; link di ≥ 3 procedure senza la procedura → `generic`; altrimenti `not_decidable`.

**C6** si valuta solo se C5 è `specific`: il link è il documento, o un documento scaricato (status 2xx, firma dei byte
non HTML) → `present`; documenti elencati ma non scaricati, scheda non letta, pagina da JavaScript o con login →
`not_decidable`; altrimenti `absent`. Si misura la **presenza**, non la completezza (gli atti dell'All. 1 della del.
264): la completezza resta fuori dal livello 2 deterministico.

**WARC (prova di C6).** 11 file `.warc.gz` in `lavoro/pvl-level2/2026-12-sample/warc/` (886 MB): record `resource`
(corpo così come curl lo consegna) e `metadata` (JSON con URL, status, intestazioni, sha256 della traccia), un membro
gzip per record, offset e lunghezza negli esiti. `level2 verify-warc` rilegge dal WARC ogni C6 `present` e ne controlla
lo sha256: **794 su 794 ritrovati** (`warc-check.json`). Il file `…-245177.warc.gz` finisce con un record troncato
dall'OOM del 2/12: nessun esito vi rimanda.

**Esiti del campione** (3.000 URL; pagine lette 2.817, errori 169, IP occupati 14).

| | specific | generic | not_decidable |
|---|---:|---:|---:|
| C5 | 1.111 | 900 | 989 |

| | present | absent | not_decidable | not_assessed |
|---|---:|---:|---:|---:|
| C6 (0.1) | 706 | 388 | 17 | 1.889 |
| C6 (0.2) | 794 | 302 | 15 | 1.889 |

I `not_decidable` di C5 vengono soprattutto da pagine non lette (169), procedura non disponibile (198), home che cita
la procedura (153), pagine da JavaScript (136), login (108) e pagine senza corrispondenza (103). La 0.2 non cambia
nessun C5 (stessi motivi e stessi conteggi per strato).

**Verifica alla cieca** (criterio di chiusura di W1-6, critico §5: precisione ≥ 90% su 100 casi per C5 e per C6, con
il tasso d'errore).
- **Chi l'ha fatta.** Non una persona: agenti Claude separati, ciascuno su 50 schede, **senza** la previsione (le
  schede di `level2 show` e le prove complete da `lavoro/.scratch-w1-6/evidence.py`, solo archivio, nessuna rete),
  con la guida `lavoro/.scratch-w1-6/GUIDE.txt`. Le etichette sono in
  `lavoro/pvl-level2/2026-12-sample/review/review-<c>-<set>.csv`, le previsioni in `*.key.csv`, i risultati in
  `evaluation-<set>.json`. Il controllo umano di un campione delle etichette resta da fare (D5).
- **Campioni.** Solo casi decisi, 50 per classe, estratti con seme da `results` fra le pagine lette, esclusi i casi già
  visti (set `dev` del 1-2/12: 46 C5 e 30 C6, usati per scrivere le regole). `unclear` conta come errore.
- **Precisione** (intervallo di Wilson al 95%; errore = 1 − precisione):

| set | classe prevista | n | corretti | precisione | Wilson 95% | errori |
|---|---|---:|---:|---:|---|---|
| C5 `eval` | generic | 50 | 45 | 0,90 | 0,786-0,957 | 5 `unclear`: 4 link Maggioli `homepage.wp?…codice=` (letti come home) dove la piattaforma dice «appalto in fase di definizione» o dà errore, 1 report Power BI vuoto |
| C5 `eval` | specific | 50 | 49 | 0,98 | 0,895-0,997 | 1 elenco di molte determine (regioni.it) |
| C6 `eval` (0.1) | present | 50 | 49 | 0,98 | 0,895-0,997 | 1 `unclear` |
| C6 `eval` (0.1) | absent | 50 | 33 | **0,66** | 0,522-0,776 | 15 `present`: documenti dietro link a script (Maggioli) |
| C6 `eval2` (0.2) | present | 50 | 49 | 0,98 | 0,895-0,997 | 1 elenco della scuola («not the procedure») |
| C6 `eval2` (0.2) | absent | 50 | 38 | 0,76 | 0,626-0,857 | 12 `unclear`, di cui 9 «solo un link all'avviso ANAC» |
| C6 `eval2h` (0.2) | absent | 50 | 47 | **0,94** | 0,838-0,979 | 3 `unclear`: cartella Google Drive, ricerca Sintel, home Maggioli |

- **Lettura.** C5 supera la soglia (0,90 e 0,98). C6 0.1 non la superava: la 0.2 corregge la causa e si valuta su un
  campione **nuovo** (`eval2`), perché `eval` è servito a trovare il difetto.
- **Armonizzazione dichiarata (`eval2h`).** In `eval2` un etichettatore ha messo `unclear` su 8 pagine Maggioli
  (più 1 dell'altro) il cui unico «documento» è il link all'avviso di esito su `pubblicitalegale.anticorruzione.it`;
  gli altri etichettatori, sugli stessi casi in `eval` e in quasi tutta la seconda metà di `eval2`, li hanno letti
  come `absent` (una pagina web dell'avviso, non un file). `eval2h` applica a tutti la lettura della maggioranza: C6
  `absent` 0,94. Senza armonizzare 0,76. La lettura va ratificata (D5): se il link all'avviso ANAC conta come
  documento, quei casi diventano `present` e la regola va cambiata.
- **Non stimato.** Il richiamo: i `not_decidable` non sono nel campione di valutazione (sono una misura di copertura:
  C5 33%, C6 1,4% dei casi valutati).

**Riproduzione.** `python -m visibilita_pa.products.pvl.level2 sample|supplement|measure|revisit|classify|export|
verify-warc|review|show|evaluate --run 2026-12-sample` (vedi la docstring); i passi del 2/12 sono negli script
`lavoro/pvl-level2/2026-12-sample.resume2.sh` e `.revisit-0.2.sh`, eseguiti come mxmap.it in scope systemd con
`MemoryMax=3G`.

# Metodo PVL — livello 3, versione pvl-L3-0.1 (2/12/2026, pacchetto W1-6, solo campione)

C8 (indicizzabilità del link) è un **indicatore, mai una violazione** (`normativa/PVL.md` §3: l'art. 9 d.lgs. 33/2013
vale per le sezioni AT; per il link PVL C8 è [I]). Codice `visibilita_pa/products/pvl/level3.py`.
- **Stessi URL** del run di livello 2. Meta robots e `X-Robots-Tag` dallo **stesso corpo** letto al livello 2 (nessuna
  seconda richiesta alla pagina). Nuove richieste: un `robots.txt` per origine (del link e, dopo i redirect, della
  pagina finale), con `checks.curl` e lo User-Agent del bot del progetto, come la mappa AT; Pacer condiviso e IP
  occupati come al livello 2. Lettura del `robots.txt` con `at/indexability.robots_denies` (at-map-0.4).
- **Valori per URL** (vince l'anello peggiore della catena): `not_decidable` (pagina non letta o `robots.txt` non
  letto), `blocked_robots` (negato a Googlebot o Bingbot), `robots_unreachable` (5xx, 429 o nessuna risposta: RFC
  9309 direbbe «tutto negato», la mappa AT lo legge come «niente negato»: qui è un valore a sé), `blocked_noindex`,
  `blocked_robots_generic`, `indexable`. `ai_blocked` a parte (GPTBot, ClaudeBot, CCBot, Google-Extended,
  PerplexityBot).
- **`blocked_robots_generic`** (scelta di W1-6, diversa dalla mappa AT, che conta «*» fra i motori): il gruppo «*» nega
  il percorso, ma Googlebot e Bingbot hanno un gruppo loro che lo permette. È il caso di Maggioli PortaleAppalti
  («Disallow: /» per *, `Allow: /PortaleAppalti/it/procedure/codice/*` per googlebot e bingbot). Senza questo valore
  il campione contava 1.569 `blocked_robots`, di cui 864 in realtà aperti ai due motori principali.
- **Esiti del campione** (3.000 URL, 1.266 origini: 965 `robots.txt` letti, 212 assenti, 32 irraggiungibili, 72 non
  letti perché su IP del run AT): `indexable` 1.042, `blocked_robots_generic` 863, `blocked_robots` 705,
  `blocked_noindex` 63, `robots_unreachable` 35, `not_decidable` 292 (169 pagine non lette, 109 `robots.txt` non
  letti, 14 IP occupati). URL con crawler di IA esclusi: 1.637.
- **Copertura.** Indicatore per 1.003 host su 1.112; 109 host hanno solo `not_decidable` (pagina non letta o IP del run
  AT). Il criterio del piano («tutti gli host del campione») sarà pieno dopo il `.finished` del run AT, rilanciando
  `level3 measure` (rilegge solo le origini saltate).
- **Non misurato.** L'indicizzazione effettiva (query `site:`), che è di W1-7.

# Metodo PVL — livello 1, campionamento per modello (regola, 5/11/2026)

Si applica **solo** dove misurare tutti gli URL di un host non è fattibile nel giro mensile al ritmo di
≥ 5 s per richiesta. La soglia è un host con più di 2.000 URL distinti, circa 2,8 ore. Sotto soglia si
misura tutto.

1. **Unità di campionamento: il modello di URL** (`url_model` in `products/pvl/dedup.py`): l'URL con le parti
   variabili sostituite, cioè lo stesso «stampo» della piattaforma.
2. **Copertura temporale (regola fissa):** per ogni modello si misura **almeno 1 URL per ogni mese di
   pubblicazione** in cui il modello ha CIG, con un minimo di 5 URL per modello. Il motivo: una piattaforma può
   cambiare indirizzi, migrare o togliere i documenti vecchi. Senza un URL per mese, un difetto limitato
   a un periodo non si vede.
3. **Scelta deterministica e ripetibile:** dentro ogni mese si prende l'URL con il valore minimo di
   sha256(`url_id` + seme). Il seme è scritto nel manifesto del run. Chiunque, con gli stessi dati e lo
   stesso seme, ottiene lo stesso campione: niente scelta a mano.
4. **Estensione al modello:**
   - se tutti gli URL del campione hanno lo stesso esito, l'esito vale per l'intero modello. Nei dati è
     marcato `inferito_da_campione` con l'elenco degli URL misurati.
   - se gli esiti differiscono, il modello non è omogeneo: si misurano per intero i mesi discordanti; se resta
     incoerente, si misura tutto il modello nei giri successivi.
5. **Verso un ente** (PEC, articolo, pagina ente) non si usa mai un esito inferito. Il CIG citato deve avere
   la propria misura diretta.

**Esempio (dati reali del 5/11/2026, `esiti/pvl-dedup/2026-11-05/`).**
- Modello `https://piattaforma.asmecomm.it/gare/dettaglio.php?codice={v}`: 30.847 URL distinti, 31.391 CIG.
- Misurarli tutti costa 30.847 × 5 s ≈ 43 ore, su un solo host.
- I CIG del modello sono pubblicati dal 4/1/2024 al 3/7/2026: 31 mesi, tutti con almeno un CIG (verificato
  sul mirror).
- Il campione è quindi di 31 URL, uno per mese: per marzo 2025, ad esempio, l'URL di quel mese con
  sha256 minimo. Costo: 31 × 5 s ≈ 2,6 minuti.
- Se i 31 URL rispondono tutti con una pagina di gara che contiene i documenti, il modello è «ok inferito»
  per 31.391 CIG.
- Se invece i mesi fino al 2024 rispondono 404 e quelli del 2025 no, il modello è discorde. Si misurano per
  intero i mesi del 2024. Il risultato, ad esempio «documenti rimossi per le gare chiuse», è esso stesso un
  esito C8 da documentare.
- Lo stesso vale per i due modelli halleyweb: 9.393 e 3.777 URL, ma su centinaia di comuni diversi.
  Lì il campione per mese si stratifica anche per ente (il segmento `c{n}` è il codice ISTAT del comune).
  Questa estensione va validata prima dell'uso.

### Conteggio delle violazioni nelle dashboard (revisione R1.4, approvata da Fabio il 1/12/2026)

- **C2/C3 confermato.** Un link irraggiungibile per un esito di rete entra in «irraggiungibile, confermato» solo se
  è KO in 3 giorni diversi dal server **e** la controprova residenziale lo ha visto KO anche da casa: l'URL stesso
  (`blocked_everywhere`, `invalid_url`) oppure il campione del suo host tutto KO da casa. Se un URL del campione
  passa da casa, la controprova riprova tutti gli URL dell'host e quelli non ancora riprovati restano in coda.
  Finché manca la controprova il CIG è **candidato** (`unreachable_candidate`, una sola origine) e ha una riga
  sua: «KO dal server, controprova da casa in corso». Gli esiti HTTP (404, 410…) non aspettavano la controprova:
  dal 2/12 sì (D15, `pvl-home-check-0.2`, sezione «Stato «confermato da casa» degli URL PVL»). Lo stesso vale per un certificato TLS non valido (scaduto, nome sbagliato, autofirmato):
  è uguale da ogni IP ed è fuori dalla controprova per metodo (residential-countercheck-0.1). Se la catena si
  completa via AIA, il link è raggiungibile con un avviso tecnico (tls-aia-0.1).
- **Una sola regola per URL, `pvl-home-check-0.1`** (`products/pvl/home_check.py`, 1/12/2026 sera). La usano sia il
  Transparency Monitor (che conta i CIG) sia la dashboard PVL livello 1 (che conta gli URL). Anche quella
  dashboard chiama ora «KO su 3 giorni dal server» i 56.315 KO del giro di novembre e li divide dopo la controprova:
  - 16.717 irraggiungibili, confermati;
  - 10.764 candidati;
  - 11.055 bloccati solo ai datacenter;
  - 3.311 di nuovo raggiungibili;
  - 13.873 con catena TLS incompleta;
  - 595 non attribuiti.

  Nel Monitor i CIG C2/C3 confermati sono 67.308 e i candidati 69.472, in ogni riquadro, grafico, tabella, scheda
  ente e nell'export (`run.json`). Le articolazioni hanno due colonne distinte.
- **KO di un solo giorno** (`unreachable_pending`) ed esiti discordi (`link_unknown`) **non sono violazioni**: non
  entrano né nel riquadro, né nella ciambella per livello, né nella tabella per classe. I tre totali coincidono
  (test `tests/test_real_data.py::test_pvl_totals_agree`).
- **Confidenza e stato giuridico.** Il livello di confidenza descrive il dato misurato: C1-bis e C1 sono letture
  misurate dello snapshot del mirror ANAC, ma i loro stati giuridici restano proposti fino alla validazione R2.5.
- **Perimetro.** Il Monitor conta le stazioni appaltanti del perimetro IPA; la pagina pubblica delle esenzioni conta
  tutto il mirror ANAC. La differenza (40.658 CIG C1-bis + C1 a novembre con office-aggregation-0.4, che porta nel
  perimetro gli enti autonomi non in IPA; 98.482 prima dell'aggregazione delle articolazioni del 1/12) è di stazioni
  appaltanti fuori dal perimetro. Le articolazioni di enti IPA (sezione
  «Articolazioni di enti IPA») sono contate nel loro ente.

## Registro delle revisioni (pvl)
| versione | data | cambiamento |
|---|---|---|
| pvl-0.1 | 2026-11-06 | prima versione: regole R1-R8, riconciliazione con pvl_analisi |
| pvl-L1-campione | 2026-11-05 | regola di campionamento per modello: almeno 1 URL per mese di copertura (decisione di Fabio), minimo 5, scelta per sha256 con seme, mai inferenze verso enti |
| pvl-L1-0.2 | 2026-11-06 | OONI (urlgetter, build autonomo) decide il basso livello su ogni esito non diretto dal server; nuovi esiti `network_other` (C3) e `network_disagreement` (di rete, regola dei 3 giorni); OONI misura l'ultimo salto del meta refresh; vedi PROBING-METHOD §5 |
| probe-0.1 (bozza) | 2026-11-06 | probing a matrice origine × client, residenziale notturno, screenshot di chiusura, OONI: vedi PROBING-METHOD.md; non ancora in vigore |
| pvl-L1-0.1 | 2026-11-05 | livello 1 C2-C4: esiti e segnali, origini server/Tor, meta refresh, `origin_error`, regola dei 3 giorni, stabilità C4, comando `sample`; provato su 8 URL |
| dashboard R1.4 | 2026-12-01 | C2/C3 confermato solo dopo la controprova da casa, altrimenti candidato (`countercheck_pending` in confidence-0.1); KO di un solo giorno ed esiti discordi fuori dal conteggio delle violazioni; nota sul perimetro IPA (revisione R1.4, approvata da Fabio) |
| pvl-home-check-0.1 | 2026-12-01 | regola «confermato da casa» per URL in un modulo condiviso (`products/pvl/home_check.py`) fra Monitor e dashboard PVL livello 1; la dashboard L1 distingue i KO su 3 giorni dal server dai confermati dopo la controprova (decisione di Fabio, 1/12 sera); TLS non valido fuori dalla controprova per metodo, scritto esplicitamente; nessun numero del Monitor cambia |
| exemptions-0.1 | 2026-11-05 | famiglie B1-B7 e L1-L7 con stato di esenzione proposto (decisions/pvl-0.2.md), cubo e dashboard «exemptions»; riga aggiunta il 1/12 (W1-4) |
| pvl-0.1.1 | 2026-12-01 | nessun esito cambia: colonne C7 (finestra dell'obbligo, fine minima ex art. 8 c.3 d.lgs. 33/2013) e C9 (decorrenza dal primo avviso); sha256 dei 31 file CIG e di link_cig nel summary; uscita per ciclo senza sovrascrittura; run 2026-11-r1 con totali identici (W1-4) |
| exemptions-0.2 | 2026-12-01 | stato per CIG (`cig_status.parquet`) con CF grezzo ed ente aggregato (office-aggregation-0.4), persone fisiche oscurate; differenza dichiarata fra i parquet d64078b3 e 760adca4; controllo `--expect`; verifica A4 sul mirror locale (97 CIG, 63 confermati, B6 1/31); stati invariati (W1-4) |
| pvl-0.1.2 | 2026-12-02 | nessun esito né conteggio cambia: file deterministici (schemas in ordine alfabetico, denominazione e regione dell'ente dal CIG più recente, spareggi in tutte le classifiche, parquet ordinato per CIG); due run sugli stessi ingressi identici byte per byte; nessun run nuovo (W1-4, correzioni della verifica) |
| exemptions-0.2.1 | 2026-12-02 | nessuno stato cambia: A4 con l'esito `unexplained_in_mirror` al posto di `confirmed`, tassi per famiglia con limite basso e alto, nessun tasso grezzo complessivo, stima stratificata sull'universo (54,6-82,2%), prove del mirror su B6 senza esito (perfezionamento, scadenza delle offerte, RdO del MePA), opzione `--awards`; ordine stabile di `dim_*` e `signals` (W1-4, correzioni della verifica) |
| pvl-L2-0.1 | 2026-12-02 | PVL livello 2, solo campione (W1-6): C5 e C6 con regole deterministiche, campione stratificato di 3.000 URL (`2026-12-sample`), documenti nel WARC, verifica alla cieca; C6 `absent` al 66% di precisione su 50 casi (documenti dietro link a script non visti): superata dalla 0.2 |
| pvl-L2-0.2 | 2026-12-02 | link a script con URL fra apici (Maggioli `onDownloadSignedDoc`) e un salto dalla pagina HTML che porta il file; `revisit` sulle schede già archiviate; corpo delle pagine tagliato a 20 MB e documenti scritti su file e nel WARC in streaming (dopo l'OOM del 2/12; nessun esito cambia); `verify-warc` (794/794 C6 `present` ritrovati); C5 invariato (precisione 0,90 `generic`, 0,98 `specific`); C6 su un campione nuovo: `present` 0,98, `absent` 0,94 con la lettura armonizzata del link all'avviso ANAC (0,76 senza); nessun giro pieno (D5, D8) |
| pvl-home-check-0.2 | 2026-12-02 | D15, proposta A (decisione di Fabio): gli esiti HTTP «indipendenti dall'origine» sono confermati solo da casa (URL o campione dell'host nella lista `pvl-level1-http*`), prima candidati, anche se «non riprodotti» dal server; risposte di accesso confermate solo con l'URL stesso KO da casa, senza inferenza dall'host; fonti `pvl-level1-tls-waf` e `pvl-level1-http*` lette; nel Monitor al 2/12 C2/C3 confermati 93.758 CIG, candidati 121.955 |
| pvl-L2-0.3 | 2026-12-02 | D5, proposta A (decisione di Fabio): regola «C5 statica» (`static_c5`: link di ≥ 2 procedure alla dashboard generica degli open data ANAC o al dettaglio del CIG con un segnaposto → `generic`, motivo `anac_generic_dashboard`, nessuna richiesta); passaggio con modello linguistico sul residuo approvato ma non ancora fatto; soglia di pubblicazione (`publishable`: ≥ 95% di precisione su un campione umano stratificato di ≥ 200 casi); nessun esito del campione riclassificato, nessun C5/C6 pubblico |
| pvl-L3-0.1 | 2026-12-02 | PVL livello 3, solo campione (W1-6): indicatore C8 per URL (robots.txt per origine col bot del progetto, meta robots e X-Robots-Tag dal corpo del livello 2), valore `blocked_robots_generic` per il solo gruppo «*» con Googlebot e Bingbot ammessi, `robots_unreachable` a sé, crawler di IA a parte; indicatore per 1.003 host su 1.112 |
| at-map prossima | 2026-12-30 | #6: robots con query string, link su altro host giudicato su «/», BOM del robots.txt, intestazioni senza distinzione di maiuscole, `known_path` = `known_url`, `anac_l190_stale` con `also_via`, doppioni cross-pvl per URL finale, rimisura che sposta in `history` prove e controprova, ripresa degli enti in errore (sezione «Correzioni della revisione #6» del ricontrollo); dal giro successivo, nessun giro pubblicato riscritto |
| pvl-L2 prossima | 2026-12-30 | correzioni della verifica (decisione di Fabio del 28/12), valgono dal giro successivo, nulla di pubblicato si riscrive. C5: nel registro di atti non contano le voci numerate di una sola procedura (allegato, chiarimento, modello, lotto, quesito, verbale…) e la regola `list_of_acts` non vale se in pagina c'è il CIG della procedura senza CIG estranei; un link che è un documento segue le soglie delle pagine (`document_list_with_procedure`, `document_list_with_object`) e la sola corrispondenza per parole (`document_object_tokens_only`) non decide; pagina senza testo → `not_decidable`/`empty_page`; corpo oltre i 3 MB archiviati → `not_decidable`/`body_truncated` al posto di `generic` per assenza della procedura e di C6 `absent`. Pagina letta (`page_ok`) solo con curl rc 0 (o 63, taglio voluto a 20 MB): una risposta interrotta è `page_error`, anche nella riclassificazione dei giri già misurati; un documento interrotto (`curl_<rc>`) o una pagina XHTML che inizia con `<?xml` non è un documento. C6: esclusione di manuali, guide, loghi e simili a parole intere, sul nome del file e non sulle cartelle, e non sui testi che nominano un atto («Verbale di verifica requisiti» è un documento); URL fra apici anche negli href `javascript:` e nell'onclick di `<button>`/`<input>`; un comando a script con testo da documento senza URL leggibile → `not_decidable`/`script_only_document`. Meta refresh seguito solo con ritardo ≤ 5 s, fuori da commenti e `<noscript>`, URL decodificato e solo http/https; curl con `--proto =http,https`, nessuna richiesta verso indirizzi non pubblici (`non_public_target`). Pagine decodificate col charset dichiarato (intestazione, poi `<meta charset>`, poi UTF-8, poi cp1252). `verify-warc`: esito `truncated` per i documenti collegati direttamente oltre i 3 MB; `sample` e `supplement` ripartibili (scrittura in un'unica transazione dopo il manifest); `review` non riscrive un CSV con etichette senza `--force`; `export` scrive la versione con cui ogni esito è stato classificato; `evaluate` non dà `meets_threshold` con chiavi superate |
| pvl-L2 prossima | 2026-12-30 | correzioni della verifica (decisione di Fabio del 28/12), valgono dal giro successivo, nulla di pubblicato si riscrive. C5: nel registro di atti non contano le voci numerate di una sola procedura (allegato, chiarimento, modello, lotto, quesito, verbale…), così una scheda con «Chiarimento n. 1…6» e il CIG della procedura resta `specific`/`cig_on_page`; un link che è un documento segue le soglie delle pagine (`document_list_with_procedure`, `document_list_with_object`) e la sola corrispondenza per parole (`document_object_tokens_only`) non decide; pagina senza testo → `not_decidable`/`empty_page` (`js_rendered` se è un guscio a script); corpo oltre i 3 MB archiviati → `not_decidable`/`body_truncated` al posto di `generic` per assenza della procedura e di C6 `absent`. Pagina letta (`page_ok`) solo con curl rc 0 (o 63, taglio voluto a 20 MB): una risposta interrotta è `page_error`, anche nella riclassificazione dei giri già misurati; un documento interrotto (`curl_<rc>`) o una pagina XHTML che inizia con `<?xml` non è un documento. C6: esclusione di manuali, guide, loghi e simili a parole intere, sul nome del file e non sulle cartelle, e non sui testi che nominano un atto («Verbale di verifica requisiti» è un documento); URL fra apici anche negli href `javascript:` e nell'onclick di `<button>`/`<input>`; un comando a script con testo da documento senza URL leggibile → `not_decidable`/`script_only_document`. Meta refresh seguito solo con ritardo ≤ 5 s, fuori da commenti e `<noscript>`, URL decodificato e solo http/https; curl con `--proto =http,https`, nessuna pagina, refresh o documento chiesto a un host che risolve a un indirizzo non pubblico (`non_public_target`; i redirect HTTP interni a curl restano limitati al solo schema). Pagine decodificate col charset dichiarato (intestazione, poi `<meta charset>`, poi UTF-8, poi cp1252). `verify-warc`: esito `truncated` per i documenti collegati direttamente oltre i 3 MB; `sample` e `supplement` ripartibili (scrittura in un'unica transazione dopo il manifest); `review` non riscrive un CSV con etichette senza `--force`; `export` scrive la versione con cui ogni esito è stato classificato; `evaluate` non dà `meets_threshold` con chiavi superate |
| pvl-L2 prossima | 2026-12-30 | correzioni della verifica (decisione di Fabio del 28/12), valgono dal giro successivo, nulla di pubblicato si riscrive. C5: nel registro di atti non contano le voci numerate di una sola procedura (allegato, chiarimento, modello, lotto, quesito, verbale… quando la parola viene prima del numero: «Determina n. 12 – lotto 3» resta un atto), così una scheda con «Chiarimento n. 1…6» e il CIG della procedura resta `specific`/`cig_on_page`; un link che è un documento segue le soglie delle pagine (`document_list_with_procedure`, `document_list_with_object`) e la sola corrispondenza per parole (`document_object_tokens_only`) non decide; pagina senza testo → `not_decidable`/`empty_page` (`js_rendered` se è un guscio a script); corpo oltre i 3 MB archiviati → `not_decidable`/`body_truncated` al posto di `generic` per assenza della procedura e di C6 `absent`. Pagina letta (`page_ok`) solo con curl rc 0 (o 63, taglio voluto a 20 MB): una risposta interrotta è `page_error`, anche nella riclassificazione dei giri già misurati; un documento interrotto (`curl_<rc>`) o una pagina XHTML che inizia con `<?xml` non è un documento. C6: esclusione di manuali, guide, loghi e simili a parole intere, sul nome del file e non sulle cartelle, e non sui testi che nominano un atto («Verbale di verifica requisiti» è un documento), salvo privacy, cookie, informativa, istruzioni, accessibilità, condizioni d'uso e regolamento della piattaforma, che escludono sempre («Avviso cookie» non è un documento); URL fra apici anche negli href `javascript:` e nell'onclick di `<button>`/`<input>`, letti a parte dagli `<a>`, così un `<a>` dentro un `<button>` resta un link; un comando a script con testo da documento senza URL leggibile → `not_decidable`/`script_only_document`, esclusi i comandi di schede, stampa e blocchi a scomparsa (`showTab(…)`, `window.print()`, `toggle`/`collapse`). Meta refresh seguito solo con ritardo ≤ 5 s, fuori da commenti e `<noscript>`, URL decodificato e solo http/https; curl con `--proto =http,https`, nessuna pagina, refresh o documento chiesto a un host che risolve a un indirizzo non pubblico (`non_public_target`; i redirect HTTP interni a curl restano limitati al solo schema). Pagine decodificate col charset dichiarato (intestazione, poi `<meta charset>`, poi UTF-8, poi cp1252). `verify-warc`: esito `truncated` per i documenti collegati direttamente oltre i 3 MB, elencato in `not_ok` ma senza codice d'uscita 1 (che resta per prove mancanti o diverse); `sample` e `supplement` ripartibili (scrittura in un'unica transazione dopo il manifest; i giri di `supplement` confermati stanno nella tabella `supplement_rounds`, così un giro le cui URL sono poi escluse non perde il numero); `review` non riscrive un CSV con etichette senza `--force`; `export` scrive la versione con cui ogni esito è stato classificato (finché questa versione non ha un numero il codice resta `pvl-L2-0.3`, e la colonna non distingue gli esiti delle regole nuove da quelli della 0.3: va alzata insieme al numero); `evaluate` non dà `meets_threshold` con chiavi superate. i redirect HTTP si controllano sull'indirizzo che ha risposto: se non è pubblico la risposta si scarta e non si archivia. Limiti: prima della richiesta si controllano i soli indirizzi IPv4 (le richieste usano `curl -4`); la richiesta di un redirect parte prima del controllo |
| rete, tutti i metodi | 2026-12-30 | #6: controllo unico degli indirizzi interni (`core/netguard.py`) per curl, requests, urllib e browser, prima solo nel livello 2 PVL. Se un link o un redirect porta a un indirizzo privato, di loopback o locale, la risposta si scarta e non si archivia né si fotografa nulla (errore `non_public_target`); l'esito è `connect_error`, perché da Internet quella pagina non si apre, e resta soggetto alla regola dei 3 giorni. Con il proxy di casa decide il nome dell'URL finale. Solo schemi http e https. Vale dalla prossima misura, nulla di pubblicato si riscrive |

## Registro delle revisioni (strumenti AT, versione «prossima», correzioni della verifica del 28/12/2026)
Valgono dal giro successivo; gli esiti già pubblicati non si riscrivono.

| versione | data | cambiamento |
|---|---|---|
| at-confirm-0.1.5 | prossima | imbuto di conferma dei negativi (`tools/at/confirm_negatives.py`): home con status ≥ 400 o senza risposta → `home_unreachable`; home senza link → `home_empty`; un candidato con «trasparen/transparen» in testo, attributi o indirizzo → `text_hit` (anche il testo visibile cerca «transparen»); un candidato in errore o con status ≥ 400 → `candidate_unreachable`; screenshot assente o OCR fallito (tesseract assente o codice d'uscita ≠ 0, campo `ocr_status`) → `check_incomplete`. `confirmed_negative` solo se nessuno di questi casi. Un errore su un interruttore o su una voce di menu non salta gli altri (conteggio `failed` nel passo). La ripresa rifà gli `error` (al più 3 tentativi) e regge un'ultima riga troncata |
| at-confirm-0.1.5 | prossima | correzioni della verifica del 28/12/2026, valgono dal giro successivo (gli esiti già pubblicati non si riscrivono): imbuto di conferma dei negativi (`tools/at/confirm_negatives.py`): home con status ≥ 400 o senza risposta → `home_unreachable`; home senza link → `home_empty`; un candidato con «trasparen/transparen» in testo, attributi o indirizzo → `text_hit` (anche il testo visibile cerca «transparen»); un candidato in errore o con status ≥ 400 → `candidate_unreachable`; screenshot assente o OCR fallito (tesseract assente o codice d'uscita ≠ 0, campo `ocr_status`) → `check_incomplete`. `confirmed_negative` solo se nessuno di questi casi. Un errore su un interruttore o su una voce di menu non salta gli altri (conteggio `failed` nel passo). La ripresa rifà gli `error` (al più 3 tentativi) e regge un'ultima riga troncata |
| at-confirm-0.1.5 | prossima | correzioni della verifica del 28/12/2026, valgono dal giro successivo (gli esiti già pubblicati non si riscrivono): imbuto di conferma dei negativi (`tools/at/confirm_negatives.py`): home con status ≥ 400 o senza risposta (status della prima risposta, prima della challenge) → `home_unreachable` al posto di `confirmed_negative`, ma la home si esplora comunque e può dare `found_section` (challenge JS risolte, home 404 con la pagina vera); home senza link → `home_empty`; un candidato con «trasparen/transparen» in testo, attributi o indirizzo → `text_hit` (anche il testo visibile cerca «transparen»); un candidato in errore o con status ≥ 400 → `candidate_unreachable`; screenshot assente o OCR fallito (tesseract assente o codice d'uscita ≠ 0, campo `ocr_status`) → `check_incomplete`. `confirmed_negative` solo se nessuno di questi casi. Un errore su un interruttore o su una voce di menu non salta gli altri (conteggio `failed` nel passo; il limite di 20 interruttori conta solo quelli aperti). La ripresa rifà gli `error` (al più 3 tentativi) e regge un'ultima riga troncata |
| at-browser-0.3.1 | prossima | `browser_sections.candidates` guarda tutte le sezioni `waf_blocked` dell'ente in tutte le mappe e tiene la prima con la prova del browser (prima: la prima sezione della prima mappa, anche senza prova); `l5_candidates` tiene la prima sezione KO con prova L5, non la prima KO |
| at-tls-0.1.1 | prossima | Chrome apre anche l'URL di partenza della sezione: il difetto TLS si segnala se l'host di partenza o quello d'arrivo dopo i redirect danno un errore di certificato |
| strumenti AT | prossima | `additions.write` sostituisce per (ente, URL, label) come da docstring e toglie una label intera solo su richiesta (`replace_label`, `--replace-label`; rifiutato con zero record se la label ha righe: `tls_sections --additions` e `browser_sections` stampano il motivo ed escono con codice 1 senza scrivere); scrive in modo atomico sotto lucchetto `<file>.lock` (il file del lucchetto resta) e si ferma su una riga illeggibile. Le label che sono un insieme completo si sostituiscono intere come prima (at-tls da `tls_sections --additions`, at-homecc e at-l5home da `browser_sections`): le sezioni smentite escono dal file. at-browser-2026-12 si sostituisce per chiave, perché `candidates` vede solo gli enti ancora non misurati: prima un rilancio dopo `make_real_data` toglieva le sezioni degli enti già integrati, che tornavano «non misurati»; ora restano. Ripresa comune `tools/at/resume.py` in confirm_negatives (anche `--redo-outcomes`), tls_sections (anche `--additions`), cache di Chrome, `browser_sections.load_countercheck` e l5_countercheck: un'ultima riga troncata si salta; in confirm_negatives, tls_sections e l5_countercheck gli errori si rifanno (al più 3 volte), nella cache di Chrome no (l'errore di Chrome è la misura del difetto TLS); l5_countercheck esce con codice 1 dopo 10 errori di fila senza scrivere `.finished`. `strumenti/fixture_da_misure.py` ricalcola gli attesi su tutte le fixture presenti e, se l'atteso di una fixture già registrata cambia, non scrive nulla senza `--accept-changes` |
