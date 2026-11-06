# Metodo di probing e testing (probe-0.1, bozza 6/11/2026)

Stato: **probe-0.2** (6/11 sera: origine residenziale via tunnel SSH inverso, decisione di Fabio; P1-P8 chiuse il 6/11) (P1, P5 riformulate da Fabio, le altre accettate come proposte). Nessuna riga di codice ancora scritta per le parti nuove (origine residenziale, browser, screenshot, OONI). Vale per PVL livello 1 e per AT (R4). Le decisioni aperte sono in fondo (P1-P8).

Principio guida (Fabio, 6/11): **non possiamo sbagliare**. Ne discendono tre regole:

1. **Nessun KO da una sola origine o da un solo tipo di client.** Un errore visto dal server (IP di datacenter) può dipendere dall'IP o dal client, non dal sito.
2. **Ogni esito negativo ha una causale diagnosticata nel dettaglio**, con il materiale grezzo salvato in locale per poterlo riprocessare (anche con un LLM) senza rifare la richiesta.
3. **La prova visiva (screenshot) si scatta solo alla chiusura**, quando il problema è confermato, e va nel profilo della notifica.

## 1. Perché serve un'origine residenziale con un browser vero

Un esito negativo dal server può avere quattro cause molto diverse:

| causa | esempio osservato | che cosa significa |
|---|---|---|
| il sito è davvero rotto | DNS inesistente, 404 su tutti i client | non conformità del sito |
| blocco per IP/ASN di datacenter | Halley/Boxxapps lascia cadere le connessioni da alcuni IP (DIAGNOSI-BETA) | **accesso parziale**: il dato non è accessibile a tutti |
| blocco per tipo di client | WAF che respinge `curl` o user agent non-browser, pagine che richiedono JavaScript | **accesso parziale** |
| problema della nostra origine | uscita Tor che non si connette, rete del server | nessuna conclusione sul sito (`origin_error`) |

Solo confrontando **origini diverse con lo stesso client** e **client diversi dalla stessa origine** si separano queste cause. Per questo la misura diventa una matrice.

### Matrice origine × client

| | `curl` (client HTTP) | `chromium` headless (browser vero) |
|---|---|---|
| `server` (datacenter, Scaleway) | misura di base, di massa | diagnosi di dettaglio |
| `tor/<slot>` | conferma (non affidabile per Halley) | solo se serve |
| `residential` (computer desktop di Fabio, di notte) | conferma di rete | conferma e **screenshot di chiusura** |

### Regole di inferenza (accesso parziale)

Il caso si apre quando la misura di base (`server` + `curl`) non dà `ok_reachable` con documento accessibile. Le celle successive decidono la causale:

| server+curl | server+chromium | residential+curl | residential+chromium | causale (`access_scope`) | è una violazione? |
|---|---|---|---|---|---|
| KO | KO | KO | KO | `unavailable_everywhere`: il sito è inaccessibile | sì, piena |
| KO | KO | ok | ok | `datacenter_blocked`: blocco per IP/ASN di datacenter | **sì, accesso parziale** |
| KO | ok | KO | ok | `client_blocked`: blocco dei client non-browser (UA, fingerprint, JavaScript obbligatorio) | **sì, accesso parziale** |
| KO | KO | KO | ok | `datacenter_and_client_blocked` | **sì, accesso parziale** |
| KO | ok | ok | ok | `client_blocked_datacenter_only`: il server blocca curl solo da datacenter | **sì, accesso parziale** |
| KO | — | ok | — | `not_reproduced` se le altre celle sono ok, altrimenti caso aperto | da decidere con le altre celle |
| ok | — | — | — | nessun caso | no |

Distinguere «user agent da crawler» da «limite dei datacenter» richiede anche una variante: lo stesso `curl` con lo user agent di un browser reale (dichiarato nel manifest, **mai** Googlebot o crawler AI). Se `curl` passa con lo user agent da browser e non con il nostro, la causale è `ua_filtered`. Lo user agent di progetto resta quello predefinito; la variante serve solo come diagnosi e lo si scrive nell'esito.

L'accesso parziale è una violazione (Fabio, 6/11): il dato pubblico deve essere accessibile a chiunque, non solo a chi usa un certo browser da una certa rete. Lo si registra però con la causale, così nessuno può dire che abbiamo scambiato un nostro limite per un difetto dell'ente.

## 2. Regole operative dell'origine residenziale

**Architettura (probe-0.2, decisione di Fabio 6/11 sera): il tunnel, non la flotta sul desktop.**
Il desktop NON esegue le misure di volume: tiene solo un **tunnel SSH inverso** verso il server
(`tools/residential/tunnel.ps1`, attività pianificata con riconnessione automatica), che espone sul
server un SOCKS5 su `127.0.0.1:1080` la cui uscita — **DNS compreso** (`socks5h`, e Chromium manda i
nomi al proxy) — è la linea di casa. È come una VPN con IP residenziale: tutto il software gira sul
server (stesso Pacer, stessa scala di client, parallelismo pieno) e sceglie l'origine
`residential/<slot>` (core/origins.py). Meno software, una sola orchestrazione.

- **Più linee**: ogni linea di casa (amici consenzienti compresi) è uno slot con la sua porta
  (`RESIDENTIAL_TUNNELS` / env `VPA_RESIDENTIAL_TUNNELS="nome:porta,…"`), registrata come origine a sé
  con IP/ASN nello snapshot. La banda del tunnel è quella di casa (Fabio: ~30 Mbit): il parallelismo
  per origine residenziale resta nelle decine, mai oltre, e il ritmo per host vale come sempre.
- **Limite d'impronta, dichiarato**: via tunnel l'impronta è «Chromium headless su Linux con IP
  residenziale». Il **vero Chrome su Windows** sul desktop resta il gradino FINALE di conferma
  (agent.mjs nativo / undetected-chromedriver) per i casi che respingono anche il tunnel.
- **Dove (gradino finale)**: il computer desktop Windows da cui gira Claude desktop. Attività pianificata (R4.4).
- **Quando**: quando serve, anche di giorno (decisione di Fabio, 6/11 sera, che supera la finestra 01-06 della prima stesura). Unico vincolo: non sovraccaricare il PC — decine di richieste in parallelo vanno bene, mai migliaia di istanze; la distribuzione resta per host/IP (una coda per host, ≥5 s dentro la coda), `--parallel` con tetto 32. Il job pianificato delle 01:00 resta come passata di base notturna. Server e Tor girano h24.
- **Browser**: Chromium headless di Playwright **con le funzionalità stealth/anti-rilevamento attive** (decisione di Fabio, 6/11), **profilo dedicato e temporaneo** in una cartella del progetto, mai il profilo o i cookie del Chrome principale. Nessuna estensione, nessun login.
- **Che cosa misura**: solo la lista di casi aperti preparata dal server (`case_list`), firmata con sha256 e scaricata dal repo dati. Nessuna esplorazione libera. **Nella lista entra ogni caso in cui anche Chromium headless è respinto dal server** (candidato `blocked_waf_ip` della scala di client, METODO at-map): se dal residenziale passa, è blocco datacenter; se no, blocco per tutti.
- **Ritmo**: almeno 5 s fra richieste allo stesso host, come dalle altre origini.
- **Rete**: la linea di casa di Fabio. Si registrano IP pubblico, ASN e operatore all'inizio di ogni notte (`origin_snapshot`).
- **Restituzione**: i risultati tornano al server come file (`residential/<night>/…`), il server li unisce. Nessun servizio esposto sul desktop.

## 3. Diagnosi di dettaglio con browser (Playwright)

Si attiva **per ogni esito che non sia** «documento disponibile direttamente» (`ok_reachable` con contenuto atteso). Quindi anche per redirect alla home, soft-404, login, WAF, errori di rete.

Si esegue prima dal server (`server` + `chromium`), poi dal residenziale se il caso resta aperto.

Che cosa si salva per ogni misura browser (`capture`), in locale, compresso:

| file | contenuto | dimensione tipica | livello |
|---|---|---|---|
| `meta.json` | URL, origine, client, versione browser, tempi, esito, catena di redirect | < 5 KB | sempre |
| `net.har` (gzip) | tutte le richieste e risposte con intestazioni, senza i corpi binari | 10-200 KB | sempre |
| `dom.html` (gzip) | DOM dopo il rendering (dopo `networkidle` o 20 s) | 5-100 KB | sempre |
| `text.txt` | testo visibile della pagina, per la rilettura LLM | 1-30 KB | sempre |
| `console.jsonl` | messaggi della console ed errori JavaScript | < 10 KB | sempre |
| `tls.json` | catena dei certificati, emittente, scadenza, nomi | < 10 KB | se HTTPS |
| `body.<ext>` | il documento se è un file (PDF, ZIP), con sha256 | variabile, limite 20 MB | se scaricabile |
| `screenshot.webp` | vedi §4 | 30-80 KB | **solo alla chiusura** |

Il pacchetto serve a due cose: rispondere a «perché non si vede il file?» con le prove, e permettere una diagnosi LLM successiva sul solo materiale salvato (`diagnosis`), senza rifare richieste al sito. La diagnosi LLM è sempre **una proposta**, segnata come tale, mai l'esito: l'esito resta deterministico (regole in `classify`).

## 4. Screenshot di chiusura

- Si scatta **solo quando il caso si chiude come confermato**: per gli errori di rete dopo la regola dei 3 giorni, per gli altri dopo la conferma dal residenziale. Mai alla prima misura.
- Origine: `residential` + `chromium` (è ciò che vede un cittadino). Se il residenziale vede la pagina e il server no, si scattano **due** screenshot: la pagina vista da casa e l'errore visto dal server. Insieme documentano l'accesso parziale.
- Errore di rete: Chromium mostra la propria pagina d'errore (`ERR_CONNECTION_TIMED_OUT`, `ERR_NAME_NOT_RESOLVED`…). Si fotografa quella, con URL e ora sovrimpressi in una fascia in basso.
- Formato: WebP qualità 60, viewport 1280×800, solo la parte visibile (niente pagina intera), obiettivo **< 80 KB**. Si registra sha256.
- Fascia sovrimpressa: URL, data e ora UTC, origine, versione del metodo. Niente dati personali.

## 5. OONI: che cosa ci dà e come lo usiamo

OONI (Open Observatory of Network Interference) misura la censura di rete. Lo strumento principale è **Web Connectivity**. Per ogni URL:

1. risolve il nome con il resolver di sistema;
2. apre una connessione TCP verso ogni IP;
3. fa l'handshake TLS;
4. fa una GET HTTP.

Poi confronta tutto con una **misura di controllo** fatta da un test helper su una rete non censurata. Classifica il risultato come `dns`, `tcp_ip`, `http-failure`, `http-diff` o accessibile. Gli errori hanno un vocabolario standard, per esempio `generic_timeout_error`, `connection_refused`, `connection_reset`, `eof_error`, `dns_nxdomain_error`, `ssl_invalid_hostname`, `ssl_unknown_authority`.

### Che cosa ci serve

- **Il metodo differenziale** (sonda contro controllo) è esattamente la nostra matrice: il residenziale fa da sonda, il server da controllo, o viceversa. Lo adottiamo come concetto.
- **La scomposizione per livello** (DNS → TCP → TLS → HTTP), con l'errore del primo livello che fallisce. Oggi `curl` ci dà solo l'errore finale. La scomposizione dice se il blocco è un RST a livello TCP (tipico di firewall per IP), un timeout dopo il SYN (blocco silenzioso, come Halley), un reset dopo il ClientHello TLS (filtro per SNI) o una risposta HTTP diversa (WAF).
- **Il vocabolario degli errori**: lo adottiamo in `failure` per avere esiti confrontabili con la letteratura sulla censura.
- **Il formato dei dati**: è aperto e documentato. Le nostre misure di rete si possono esportare in un formato compatibile.

### Che cosa non ci dà

- Non esegue JavaScript, non scatta screenshot e non vede i documenti dietro portali dinamici. Il browser resta necessario.
- `http-diff` è pensato per la censura degli ISP. Un blocco lato server per IP o per paese appare come «diff» e OONI stesso lo tratta come possibile falso positivo. Non distingue «il sito blocca i datacenter» da «l'ISP censura»: per noi lo fa la matrice.
- Il test helper pubblico di OONI riceve gli URL che misuriamo, e caricare le misure sul collector OONI le **pubblica**. Entrambe le cose sono comunicazioni a terzi: **vietate senza decisione di Fabio** (P5).

### Come lo integriamo (decisione di Fabio, 6/11)

1. **OONI Probe è lo strumento dei livelli di rete**, non un'opzione: per ogni caso aperto si esegue `miniooni` (progetto ooni/probe-cli, versione fissata nel manifest) con Web Connectivity, e `urlgetter` per i passi singoli, da ogni origine (server, Tor, residenziale). Niente scanner di rete scritto da noi.
2. **Tassonomia degli errori: quella di OONI, senza reinventarla.** Il campo `failure` di `measurement` e di `net_step` contiene la stringa di errore OONI così com'è (specifica ooni/spec, «df-007-errors»: `generic_timeout_error`, `connection_refused`, `connection_reset`, `eof_error`, `dns_nxdomain_error`, `dns_no_answer`, `ssl_invalid_hostname`, `ssl_unknown_authority`, `ssl_invalid_certificate`, ecc.), più `failed_operation` (`resolve`, `connect`, `tls_handshake`, `http_transaction`…) e la `blocking` di Web Connectivity. Si copia nel repo l'elenco della specifica con sha256 e versione; un errore fuori elenco si registra com'è (`unknown_failure: …`), mai rinominato. Le nostre categorie (`outcome`, `access_scope`) restano sopra, derivate dalle stringhe OONI con una tabella di corrispondenza pubblicata.
3. **Misure grezze OONI conservate intere** (JSONL di `miniooni`) nel `capture`, così chiunque le rilegge con gli strumenti OONI.
4. **Niente URL a terzi e niente pubblicazione**: test helper `oohelperd` ospitato da noi sul server e caricamento sul collector disattivato, finché Fabio non decide diversamente. Da verificare sulla versione scelta: le opzioni di `miniooni` per test helper personalizzato e senza caricamento; se mancano, si valuta con Fabio prima di procedere.
5. **Dati pubblici OONI per l'Italia** (solo lettura): per controllare se un host PA risulta bloccato da qualche ISP italiano. Caso raro, ma escluderlo rafforza la conclusione «è il sito, non la rete».

### Verifica sul server (6/11/2026)

- **Versione**: OONI probe-cli v3.31.1, binari ufficiali di release in `vendor/ooni/v3.31.1/` (fuori dal repo). sha256 `miniooni-linux-amd64` 3631d772…21a6, `oohelperd-linux-amd64` 9f6d4569…1c8d. La release non pubblica checksum: valgono i nostri, e il sorgente della stessa release è scaricato accanto.
- **Tassonomia**: le 48 stringhe di errore sono estratte dal sorgente (`internal/netxlite/errno.go`, sha256 nel file) in `tools/ooni/failures-v3.31.1.txt`, senza modifiche.
- **Caricamento**: `-n` (`--no-collector`) esiste e funziona: nessuna misura caricata.
- **Contatti esterni del binario ufficiale**, anche con `-n`: `api.ooni.io` (elenco dei test helper), Cloudflare DoH, STUN di Google (IP pubblico); `oohelperd` risolve i nomi con `dns.google`. Web Connectivity prende il test helper da api.ooni.io, quindi manderebbe gli URL a `th.ooni.org`.
- **OONI autonomo (decisione di Fabio, 6/11: autonomo, con poco codice)**. `tools/ooni/build.sh` ricompila miniooni e oohelperd dal sorgente ufficiale della stessa release (moduli inclusi, Go 1.27.3 ufficiale in `~/opt/go`, sha256 verificato) con **tre modifiche di poche righe**, attive solo con variabili d'ambiente: IP della sonda da `VPA_PROBE_IP` invece delle ricerche STUN/HTTP; niente ricerca dell'IP del resolver; `oohelperd` con il resolver di sistema invece di dns.google (`VPA_TH_SYSTEM_DNS`). `tools/ooni/backend.py` (40 righe) sostituisce il backend OONI in locale: risponde solo all'elenco dei test helper, indicando il nostro `oohelperd`, e registra ogni altra richiesta. Misure, classificazione e stringhe di errore restano codice OONI non modificato. Verificato: con `urlgetter` e con `web_connectivity` il log mostra solo connessioni ai siti misurati e a 127.0.0.1. Binari `miniooni-vpa` d602bd72…2d52c, `oohelperd-vpa` ae53d19b…e3c6. Porte: backend 127.0.0.1:18767, oohelperd 127.0.0.1:18765 (18080 è occupata).
- **Integrazione (pvl-L1-0.2)**: `core/ooni.py`. Su ogni esito dal server che non sia `ok_reachable`, si esegue `urlgetter` sull'URL (o sull'ultimo salto del meta refresh) e **OONI decide il basso livello**: se fallisce in `resolve`, `connect` o `tls_handshake`, l'esito è quello della tabella `OUTCOME_BY_FAILURE`; una stringa OONI fuori tabella dà `network_other` e resta registrata com'è. Se OONI arriva all'HTTP mentre curl aveva un errore di rete, l'esito è `network_disagreement`, che è di rete e quindi passa per la regola dei 3 giorni. HTTP e contenuto (soft-404, login, WAF) restano nostri. La misura OONI grezza si conserva intera in `lavoro/ooni/raw/<sha256>.json.gz`; l'export porta `curl_outcome`, `ooni_failure`, `ooni_failed_operation`, `ooni_http_status`, `ooni_measurement_sha256`. Un test verifica che la tabella usi solo stringhe dell'elenco OONI (ne ha già colta una inventata). `web_connectivity` con il nostro controllo è pronto per il residenziale.
- **Prova con lo scanner integrato** (run `smoke-2026-11-06`, 11 URL dal server, `diagnosi/ooni-smoke-2026-11-06/level1.csv`): 7 `ok_reachable`; expired.badssl.com `tls_invalid` (OONI `ssl_invalid_certificate`/`tls_handshake`); dominio inesistente `dns_error` (`dns_nxdomain_error`/`resolve`); sintel → ariaspa.it `timeout` (OONI `generic_timeout_error`/`connect` sulla porta 80); egov.halleysardegna.com `empty_page` (HTTP 200 con 27 byte, livello di contenuto, nostro).
- **Prova sugli 8 URL della prova di fumo** (dal server, prima dell'integrazione): 8/8 `failure = null`, codice 200 sia dalla sonda sia dal controllo. Casi negativi: dominio inesistente → `dns_nxdomain_error` / `resolve`; certificato scaduto (expired.badssl.com) → `ssl_invalid_certificate` / `tls_handshake`; egov.halleysardegna.com oggi raggiungibile dal server (coerente con DIAGNOSI-BETA). Misure grezze in `diagnosi/ooni-smoke-2026-11-06/`.
- **Tor**: `urlgetter` non ha un'opzione per un proxy SOCKS esterno; ha `Tunnel=tor`, che avvia un proprio Tor. Da provare.
- **Spazio disco sul server**: 49 GB liberi (95% usato). Il livello `forensic` (6-30 GB stimati) ci sta, ma al limite: va deciso dove tenere HAR e DOM prima del giro grande.

## 6. Flusso

```mermaid
flowchart TD
    A[URL da misurare<br/>campione livello 1] --> B[server + curl<br/>misura di base]
    B -->|ok_reachable<br/>documento diretto| Z1[esito ok<br/>nessun caso]
    B -->|origin_error| B2[riprova da altra origine<br/>nessuna conclusione sul sito]
    B2 --> B
    B -->|qualunque altro esito| C[apri caso<br/>case.status = open]
    C --> D[livelli di rete stile OONI<br/>DNS - TCP - TLS - HTTP<br/>dal server]
    C --> E[server + chromium<br/>capture: HAR, DOM, testo, console]
    D --> F{errore di rete?}
    E --> F
    F -->|sì| G[regola dei 3 giorni<br/>ricontrollo giornaliero dal server]
    G -->|un giorno ok| Z2[not_reproduced<br/>caso chiuso senza KO]
    G -->|3 giorni KO| H[in lista case_list<br/>per la notte]
    F -->|no: WAF, login, soft-404,<br/>redirect alla home, 4xx| H
    H --> I[residenziale 01-06<br/>curl + chromium<br/>stessi livelli di rete]
    I --> J{matrice origine x client}
    J -->|ok ovunque tranne server+curl<br/>e il problema non si ripete| Z2
    J -->|KO ovunque| K[unavailable_everywhere]
    J -->|ok da casa, KO da datacenter| L[datacenter_blocked<br/>accesso parziale]
    J -->|ok solo con browser| M[client_blocked o ua_filtered<br/>accesso parziale]
    K --> N[conferma: case.status = confirmed]
    L --> N
    M --> N
    N --> O[screenshot di chiusura<br/>WebP < 80 KB<br/>da casa e, se parziale, dal server]
    O --> P[pacchetto prove<br/>evidence bundle con sha256]
    P --> Q[diagnosi LLM facoltativa<br/>solo come proposta]
    P --> R[profilo notifica<br/>nessun invio senza decisione di Fabio]
```

## 7. Modello dei dati

```mermaid
erDiagram
    TARGET ||--o{ MEASUREMENT : "misurato da"
    TARGET ||--o| CASE : "apre"
    ORIGIN_SNAPSHOT ||--o{ MEASUREMENT : "origine"
    MEASUREMENT ||--o{ NET_STEP : "livelli di rete"
    MEASUREMENT ||--o| CAPTURE : "materiale browser"
    CASE ||--o{ MEASUREMENT : "serie"
    CASE ||--o{ SCREENSHOT : "prova di chiusura"
    CASE ||--o| EVIDENCE_BUNDLE : "pacchetto"
    CAPTURE ||--o{ DIAGNOSIS : "rilettura LLM"
```

### `target`
| campo | tipo | note |
|---|---|---|
| `target_id` | text | sha256 dell'URL normalizzato |
| `url` | text | come pubblicato in BDNCP/AT |
| `product` | text | `pvl` \| `at` |
| `source_refs` | json | CIG, codice ente, fonte |
| `host`, `model` | text | dal dedup R3.1 |
| `sample_reason` | text | `full_host`, `month:YYYY-MM`, `model_minimum` |

### `origin_snapshot` (uno per origine per giro o per notte)
| campo | tipo | note |
|---|---|---|
| `snapshot_id` | text | |
| `origin_id` | text | `server`, `tor/<slot>`, `residential` |
| `public_ip`, `asn`, `as_org`, `country` | text | rilevati all'inizio |
| `is_datacenter` | bool | da ASN |
| `started_at`, `ended_at` | ts | |

### `measurement`
| campo | tipo | note |
|---|---|---|
| `measurement_id` | text | |
| `target_id`, `snapshot_id`, `case_id` | text | |
| `client` | text | `curl`, `curl_browser_ua`, `chromium` |
| `client_version`, `user_agent` | text | sempre registrati |
| `ts` | ts UTC | |
| `outcome` | text | vocabolario di `level1.classify` |
| `failure` | text | vocabolario OONI del primo passo fallito |
| `failed_step` | text | `dns`, `tcp`, `tls`, `http`, `render`, null |
| `status`, `final_url`, `redirects`, `bytes`, `body_sha256`, `content_type` | | |
| `signals` | json | `not_https`, `redirect_to_home`… |
| `document_found` | bool | il file atteso è stato raggiunto direttamente |
| `method_version` | text | `pvl-L1-0.1`, `probe-0.1`… |

### `net_step` (livelli di rete stile OONI)
| campo | tipo | note |
|---|---|---|
| `measurement_id`, `seq` | | |
| `step` | text | `dns_system`, `dns_alt`, `tcp_connect`, `tls_handshake`, `http_request` |
| `target` | text | nome, IP:porta o SNI |
| `t_start_ms`, `t_end_ms` | int | |
| `failure` | text | `null` se ok, altrimenti vocabolario OONI |
| `detail` | json | IP risolti, versione TLS, cifrario, catena certificati, intestazioni |

### `capture` (materiale browser, file in `captures/<case_id>/<measurement_id>/`)
| campo | tipo | note |
|---|---|---|
| `measurement_id` | text | |
| `har_path`, `dom_path`, `text_path`, `console_path`, `tls_path`, `body_path` | text | relativi, gzip dove sensato |
| `files_sha256` | json | sha256 per file |
| `render_wait` | text | `networkidle` \| `timeout_20s` |
| `total_bytes` | int | |

### `case`
| campo | tipo | note |
|---|---|---|
| `case_id` | text | |
| `target_id` | text | |
| `status` | text | `open` → `ko_provisional` → `awaiting_residential` → `confirmed` \| `not_reproduced` \| `origin_inconclusive` |
| `access_scope` | text | `unavailable_everywhere`, `datacenter_blocked`, `client_blocked`, `ua_filtered`, `datacenter_and_client_blocked`, `client_blocked_datacenter_only` |
| `characteristic` | text | C2, C3, C4 (PVL) o regola AT |
| `ko_days` | json | giorni UTC (regola dei 3 giorni) |
| `opened_at`, `closed_at` | ts | |
| `matrix` | json | esito per cella origine × client |

### `screenshot`
| campo | tipo | note |
|---|---|---|
| `case_id`, `measurement_id` | text | |
| `path`, `sha256`, `bytes` | | WebP, < 80 KB |
| `role` | text | `citizen_view` (residenziale) \| `datacenter_view` (server) |
| `overlay` | json | URL, ora UTC, origine, metodo |

### `evidence_bundle`
| campo | tipo | note |
|---|---|---|
| `case_id` | text | |
| `manifest_path`, `manifest_sha256` | text | elenca ogni file con sha256 |
| `created_at`, `method_version` | | |

### `diagnosis`
| campo | tipo | note |
|---|---|---|
| `measurement_id` | text | |
| `model`, `prompt_sha256` | text | modello e prompt registrati |
| `proposed_cause`, `confidence`, `rationale` | text | **proposta**, mai esito |
| `agrees_with_outcome` | bool | per misurare quanto le regole sbagliano |

### Opzioni di raccolta (`capture_level`, nel manifest del giro)

| livello | quando | che cosa | costo indicativo |
|---|---|---|---|
| `minimal` | misura di base di massa | solo `measurement` (curl), niente file | ~1 KB per URL |
| `network` | ogni caso aperto | + `net_step` per ogni passo | ~5 KB |
| `forensic` | ogni caso aperto, con browser | + `capture` completo | 50-500 KB |
| `closing` | caso confermato | + `screenshot` e `evidence_bundle` | + 30-160 KB |

Stima: se il 10% dei 597.420 URL apre un caso, `forensic` vale circa 6-30 GB. È sostenibile sul server (da verificare lo spazio libero), ma non va nel repo dati: lì vanno solo `case`, `screenshot` e il manifest. HAR e DOM restano sul server, con sha256 pubblicato.

## 8. Decisioni aperte (per Fabio)

- **P1** [deciso 6/11] Nessun tetto fisso di URL per notte. L'unico limite è il ritmo per destinazione: ≥ 5 s fra richieste allo stesso host **e** allo stesso IP (molti host PA condividono l'IP del fornitore). Si massimizza lavorando in parallelo su IP diversi; il parallelismo si ferma solo alle risorse del desktop (CPU/RAM per Chromium, banda della linea) e alla finestra 01:00-06:00. Conto: 5 ore = 18.000 s, quindi al massimo 3.600 richieste per IP per notte; un URL costa circa 4-6 richieste allo stesso IP (curl, curl con UA browser, Chromium, OONI), quindi ~600-900 URL per IP per notte, moltiplicati per il numero di IP distinti in lista.
- **P2** [accettata 6/11] Ordine delle conferme dal residenziale. Proposta: prima chi ha superato la regola dei 3 giorni, poi gli esiti non di rete.
- **P3** [accettata 6/11] Gli errori di rete visti solo dal server si confermano dal residenziale **dopo** i 3 giorni o **al posto** di essi? Proposta: dopo, così il residenziale fa meno lavoro e la regola resta una sola.
- **P4** [accettata 6/11] Variante `curl_browser_ua`. Proposta: solo per diagnosi, con lo user agent di un Chrome stabile reale, dichiarato nel manifest.
- **P5** [deciso 6/11] OONI è lo strumento dei livelli di rete e la sua tassonomia di errori si usa così com'è (§5). Resta aperto solo il caricamento sul collector OONI: escluso finché Fabio non decide.
- **P6** [accettata 6/11] Diagnosi LLM. Proposta: su richiesta, solo sul materiale salvato, registrando modello e prompt.
- **P7** [accettata 6/11] Conservazione di HAR e DOM. Proposta: 24 mesi sul server, poi solo manifest e screenshot.
- **P8** [accettata 6/11] Screenshot dal server per l'accesso parziale. Proposta: sì, perché insieme a quello da casa è la prova più chiara.

## Registro delle revisioni (probe)

| versione | data | modifica |
|---|---|---|
| probe-0.1 (bozza) | 2026-11-06 | OONI autonomo (build con 3 modifiche minime + backend locale), integrato in pvl-L1-0.2: OONI decide il basso livello. Prima:  verifica OONI v3.31.1 sul server: urlgetter + oohelperd locale come controllo (Web Connectivity manderebbe gli URL a th.ooni.org), tassonomia in tools/ooni/failures-v3.31.1.txt, prova 8+3 URL; P2-P4 e P6-P8 accettate; server e Tor h24, desktop solo di notte. P1 e P5 decise da Fabio: OONI (miniooni, Web Connectivity, urlgetter) come strumento dei livelli di rete con la sua tassonomia di errori senza rinomine; nessun tetto di URL per notte, solo ritmo ≥ 5 s per host e per IP. Prima stesura: matrice origine × client, origine residenziale notturna con Chromium headless dedicato, diagnosi browser su ogni esito non diretto, screenshot solo alla chiusura, accesso parziale come violazione con `access_scope`, livelli di rete stile OONI, modello dei dati e opzioni di raccolta (richiesta di Fabio, 6/11) |
