# Roadmap di dettaglio (5/11/2026)

Attua la [`SPECIFICA.md`](SPECIFICA.md) 1.0. Sostituisce la tabella delle fasi di PIANO.md §1 (F0a è chiusa,
v. DIAGNOSI-BETA.md §Pilota). Ordine pensato per le dipendenze; ogni tappa si chiude con test verdi, METODO.md aggiornato se il metodo è cambiato (SPECIFICA §0-bis), STATE.md
aggiornato, commit e push. ⛔ = gate: serve una decisione o una revisione di Fabio prima di proseguire.

## R0 — Fondamenta (ex F0b-F0f, allargata)

| # | compito | dettaglio | si chiude quando |
|---|---|---|---|
| R0.1 | difetti del pilota | ricerca interna valutata solo su pagine accettate; regola per «home: TLS» ⛔ (irraggiungibile o tls invalido?); test su fixture per entrambi | test verdi; §Pilota aggiornata |
| R0.2 | ritmo per IP nel nucleo | `core/pacing.py` unico (cache DNS, chiave IP o /64, ≥ 5 s, un filo per IP, attesa su 429/509, budget per host/giorno); censimento, diagnosi e giro lo usano | test con resolver finto: due host sullo stesso IP serializzati |
| R0.3 | GitHub dal server | deploy key ed25519 dedicata sul server, push/pull diretti con origin; il remote `server` del portatile resta come ripiego | `git pull && git push` dal server senza il portatile |
| R0.4 | verifica blacklist | rimisura dei 15 «TCP accettato, nessuna risposta» (Boxxapps) e dei 509 Spaggiari da portatile e da Tor; confronto con il server | esito scritto in DIAGNOSI-BETA.md: l'IP del server è/non è in lista nera, per quali hoster |
| R0.5 | pacchetti in inglese | nuova struttura `core/`, `registry/`, `campaigns/`, `dashboards/`, `products/{pvl,at,robots}/`, `reindexer/`; migrazione modulo per modulo con rinomina all'inglese (identificatori compresi), shim temporanei, commit piccoli; test AST dei confini (es. `core` non importa `products`) | 40+ test verdi; test dei confini attivo; niente nomi italiani nei moduli migrati |
| R0.6 | schemi e contratti | `schemas/` in inglese: `entity`, `site`, `url_to_measure`, `measurement`, `outcome`, `case`, `notice`, `run_export`, `at_map` (SPECIFICA §5.2), `perimeter`, `proxy_log` (ultimi due bozza fino a R8); validatore; versioni 0.x | export del pilota valido contro `run_export` 0.1 |
| R0.7 | repo dati | repo `…-dati` (nome ⛔), layout §1 della specifica (`runs/`, `schemas/`, `series/`, `changes/`, `LATEST`), `scripts/publish.sh` manuale; primo contenuto: il run del pilota | pilota pubblicato nel repo dati con manifest sha256 |

## R1 — Dashboard esterne con dati dummy ⛔ (revisione con Fabio prima di ogni pipeline)

| # | compito | dettaglio |
|---|---|---|
| R1.1 | generatore dati finti | `tools/make_dummy_data.py`: un run sintetico con distribuzioni realistiche dal pilota (esiti, hoster, regioni, categorie) |
| R1.2 | generatore sito | `dashboards/`: statico, nessun backend; build da `runs/<id>/` |
| R1.3 | le 7 pagine | panoramica; **pagina ente**; pagina RUP (bozza non pubblica; solo CIG da notificare, PIANO.md §RUP); piattaforma/hoster; violazione; registro cambiamenti + trend; articoli (2 esempi finti) |
| R1.4 | revisione ⛔ | giro di revisione con Fabio su grafica, contenuti, naming; si itera finché approvate |

Si chiude quando: Fabio approva le pagine. Da qui in poi le pipeline riempiono pagine già decise.

## R2 — PVL livello 0: norma e mirror (senza rete)

| # | compito | dettaglio |
|---|---|---|
| R2.1 | scheda normativa completa | **fatto 6/11** → `normativa/PVL.md`: del. 529 verificata (non riguarda il link: CIG non perfezionato → C1-bis), base primaria art. 85 c.4 + art. 50 c.8-9; righe [I] da validare con un giurista ⛔; proposta di aggiornamento della scheda di analisi-spesa-ict ⛔ |
| R2.2 | perimetro esatto dell'obbligo **[fatto 6/11: pvl-0.1, regole R1-R8, esiti/pvl-level0/2026-11-05]** | dal mirror: procedure dal 1/1/2024 per tipo di scheda, finestra di obbligo per CIG (C7), schede senza campo link (R30) separate |
| R2.3 | irregolarità di primo livello **[fatto 6/11: C1-bis 649.925 (484.818 aggiudicati), C1 146.901; validazione ⛔]** | CIG che dovevano avere il link e non lo hanno: regole di riconciliazione PVL↔BDNCP documentate e rieseguibili; conteggi per scheda/anno/ente/regione; lista esplicita dei non decidibili dal mirror |
| R2.5 | validazione giuridica ⛔ **a fine analisi** (decisione di Fabio 5/11) | un unico passaggio con il giurista su `decisions/pvl-0.2.md` (D1-D9), righe [I] di `normativa/PVL.md` e `normativa/ESENZIONI-PVL.md`; fino ad allora stati «proposti», nessun uso esterno di C1-bis/C1 | parere scritto archiviato; METODO pvl-0.2 |
| R2.4 | feed `pvl-level0` | primo feed versionato nel repo dati; numeri nelle pagine ente/violazione (ancora non pubbliche) |

Si chiude quando: i conteggi del livello 0 sono rieseguibili e quadrano con `pvl_copertura`; ⛔ Fabio valida
il metodo di riconciliazione prima di qualunque uso esterno.

## R3 — PVL livello 1: raggiungibilità multi-origine

| # | compito | dettaglio |
|---|---|---|
| R3.1 | dedup **[fatto 6/11: 790.436 URL, 38.877 host, 107.413 modelli; 995 modelli = 50% dei CIG; esiti/pvl-dedup/2026-11-05]** | per URL esatto e per modello di URL di piattaforma; censimento mensile; ⛔ regola di campionamento per modello sugli host grandi e regola «C5 statica» (63.885 CIG con lo stesso link alla dashboard ANAC) da validare |
| R3.2 | origini Tor/VPNGate **[fatto 5/11: core/origins.py, server + Tor con circuiti isolati; VPNGate e scelta del paese richiedono root]** | `core/origins.py`: exit Tor per paese, VPNGate, `origin_id` su ogni misura, rotazione, stesso ritmo per IP da ogni origine; prove solo da origini controllate |
| R3.3 | scanner C2-C4 **[fatto 5/11: products/pvl/level1.py, pvl-L1-0.1, prova di fumo su 8 URL]** | DNS/TLS/HTTP, login/CAPTCHA/WAF, soft-404, stabilità (redirect e cambi fra run); riuso sonde 1.2.0 migrate in `core/probes/` |
| R3.4 | primo giro PVL **[avviato 6/11: run 2026-11-pvl, 597.420 URL, 13.681 IP di destinazione, dal server, pvl-L1-0.2 con OONI; cron `scripts/pvl_level1.sh` ogni 30 min, poi ricontrollo giornaliero (3 giorni)]** | su un campione stratificato ⛔ (dimensione decisa da Fabio), poi sull'universo deduplicato |
| R3.5 | probing a matrice | PROBING-METHOD.md probe-0.1 (bozza 6/11): residenziale notturno con Chromium headless dedicato, diagnosi browser su ogni esito non diretto, screenshot solo alla chiusura, accesso parziale come violazione (`access_scope`), livelli di rete con OONI e la sua tassonomia (P1, P5 decise 6/11); ⛔ decisioni P2-P4, P6-P8 di Fabio prima del codice |

Si chiude quando: giro campione confermato (2 passaggi ≥ 60 min), feed `pvl-level1`, pagine piattaforma con dati veri.

## R4 — AT: censimento risorse, tre accessi, pagina ente

Dettagliata in [`ROADMAP-AT.md`](ROADMAP-AT.md) (at-roadmap-0.1, 6/11): analisi riuso/differenze e passi A1-A8.

| # | compito | dettaglio |
|---|---|---|
| R4.1 | `at_map` | per ente: siti, sezioni AT (dominio/sottodominio/terzo), host dei PDF di bandi/affidamenti incrociati con i domini PVL, fonti multiple (AT, albo [solo rilevazione], e-procurement, portale regionale) |
| R4.2 | tre accessi | dalla home (link, DOM renderizzato), dalla ricerca interna, dagli URL diretti; Playwright in massa + Chrome reale anti-scraping sui respinti |
| R4.3 | tassonomia | `core/outcomes/`: esito per risorsa × origine × client, deterministico, con prove e norma; porting di `diagnosi/esito.py` |
| R4.4 | origine residenziale | attività pianificata sul computer di Fabio (01-06, lista firmata, sha256, no TLS) per ciò che dal server e da Tor resta inaccessibile |
| R4.5 | giro AT + diff | giro completo ⛔ (via di Fabio, ~30.700 enti), pagina ente con dati veri, `changes/` fra run |

## R5 — PVL livelli 2-3: qualità e indicizzazione

R5.1 classificatore «porta all'atto?» (regole: CIG/oggetto in pagina, PDF; LLM sul residuo; campione umano con
tasso d'errore dichiarato) · R5.2 documenti presenti/completi (All. 1 per gli AD), sha256+WARC · R5.3
indicizzabilità (robots/meta/header) e **indicizzazione effettiva** (metodo da ANALISI §5.4) · R5.4 feed
`pvl-level2/3` e pagine violazione complete.

## R6 — Vigilanza proattiva (ciclo mensile) ⛔ testi approvati da Fabio

R6.1 casi (violazione persistente: ≥ 3 misure in giorni diversi, origini concordi) · R6.2 due PEC per ente per
ciclo preparate (PVL; AT), RUP tramite l'ente (RUP = passo del ciclo di notifica, fonti in PIANO.md §RUP); **invia solo Fabio** · R6.3 registro invii/risposte; alla
scansione successiva: migliorati → archivio con merito in pagina; invariati → **ri-notifica mensile** che cita
la precedente · R6.4 rendiconto ANAC per ciclo · R6.5 metriche del ciclo (tasso di correzione per ente,
categoria, hoster).

## R7 — Articoli generati

R7.1 template «top hoster PVL invalide», «hoster AT che sbloccherebbero N enti in un colpo» (motori, IA, IP
datacenter, UA automatici), «violazioni del mese» · R7.2 generazione da `runs/`, ogni numero linka la misura ·
R7.3 flusso di approvazione ⛔ (nessuna pubblicazione automatica).

## R8 — Re-indicizzatore (pilota) e R9 — Robots Italia → UE

Come PIANO.md §2 e F4/F5: partono dopo R4; R8 richiede dominio e server dedicati ⛔; R9 riusa `at_map` e il
profilo robots su tutta la PA, poi i paesi UE pilota.

## R10 — Ciclo continuo e percorsi probatori (3/12/2026, proposta; priorità)

Analisi e fasi in `docs/PERCORSI-PROBATORI.md` (§10, fasi F1-F10), pagina pubblica `public/percorsi/`.
R10.1 ingressi mancanti dell'imbuto AT (URL AT noto, URL L.190) · R10.2 registro unico di tentativi e rilievi ·
R10.3 prove con valore peritale (WARC per giorno, marca temporale RFC 3161 non serve (Fabio 7/12), custodia, replay) ·
R10.4 PVL L2-JS · R10.5 passaggio con modello linguistico sul residuo PVL ⛔ modello e budget · R10.6 agente per i
negativi AT ⛔ D7 e ricerca online · R10.7 pacchetto «perizia» · R10.8 pulizia per il ciclo continuo · R10.9 ciclo
continuo con notifiche preparate e spente · R10.10 serie longitudinali.

## R11 — Macro-blocchi accesso civico e whistleblowing (più avanti, dopo R10.8-R10.10)

| # | compito | stato | dipende da |
|---|---|---|---|
| R11.1 | accesso civico nel quadro comune: dal pilota (foia-0.2.1, pipeline 0.3) a stati, tentativi, prove e ciclo | pilota | R10.2, R10.3, R10.4, D12 ⛔ |
| R11.2 | whistleblowing, norme: d.lgs. 24/2023, del. ANAC 311/2023, LG ANAC 1/2025, PIAO/PTPCT e PNA archiviati in `normativa/` | da progettare | — |
| R11.3 | whistleblowing, misura: pagina e rubrica (`docs/WHISTLEBLOWING-DEFINIZIONI.md`), software, canali, accessibilità ⛔ perimetro | da progettare | R11.1, R11.2 |
| R11.4 | whistleblowing, piano anticorruzione pubblicato e coerente (rubrica del PNA con modello linguistico e campione umano) | da progettare | R10.5, R11.3 |
| R11.5 | cancellazione del progetto Whistleblowing Monitor separato e dei suoi dati, dopo l'import delle definizioni (archivio `lavoro/archive/wbmonitor-2026-12-03/`, SHA256SUMS) ⛔ ok finale di Fabio | da fare per ultimo | R11.3 |

## R12 — Stadio attivo: la richiesta di accesso civico come sonda (ultima fase)

Dopo la misura passiva di AT e PVL (R10), il ciclo continuo e la misura passiva di accesso civico e whistleblowing
(R11.1-R11.4); prima o insieme alla cancellazione del progetto WB separato (R11.5). Per i soli rilievi confermati di
un obbligo di pubblicazione: richiesta di accesso civico semplice (art. 5 c.1 d.lgs. 33/2013), ondate randomizzate con
gruppo di controllo, risposte interpretate con regole e modello linguistico e riportate come eventi del rilievo.
Analisi: `docs/PERCORSI-PROBATORI.md`, §5.6 e Appendice. **Non implementata.**

| # | compito | stato | dipende da |
|---|---|---|---|
| R12.1 | innesto come campagna «accesso civico semplice» sulla piattaforma di analisi-spesa-ict (#58, `report/metodo/accesso-civico-specifica.md`): righe dai rilievi, eventi interpretati di ritorno | da progettare | R10.9, R11, piattaforma #58 |
| R12.2 | prima ondata campione con gruppo di controllo, revisione umana delle risposte | da progettare | R12.1 ⛔ decisione di Fabio che sciolga la regola «nessuna comunicazione» |

## R13 — Non trovati, pagina dell'ente e verifica partecipata (5/12/2026, decisione di Fabio)

Decisione: `decisions/verification-campaign-2026-12-05.md`. I «non trovati» di AT e accesso civico sono prima di
tutto possibili errori nostri; la non conformità si valida solo dopo l'approfondimento e, in ultima istanza, dopo uno
scambio con l'ente.

| # | compito | stato | dipende da |
|---|---|---|---|
| R13.1 | caccia ai difetti sui non trovati AT e accesso civico, per gruppi di firma tecnica (piattaforma, hoster, livello, motivo); correzioni con nuova versione del metodo e rimisura del gruppo; «errori nostri per percorso» come indicatore pubblico | da fare per primo, a giri chiusi | fine di `full-2026-12`, L5, `foia-2026-12` |
| R13.2 | campione manuale stratificato (seme dichiarato, per esito, categoria, regione) con la scheda di `verifica.html`; tasso di falsi negativi per esito | da progettare | R13.1 |
| R13.3 | pagina pubblica dell'ente, molto SEO friendly: tutto ciò che è testato, misurato, cambiato, per pilastro; title e description per ente, canonical, JSON-LD (`GovernmentOrganization`, `Dataset`), `sitemap.xml`, `robots.txt`; modulo per suggerire l'indirizzo della sezione, verificato dal software | da progettare | dominio definitivo ⛔ |
| R13.4 | verifica partecipata: invio massivo, **una campagna per volta** (AT, accesso civico, whistleblowing), al protocollo dell'ente all'attenzione RPCT/RT, con link alla pagina dell'ente; risposta via modulo web o email (regole + modello linguistico, revisione umana); validazione o chiusura del rilievo solo dopo lo scambio; invito alla chat Telegram del progetto | da progettare | R13.1-R13.3, R10.9 ⛔ testi, mittente, avvio |
| R13.5 | chat Telegram di collaborazione del progetto | todo | ⛔ Fabio |
| R13.6 | **pagina pubblica dell'imbuto, comprensibile a un giurista** (Fabio 7/12): flowchart e rappresentazioni visuali dell'intera pipeline, da IndicePA all'esito; per ogni stadio che cosa fa il software, quale prova conserva, perché un ente esce come «trovato», «non decidibile» o «violazione». Comprende l'imbuto di conferma di D7 (menu e link in JavaScript, screenshot e testo visibile), il ciclo di retroazione (ogni sezione trovata dopo è un bug del software, con ticket) e, a fine pipeline, la contro-ricerca con più LLM e la verifica partecipata con l'ente. Numeri per stadio dal run, linguaggio non tecnico, glossario | todo | T-002, D7, `percorsi/` attuale come base |

## R14 — Decisioni di Fabio del 7/12/2026 da applicare (`decisions/fabio-answers-2026-12-07.md`)

| # | compito | stato | dipende da |
|---|---|---|---|
| R14.1 | T-002: ingressi alternativi al sito IndicePA come funzionalità del software (test, riga in METODO); ogni caso trovato dopo dalle LLM o a mano è un bug con ticket | in corso | — |
| R14.2 | D6: via `internal_search` (una GET per ente, solo pagine accettate), popola `search` e `paths_agree` | todo | — |
| R14.3 | D7: imbuto di conferma sui negativi AT (menu e link in JavaScript, poi screenshot della pagina intera e testo visibile); solo dopo, violazione | todo | R14.1 |
| R14.4 | D10: avviso «analisi in corso, dati assolutamente provvisori» su ogni pagina pubblica; riquadro «superata» sulla sintesi del 7/11 (resta nell'indice); articoli pubblicati tutti; PVL L1, Mappa AT e accesso civico come sezioni del Monitor | avviso e riquadro: in corso; sezioni: todo | — |
| R14.5 | D14: client come un Chrome normalissimo dal ciclo di gennaio (METODO, «Identità del client») | todo, a inizio ciclo | — |
| R14.6 | D14: backup notturno su secondario (`scripts/backup_secondario.sh`) e riga cron | primo giro in corso | — |
| R14.7 | D11: articolo pubblico sulle esenzioni PVL con dati e domande esplicite | in corso | — |
| R14.8 | contro-ricerca con più LLM su **tutti** i negativi (AT, accesso civico, poi WB) | todo, solo a fine pipeline | R13.1-R13.2, R14.1-R14.3 |

## Sequenza e parallelismi

R0 → R1 (⛔ revisione) → R2 (in parallelo a R1 dopo R0) → R3 → R4 → R5 → R6 (⛔) → R7; R8/R9 a valle di R4.
Dal 3/12: R10 (ciclo continuo e percorsi probatori di AT e PVL) ha la priorità; R11 (accesso civico, whistleblowing)
viene dopo la pulizia del ciclo (R10.8-R10.10); R12 (stadio attivo, accesso civico come sonda) è l'ultima fase,
prima o insieme a R11.5.
Dal 5/12: R13.1-R13.2 (non trovati come possibili errori nostri, campione manuale) seguono subito la fine dei
giri; R13.4 (verifica partecipata con l'ente) viene prima di R12 e solo con l'ok di Fabio.
Il lavoro di codice da qui in avanti nasce in inglese (specifica §0).
