# Roadmap AT — misurazione dell'Amministrazione trasparente (at-roadmap-0.1, 6/11/2026)

Attua SPECIFICA §5 e dettaglia R4 della [ROADMAP](ROADMAP.md). Scritta mentre il giro PVL livello 1
(`2026-11-pvl`) corre da solo in cron: l'AT si costruisce ora, i suoi giri partono dopo i gate.
Principio (Fabio, 5/11): **l'AT è un osservatorio autonomo** — universo, norma, ciclo e metriche propri —
che **condivide il nucleo tecnico** con la PVL. Questa roadmap parte quindi dall'analisi di che cosa si
riusa, che cosa si adatta e che cosa è diverso per natura.

## 1. Che cosa riusiamo così com'è (nucleo già costruito e in produzione sul giro PVL)

| modulo / schema | che cosa fa | uso nell'AT |
|---|---|---|
| `core/pacing.py` | ritmo ≥ 5 s per IP di destinazione, un filo per IP, backoff su 429/509 | identico; stesso Pacer condiviso fra prodotti se i giri si sovrappongono |
| `core/origins.py` | origini `server`, `tor/<slot>` con circuiti isolati, `origin_id` su ogni misura | identico |
| `core/confirmation.py` | regola dei 3 giorni per gli esiti di rete | identica (già usata dal `recheck` AT 1.3.0) |
| `core/ooni.py` + build autonomo | OONI decide il basso livello (DNS/TCP/TLS), stringhe verbatim, misura grezza conservata | identico: si applica a ogni risorsa AT non direttamente accessibile |
| PROBING-METHOD.md (probe-0.1) | matrice origine × client, residenziale notturno, screenshot di chiusura, `access_scope` | identico: è già scritto per PVL **e** AT |
| `core/probes/` (basic, checks, locate, extended) | sonde HTTP, firme WAF, individuazione sezione AT | base dell'AT; `locate` è nato per l'AT |
| `core/robots.py`, `core/taxonomy.py` | profilo robots/meta/header per identità; blocchi per client | centrali nell'AT (art. 9: indicizzabilità è violazione, non indicatore) |
| `schemas/` (measurement, outcome, case, run_export, at_map 0.1) | contratti versionati | `at_map` è già definito; gli altri si estendono, non si duplicano |
| `scripts/` (giro.sh, sorvegliante, recheck, pvl_level1.sh come modello) | cron, istanza unica con flock, ripartenza, file `.finished` | stesso schema operativo |
| repo dati, manifest sha256, METODO versionato | pubblicazione riproducibile | identico: feed `at-*` accanto ai feed `pvl-*` |

## 2. Che cosa si adatta (c'è, ma nato per un prodotto o per la beta)

| pezzo | stato oggi | adattamento |
|---|---|---|
| `products/at/run.py`, `measure.py`, `outcome.py` (1.2.x/1.3.0) | funzionanti (pilota 223 enti, recheck 3 giorni), ma nomi interni italiani e tassonomia «per ente» monolitica | riscrittura sul nucleo nuovo = R4.3: identificatori in inglese al porting (SPECIFICA §0), esito **per risorsa** × origine × client, poi aggregato per ente; fixture di invarianza sul pilota come rete |
| `products/pvl/level1.py` | scanner URL con serie, 3 giorni, OONI, export | il motore `run_measures`/`series`/`final_outcome` si estrae in `core/` (es. `core/scanner.py`) e serve entrambi; l'AT misura **risorse**, non URL di gara |
| `classify()` PVL | esiti per un documento di gara (soft-404 sui bandi, login, …) | l'AT ha esiti suoi (sezione non individuata, fonti discordanti, noindex): tabella propria, stringhe OONI comuni |
| dashboard (exemptions.py, dummy R1.4) | drilldown riproducibile | stesso generatore per la vista AT della pagina ente |
| `at_provenienza`, censimento fonti (`run.py fonti`) | registro enti ANAC L.190 + IndicePA | diventa il seme di `at_map` (R4.1) |

## 3. Differenze e difformità di natura (non si riusano alla cieca)

1. **Unità di misura.** PVL: un URL dato (il link dell'avviso), 597.420 nel campione. AT: un **ente**
   (~30.700) che va prima **scoperto**: home → sezione AT → sottosezioni → host dei documenti. L'AT ha una
   fase di *discovery* (`at_map`) che la PVL non ha; l'URL non è l'input ma un prodotto della misura.
2. **Norma e violazioni.** PVL: d.lgs. 36/2023 (art. 27, 85 c.4), violazione = link assente/rotto/instabile.
   AT: d.lgs. 33/2013 (artt. 6-9, All. A), violazione = sezione assente, **non indicizzabile (art. 9)**,
   non navigabile dalla home, fonti discordanti. L'indicizzabilità, che nella PVL è un indicatore (C8),
   nell'AT è violazione piena: robots/meta/noindex passano da segnale a esito. Per questo **si anticipa in
   A1**: la mappa e il profilo robots (host istituzionale E host della sezione, catena per identità) si
   fanno insieme, perché costano 2-4 richieste per host; i blocchi attivi (browser) arrivano in A3.
   Dettaglio in METODO «at-map-0.1»: discovery a 5 vie, condizioni anomale come esiti (sezioni AT scoperte
   dai link PVL, URL L.190 superati, più sezioni vive, fonti discordanti).
3. **Client.** PVL livello 1 basta curl (+ OONI, + browser in diagnosi). AT **richiede il browser nella
   misura ordinaria**: menu JS, «tre accessi» (home, ricerca interna, URL diretti), DOM renderizzato. La
   scala di client (bot → curl UA browser → Playwright → Chrome reale) è parte del metodo AT, non solo
   della diagnosi; il costo per ente è 10-100 volte quello di un URL PVL.
4. **Esito composto.** PVL: un esito per URL×origine. AT: matrice **risorsa × origine × client** più un
   aggregato per ente (SPECIFICA §5.4) e il confronto fra le tre vie d'accesso. Lo schema `measurement`
   va esteso con `client` e `resource_id` (il modello dati di PROBING-METHOD §7 li ha già).
5. **Ciclo.** PVL: giro quando serve + ricontrollo 3 giorni. AT: **ciclo mensile** con diff per risorsa
   (migliorato/peggiorato/invariato), registro dei cambiamenti, ri-notifica. Il tempo è parte del dato.
6. **Perimetro per host.** PVL deduplica per modello di piattaforma (995 modelli = 50% dei CIG). AT ha
   piattaforme di trasparenza (trasparenza-pa.net serve migliaia di enti sullo stesso host): serve la
   stessa logica di famiglia/piattaforma ma per **hoster AT**, con il ritmo per IP che domina i tempi
   (un hoster con 2.000 enti a 5 s = 2,8 ore per una sola richiesta a ente).

## 4. Passi (A = AT; i numeri R4.x della ROADMAP restano i riferimenti)

| # | compito | riusa | nuovo | gate |
|---|---|---|---|---|
| A1 (=R4.1) **[prima stesura 6/11: products/at/map.py + indexability.py, prova su 8 enti della beta: 10 sezioni, 6 waf_blocked al bot, 2 blocked_robots_section, 4 anac_l190_stale; diagnosi/at-map-smoke-2026-11-06. Via 4 provata 6/11: coppie da cig_link.csv dedup per ente×host = 20.635 (15.091 enti) in lavoro/at-map/pvl-pairs-2026-11.csv; campione 300 → 222 sezioni vive; trasparenza-pa.net nega via robots `tutti (*)` (61) e Bingbot (57) ma consente Googlebot (7 bloccati): caso art. 9 sistemico da confermare nel pilota; diagnosi/at-map-cross-smoke-2026-11-06. Il cross-pvl pieno dopo la chiusura del giro 2026-11-pvl (ritmo per host non coordinato fra processi)]** | **`at_map` + profilo di indicizzabilità statica, insieme** (METODO at-map-0.1): discovery a 5 vie (`anac_l190`, `home_link`, `internal_search`, `pvl_link` dal run `2026-11-pvl`, `redirect`); per ogni risorsa, **subito** robots.txt dell'host istituzionale E dell'host della sezione (catena, per identità), meta/X-Robots-Tag; condizioni anomale come esiti (`anac_l190_stale`, `section_not_linked_from_home`, più sezioni vive, `sources_disagree`) | `run.py fonti`, `locate`, robots.py (RFC 9309), taxonomy (ROBOTS_IDENTITA), dedup/platforms, schema `at_map` | `products/at/map.py`; schema `at_map` 0.2 (indicizzabilità per identità, prove) | — |
| A2 (=R4.3) **[chiuso 6/11: verdetti in indexability.py; il porting di outcome.py si risolve in access_outcome + scala di client + catena (le correzioni della beta sono già regole del nucleo: TLS mai WAF, errore di rete del bot non è rifiuto, 429/509 limite, 5xx a tutti = server); aggregato descrittivo entity_summary per ente — la REGOLA del verdetto aggregato (basta una sezione indicizzabile o tutte?) è decisione di Fabio in A5]** | **tassonomia per risorsa**: porting di `outcome.py` sul nucleo; verdetti risorsa × origine × client × identità di at-map-0.1 (`indexable`, `blocked_robots_home`, `blocked_robots_section`, `blocked_noindex`, `blocked_waf_ua`, `blocked_waf_ip`, `blocked_challenge`, `login_required`, `rate_limited`, `unreachable`, `tls_invalid`, `not_decidable`), aggregato per ente; identificatori inglesi; fixture d'invarianza dal pilota | `classify` come modello, taxonomy, robots, confirmation, OONI | tabella esiti con codice inglese + etichetta italiana | — |
| A3 (=R4.2) **[fatto 6/11: core/clients.py (orchestratore + classify puro, 96 test verdi) e map.py --ladder; smoke sugli 8 enti: sulle 6 sezioni respinte anche Chromium headless prende 403 → blocked_waf_ip candidato dall'origine server (3), robots della sezione prevale su nziweb/dgegovpa; via internal_search implementata; Chrome reale e conferma da seconda origine restano per A5/A6; diagnosi/at-map-smoke-ladder-2026-11-06]** | **tre accessi + blocchi attivi** con scala di client: bot → curl UA browser → Playwright headless → Chrome reale sui respinti; ricerca interna valutata solo su pagine accettate; i blocchi attivi (WAF/challenge/datacenter) completano l'indicizzabilità statica di A1 | `measure.py`, probes, Xvfb del server | orchestratore scala-client in `core/` (serve anche al probing PVL §3) | — |
| A4 **[fatto 6/11: core/scanner.py, level1 delega con firme invariate, 96+ test verdi; schema measurement 0.2 con client e resource_id]** | **motore comune**: estrazione di `run_measures`/`series`/`final_outcome` da `level1.py` in `core/scanner.py`; `measurement` esteso con `client`, `resource_id` | level1.py | refactor senza cambi di esito (fixture) | — |
| A5 (=R4.5) **[eseguito 6/11: run pilot-2026-11 coi 223 enti, 9,5 min, report diagnosi/at-map-pilot-2026-11/REPORT.md — concordanza sul nucleo, 2 correzioni sistematiche della beta (robots valutato sul documento L.190, ripiego sull'host fornitore), 65 anac_l190_stale, stima giro pieno 1-2 giorni]** | **pilota AT** sugli stessi 223 enti della beta: confronto beta ↔ nuovo metodo, costo per ente misurato, stima del giro pieno | pilota beta, DIAGNOSI-BETA | report di confronto | ⛔ Fabio: regola del verdetto aggregato per ente + validazione tassonomia/costi prima del giro pieno |
| A6 (=R4.4) **[fatto 6/11: tools/residential/ — agent.mjs (Node+Playwright stealth, finestra 01-06, case_list firmata sha256, profilo temporaneo, 5s/host, rientro scp), build_case_list.py (135 casi aperti), merge.py (access_scope + screenshot); prova autorizzata su 10 casi: 5 datacenter_blocked, 4 blocked_everywhere, 1 unavailable; attività pianificata Windows ogni notte 01:00]** | **origine residenziale** (probe-0.1 §2): job notturno 01-06 sul desktop, Chromium dedicato, `case_list` firmata, screenshot di chiusura; serve a PVL e AT insieme | PROBING-METHOD (P1-P8 decise) | agente desktop + rientro risultati | prova sui 10 casi ✔ fatta (era il gate) |
| A7 | **giro AT completo** (~30.700 enti) con cron, diff e feed `at-map`/`at-level1` nel repo dati | scripts/pvl_level1.sh come modello | `scripts/at_run.sh` | ⛔ via di Fabio |
| A8 | **pagina ente** con le due viste (PVL + AT) su dati veri | dashboard, R1.4 | — | ⛔ revisione UI R1.4 |

Ordine: A1 ‖ A2 → A3 → A4 → A5 ⛔ → A6 ⛔ → A7 ⛔ → A8. A1 e A2 partono subito e non toccano la rete
(discovery a ritmo pieno solo dopo A5 per la parte massiva); il giro PVL in corso non si ferma: condivide
Pacer e server, e A7 non parte finché `2026-11-pvl` non è chiuso o Fabio non decide la convivenza.

## Registro delle revisioni (at-roadmap)

| versione | data | modifica |
|---|---|---|
| at-roadmap-0.1 | 2026-11-06 | prima stesura: analisi riuso/adattamento/differenze rispetto agli strumenti PVL, passi A1-A8 con gate (richiesta di Fabio, 6/11) |
