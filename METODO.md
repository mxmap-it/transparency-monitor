# Metodo — versione 1.2.1 (5/11/2026; 1.2.0 e 1.1.0-beta restano descritte sotto)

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

## Piattaforma
Solo con prova (host del fornitore, `generator` dichiarato, nome del fornitore nella pagina); altrimenti «ignota».
Gli indizi (es. percorso `/L190/`, tema Bootstrap Italia) stanno in `indizi` e non sono attribuzioni. Regole in
`piattaforme.py`. WordPress, Drupal, Joomla, Liferay sono CMS dichiarati, non fornitori.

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
- La scoperta dalla home non vede menu generati via JavaScript.
- «Bloccato» con 403 a entrambi i client senza firma può essere un sito rotto: si conferma con `browser`.
- `bloccato da robots.txt` su un host di servizio (es. host che ospita solo i file XML) è comunque un filtro che
  impedisce l'indicizzazione di contenuti della sezione.

## Registro delle revisioni
| versione | data | cambiamento |
|---|---|---|
| 1.0.0 | 2026-11-03 | prima versione (pilota 2 × 200 enti, censimento completo) |
| 1.1.0-beta | 2026-11-04 | verifica estesa: identità, due origini, conferma in due giri, log grezzi, caratterizzazione, terza via PVL |
| 1.2.0 | 2026-11-04 | correzioni dalla diagnosi della beta (DIAGNOSI-BETA.md): ritmo per IP nel giro, conferma per esito a ≥ 60 min, niente ripiego sull'host L.190, TLS mai WAF, tls_finale dopo redirect, firme Seeweb, UA nuovi, errori completi |
| 1.2.1 | 2026-11-05 | ricerca interna valutata solo su pagine accettate (Playwright anche dove la sezione è accettata); home con certificato non valido = «tls invalido» con rilettura senza verifica e navigazione se il contenuto si legge (decisione di Fabio); pacing per IP unificato (core/pacing.py, /64 per IPv6, backoff 429/509); attesi.json rigenerato, nessun esito di fixture cambiato |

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
