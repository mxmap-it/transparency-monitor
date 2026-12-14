<p align="center"><img src="visibilita_pa/dashboards/assets/logo-512.png" alt="Transparency Monitor" width="120"></p>

# Transparency Monitor

**Osservatorio civico su trasparenza e pubblicità degli enti pubblici.** Ogni mese misura, per tutti gli enti
pubblici italiani, la sezione **«Amministrazione trasparente»** (trovabile dalla home, indicizzabile dai motori) e
i link della **pubblicità a valore legale (PVL)** dei contratti; accesso civico e whistleblowing in preparazione.
Misure ripetibili, prove archiviate, dati aperti.

🌐 [Sito](https://visibilita.51-158-36-151.sslip.io/public/site-real/) (indirizzo provvisorio) ·
💬 [Gruppo Telegram](https://t.me/+h-g4IB1uuZg1MWM0) · 🤖 [@TransparencyMonitorItaliaBot](https://t.me/TransparencyMonitorItaliaBot) ·
📦 [Snapshot settimanali](SNAPSHOTS.md) · 🤝 [Contribuire con un agente AI](AGENT-QUICKSTART.md)

Il gruppo è aperto a chi segue il progetto e agli **enti pubblici** che vogliono capire un esito, mettersi in
regola, chiedere chiarimenti o aiutare altri enti. Identità e indirizzi: [`brand/`](brand/README.md).

Nato come modulo `tools/trasparenza/` di [analisi-spesa-ict](https://github.com/mxmap-it/analisi-spesa-ict) (ticket
#57, #61, #63, #64), già chiamato `visibilita-pa` (il pacchetto Python si chiama ancora `visibilita_pa`). Codice
EUPL-1.2 ([`LICENSE`](LICENSE)), dati CC BY 4.0 ([`LICENSE-DATI`](LICENSE-DATI)).

**Per chi riprende il lavoro (persona o agente):** leggi in quest'ordine [`STATE.md`](STATE.md) (punto di
ripresa), [`PIANO.md`](PIANO.md) (piano di lavoro), [`ANALISI-ARCHITETTURA.md`](ANALISI-ARCHITETTURA.md)
(architettura e decisioni, bozza 0.3), [`DIAGNOSI-BETA.md`](DIAGNOSI-BETA.md) (errori della beta e correzioni),
[`METODO.md`](METODO.md), [`SPECIFICA.md`](SPECIFICA.md) (1.0, direttive del 5/11) e [`ROADMAP.md`](ROADMAP.md) (la 0.3 è nella storia git).
La conversazione di lavoro da cui nasce tutto è in [`sessioni/`](sessioni/).

## Gli obiettivi

| # | prodotto | che cosa misura | per chi |
|---|---|---|---|
| **1** | **Osservatorio nazionale della PVL** | per **ogni CIG** dal 2024 con avviso PVL (2,75 M avvisi, 2,43 M CIG con link): il link ai documenti di gara **c'è**? porta **all'atto** e non a una pagina generica? i documenti sono **accessibili** senza credenziali? la pagina è **indicizzabile e indicizzata** da motori di ricerca e IA? Perché no (tassonomia tecnica con prove). Analisi delle **piattaforme** di pubblicazione (per CIG, per enti, violazioni proprie della piattaforma) | cruscotto pubblico per ente, per **RUP** (nome e iniziale del cognome), per categoria di ente, per piattaforma, **pagina per violazione**; rendiconto e relazione per **ANAC**; **PEC all'ente** (RPCT/RT, con i RUP); comunicazione ai **gestori delle piattaforme** |
| **2** | **Osservatorio delle sezioni «Amministrazione trasparente»** (e dei portali regionali di acquisto) | per ogni ente, tutte le sue sezioni AT, sul suo dominio, su un sottodominio o su un dominio terzo: raggiungibili **dalla home**? accessibili **seguendo i link** e dagli **URL diretti**? **indicizzate e indicizzabili** da motori e IA? Qualunque impedimento = non compliance registrata con prova | stesso sito del prodotto 1 con cruscotti dedicati; rendiconti ANAC e RPCT/RT; **seconda PEC per ente**, separata da quella PVL |
| **3** | **Re-indicizzatore** | rimette a disposizione di motori e IA ciò che 1 e 2 misurano come bloccato (sezioni AT e documenti PVL; **albo pretorio sempre escluso**; tutto il resto in redirect all'originale), su un dominio dedicato; registra ogni passaggio di crawler (verificato) | sito pubblico «ciò che era sottratto ai motori» per ente, con link «chiedi a un'IA»; cruscotto dei passaggi; sitemap e IndexNow continui |
| **4** | **Osservatorio robots.txt / llms.txt delle PA (Italia → UE)** | tutti i siti e sottositi di tutte le PA italiane, delle istituzioni UE, degli Stati membri e delle loro agenzie: che cosa escludono, per quali crawler (motori, IA), come cambia nel tempo | cruscotto per paese, ente, sito; serie longitudinale (anche retro-storica da Common Crawl). Può vivere di vita propria e usare il re-indicizzatore |

Principi comuni (decisi da Fabio, 4-5/11/2026):
- **Le IA sono sistemi di ricerca**: si misurano e si qualificano come i motori (la tassonomia distingue IA di
  ricerca e IA di addestramento, per rispondere alle obiezioni).
- **Due PEC per ente per ciclo** (PVL; AT), mai una per CIG; ai RUP tramite l'ente; nessun invio parte dal
  codice: le invia Fabio.
- Ogni violazione richiede **prova** (sha256, log grezzi, misure ripetute in giorni diversi) e **norma**
  (scheda normativa in analisi-spesa-ict, `/progetto/normativa-documenti-gara/`).
- Verifiche **mensili** con **registro dei cambiamenti** e trend per ente e per categoria di ente.

## Architettura in breve (dettagli in `ANALISI-ARCHITETTURA.md`)

Un'**officina unica** a pacchetti con confini rigidi; i **dati** di ogni osservatorio in repository dati separati.

| componente | ruolo |
|---|---|
| `nucleo` | coda dei giri, ritmo **per IP**, sonde HTTP/TLS/DNS, robots/llms (doppio parser), browser (Playwright, Chrome reale), matrice degli User-Agent, **origini multiple**, archivio sha256 + WARC, tassonomia tecnica, serie storica, export |
| `registro_pa` | anagrafe enti e siti: Italia (IndicePA, L.190, BDNCP, PVL) ricca; estero per paese (registri ufficiali → dataset terzi come Wikidata/govdirectory → scoperta nostra) |
| `campagne` | casi di violazione, PEC e rendiconti, registro degli invii e delle risposte |
| `cruscotti` | sito statico per ente, sito, piattaforma, violazione, trend, registro dei cambiamenti |
| `prodotti/pvl`, `prodotti/at`, `prodotti/robots` | universo, sonde specifiche e qualificazione normativa di ciascun osservatorio |
| `reindicizzatore` | app proxy in Go su server separato (§ seguente) |

Software riusato (stato verificato il 5/11/2026): OONI probe-cli (`web_connectivity`, diagnostica dei soli casi
falliti, **mai pubblicata su OONI**), httpx, wafw00f (solo passivo), webappanalyzer, Crawlee per Python,
Browsertrix (WACZ firmati per le prove), warcio, Protego + google/robotstxt, ai.robots.txt, Common Crawl (robots
storici), Wikidata e govdirectory.

## Dove gira

- **Scansioni (prodotti 1, 2, 4)**: sul server attuale `mxmap.it@51.158.36.151`, clone `~/visibilita-pa`
  (stessi accessi di analisi-spesa-ict; `nice`, memoria limitata, niente `/tmp`). Origini aggiuntive per la
  diagnostica: Tor (scelta del paese di uscita), VPNGate, altri IP; il **computer di Fabio** solo per le sezioni
  AT, solo di notte e con carico minimo. Le **prove** vengono solo da origini controllate.
- **Re-indicizzatore (prodotto 3)**: su un **server dedicato** e un **dominio dedicato**, da scegliere. Nomi
  host in una sola etichetta (`www-comune-x-it.<dominio>`) e **un solo certificato wildcard** Let's Encrypt via
  DNS-01.
- **Scambio dati fra le due componenti**: contratto in [`PIANO.md`](PIANO.md) §4.

## Codice attuale (nucleo 1.2.0, ex visibilita-pa)

## Struttura (specifica §8)

```
visibilita_pa/
  nucleo/
    comune.py            percorsi, User-Agent dichiarati, archivio content-addressed (sha256), stato SQLite, ritmo per host
    sonde/sonda.py       sonda HTTP della beta 1.1.0 (requests), firme WAF, noindex
    sonde/estesa.py      verifica estesa della beta (identità, origini, caratterizzazione)
    sonde/verifica.py    1.2.0: DNS (sistema + resolver pubblici), TCP v4/v6, TLS (SNI, SECLEVEL), curl -v, Playwright, Chrome reale (undetected-chromedriver)
    sonde/misura.py      1.2.0: misura completa di un ente (home, sezione AT, robots, identità, browser)
    sonde/trova.py       1.2.0: link alla sezione (testo, alt/title/aria, rimandi, DOM renderizzato), ricerca interna, confronto delle vie
    diagnosi/esito.py    1.2.0: classificazione pura e deterministica di una misura
    diagnosi/tassonomia.py, piattaforme.py   tassonomia dei blocchi e piattaforme (beta)
    export/esporta.py    open data della beta (schema in export/schema/)
    fonti/it.py          registro ANAC L.190, IndicePA, anagrafica ANAC, CIG di test
  profili/
    robots/robots.py     parser robots.txt RFC 9309 (profilo R1)
    at/giro.py           1.2.0: giro del monitor AT (misura, conferma a 60 min, esporta)
    at/censimento.py     CLI della beta 1.1.0 (tutti i comandi di allora)
    at/pec.py            PEC preparate (mai inviate dal codice) e registro invii
strumenti/diagnosi_beta.py   campione, rimisura e confronto con la beta
scripts/giro.sh              UN SOLO COMANDO per il giro (da clone pulito), ripartibile
scripts/sorvegliante.sh      ripresa automatica da cron
tests/                       test senza rete (fixture) e di invarianza
```

## Uso

```sh
git clone https://github.com/mxmap-it/transparency-monitor.git visibilita-pa && cd visibilita-pa
ELENCO=lavoro/pilota/enti.json scripts/giro.sh 2026-11-pilota   # pilota su un elenco di enti
scripts/giro.sh 2026-11                                          # giro completo (~30.700 enti): solo con il via di Fabio
.venv/bin/python -m pytest -q tests                              # test senza rete
```

`giro.sh` crea la `.venv` dalle dipendenze bloccate (`requirements.lock`), installa Chromium di Playwright nella cache
dell'utente, gira con `nice`, memoria limitata (`systemd-run --user`, `MEMORIA=8G`) e `xvfb-run` per il Chrome con
finestra. Stato in `lavoro/trasparenza/stato.sqlite`; rilanciarlo riprende; se è in corso o finito esce subito.
Ripresa automatica: `*/30 * * * * <clone>/scripts/sorvegliante.sh <RUN> [<elenco>]`.

Requisiti sul server: Python ≥ 3.11, `curl`, `xvfb-run`, Google Chrome installato (per la via «browser normale»).
chromedriver si scarica da solo nella cartella dell'utente (nessun sudo).

## Regole (AGENTS.md §3 di analisi-spesa-ict, eccezione «Amministrazione trasparente»)

Solo sezioni AT e atti obbligatori; ≥ 5 s fra due richieste allo stesso host e un filo per **indirizzo IP**;
mai CAPTCHA risolti, mai login; origini IP multiple solo per misura e diagnostica, prove solo da origini controllate (decisione 5/11/2026); User-Agent dichiarati con l'URL del progetto
(`visibilita-pa/1.2 (+URL)` per il bot; UA del Chrome installato + ` visibilita-pa (+URL)` per il browser e anche
per il Chrome reale pilotato da undetected-chromedriver). Mai impersonare Googlebot, Bingbot o crawler AI.
Nessuna PEC o comunicazione a terzi parte dal codice.

## Corrispondenza con analisi-spesa-ict

Il nucleo viene da `analisi-spesa-ict/tools/trasparenza/` al commit `778c8d31` (1.1.0-beta, 4/11/2026). Il modulo
originale resta intatto e funzionante finché Fabio non decide lo split.

| analisi-spesa-ict `tools/trasparenza/` | visibilita-pa |
|---|---|
| `comune.py` | `visibilita_pa/nucleo/comune.py` (UA nuovi; quelli della beta restano come `UA_BOT_BETA`, `UA_BROWSER_BETA`) |
| `sonda.py` | `visibilita_pa/nucleo/sonde/sonda.py` |
| `diagnosi.py` | `visibilita_pa/nucleo/sonde/estesa.py` |
| `tassonomia.py`, `piattaforme.py` | `visibilita_pa/nucleo/diagnosi/` |
| `esporta.py`, `schema/` | `visibilita_pa/nucleo/export/` (cartella pubblica di default: `pubblica/`) |
| `fonti.py` | `visibilita_pa/nucleo/fonti/it.py` |
| `robots.py` | `visibilita_pa/profili/robots/robots.py` |
| `censimento.py`, `pec.py` | `visibilita_pa/profili/at/` |
| `test_trasparenza.py` | `tests/test_trasparenza.py` |
| `giro.sh` | `scripts/giro-beta.sh` (storico); il giro nuovo è `scripts/giro.sh` |
| `README.md`, `METODO.md` | `docs/README-beta-1.1.0.md`, `METODO.md` (1.2.0) |
| `progetti/visibilita-pa/SPECIFICA.md` | `SPECIFICA.md` (0.3, con §12 sul repository) |
| `lavoro/trasparenza/stato.sqlite` (server) | non copiato; istantanea in sola lettura in `~/visibilita-pa/lavoro/beta/` sul server per la diagnosi |
| open data `sito/static/dati/trasparenza/` | `pubblica/` (non versionato; repository dati da decidere) |

Variabili d'ambiente invariate (`TRASPARENZA_RADICE`, `ARCHIVIO_ROOT`, `TRASPARENZA_DB`, …) più `VISIBILITA_PAGINA`,
`VISIBILITA_CHROME`, `VISIBILITA_PUBBLICA`, `VISIBILITA_TETTO`.
