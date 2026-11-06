# Piano di lavoro (5/11/2026)

> **5/11 sera:** la tabella delle fasi del §1 è superata da [`ROADMAP.md`](ROADMAP.md) (R0-R9); restano validi §0 e §2-§5. Le direttive nuove sono in [`SPECIFICA.md`](SPECIFICA.md) 1.0.

Piano operativo per la prossima sessione, che lavorerà su questo repository. Architettura, alternative e
motivazioni sono in [`ANALISI-ARCHITETTURA.md`](ANALISI-ARCHITETTURA.md), bozza 0.3. Lo stato corrente è in
[`STATE.md`](STATE.md). Le decisioni sono di Fabio: chi lavora propone e non decide perimetro, metodo o
comunicazioni verso terzi.

## 0. Regole di lavoro
- Resilienza ai limiti dei token: `STATE.md` aggiornato, commit e push a **ogni passo chiuso**. Gli agenti
  scrivono il loro progresso su file. I job lunghi girano sul server, sono ripartibili e hanno un sorvegliante
  da cron.
- Sul server: `nice`, memoria limitata, mai `/tmp`, mai `git stash -u` o `git clean`. Il server è condiviso con
  altri progetti.
- **Nessuna PEC né comunicazione a terzi parte dal codice**: le prepara il codice, le invia Fabio.
- Mai CAPTCHA, mai login, mai impersonare Googlebot, Bingbot o crawler IA. User-Agent dichiarati; header UA
  sostituibile solo **manualmente**, per sito, su prova della matrice UA.
- **Origini multiple** (decisione del 5/11): sono ammesse per **misurare e diagnosticare** (Tor, VPNGate, altri
  IP, computer di Fabio di notte per le sole sezioni AT). Le **prove** delle violazioni vengono solo da origini
  controllate.
- Il metodo è documentato e versionato in METODO.md a ogni cambiamento, nello stesso commit (SPECIFICA §0-bis).
- Distinguere sempre «verificato» da «riferito». Ogni numero pubblicato deve venire da una verifica
  rieseguibile.

## 1. Fasi

| fase | contenuto | chiusura |
|---|---|---|
| **F0 – fondamenta** | a) chiudere il pilota 1.2.0, già finito il 4/11: `strumenti/diagnosi_beta.py pilota`, numeri in DIAGNOSI-BETA.md §Pilota, togliere la riga cron del pilota; b) ritmo per **IP** in tutto il nucleo; c) **repo dati** separati (`…-dati`) e pubblicazione su GitHub Pages; d) **deploy key** del server per questo repo; e) ristrutturazione a pacchetti (`nucleo`, `registro_pa`, `campagne`, `cruscotti`, `prodotti/*`, `reindicizzatore`) con un test che vieta gli import fuori dai contratti; f) schemi JSON dei contratti 0.x (`ente`, `sito`, `url_da_misurare`, `misura`, `esito`, `caso`, `invio`, `export_giro`, `perimetro`, `registro_proxy`) | pilota confrontato, test verdi, repo dati attivo |
| **F1 – osservatorio PVL** | universo dai file PVL di analisi-spesa-ict (`lavoro/pvl/*.csv`, chiave `cf_ente`) e aggiornamento giornaliero dall'API PVL; misure per CIG (link mancante, DNS/TLS/HTTP, login, WAF/CAPTCHA, solo JS, **link generico** con regole + LLM, documenti presenti, indicizzabilità, finestra di obbligo); deduplicazione per URL e per modello di URL di piattaforma; analisi delle piattaforme; **RUP solo come passo del ciclo di notifica** (non anagrafica generale; fonti in §RUP sotto); scheda normativa PVL (verificare la del. ANAC 529/2025 e gli artt. 83-85 citati da dsgaonline) | primo giro mensile completo; cruscotto per ente, RUP e piattaforma; pagina per violazione |
| **F2 – osservatorio AT** | porting della 1.2.0 sul nucleo; sezioni AT e portali regionali di acquisto; tre accessi (dalla home, seguendo i link, URL diretti) con Crawlee; indicizzabilità e indicizzazione effettiva; origini multiple; computer di Fabio di notte (esecutore leggero, §3) | primo giro completo con conferme; falsi positivi < soglia da fissare |
| **F3 – campagne** | casi, due PEC per ente per ciclo (PVL; AT), RUP tramite l'ente, comunicazioni ai gestori di piattaforma, rendiconto e relazione ANAC, registro invii e risposte, prove WACZ firmate (Browsertrix) per i casi notificati | **testi approvati da Fabio**; primo ciclo preparato, non inviato |
| **F4 – re-indicizzatore (pilota)** | app in Go su server dedicato (§2); perimetro dai prodotti 1-2; 20-50 enti; registro, cruscotto, sito «ciò che era sottratto ai motori», sitemap, IndexNow, Wayback | dominio e server scelti; misura di scoperta e indicizzazione dopo 30-60 giorni |
| **F5 – robots Italia → UE** | tutti i siti e sottositi della PA italiana; robots/llms; retro-storico da Common Crawl; categorizzazione LLM delle esclusioni; poi fase 0 per paese UE (registri ufficiali → Wikidata/govdirectory → scoperta) | cruscotto Italia, 3-5 paesi pilota |

## 2. Re-indicizzatore: requisiti (Fabio, 5/11)
- **App ad hoc** ispirata a SenzaFiltri/rproxy (2016), proxy minimo con il necessario attorno. Base proposta:
  Go (`net/http`, `httputil.ReverseProxy`).
- **Logging di tutto** ciò che passa: ora, host e path, UA, IP, crawler verificato, esito, byte, sha256,
  latenza.
- **Alte prestazioni**: streaming dei documenti, cache solo dei documenti serviti, ritmo verso le origini.
- **Certificati**: etichetta singola per host, `www-comune-x-it.<dominio>`, con un **wildcard** Let's Encrypt
  via DNS-01. Decine di migliaia di certificati singoli sono impossibili per i limiti di Let's Encrypt.
- **Perimetro**: AT e documenti PVL bloccati. Albo sempre escluso. Tutto il resto in redirect all'originale.
  Banner iniettato solo nell'HTML. Documenti intatti con `Link: rel=canonical` verso l'originale.
- **Statistiche** per i cruscotti: crawler per giorno, motori e IA, documenti visti e mai visti, quota
  rimandata alle origini, tempo dalla sitemap alla prima scansione.
- **Sito pubblico**: elenchi riprodotti e re-indicizzati per ente, cliccabili e ricercabili, con link «chiedi
  a un'IA» (servizi e testo della domanda da definire con Fabio).

## 3. Computer di Fabio come origine residenziale
Solo per le sezioni AT; solo dalle 01:00 alle 06:00, con il computer acceso e alimentato; un host alla volta, almeno
5 s fra le richieste, priorità bassa; si sospende se il computer è in uso. Lavora su una lista firmata
fornita dal server e restituisce i risultati con sha256. Misure TLS da escludere, perché Bitdefender intercetta
HTTPS. Attività pianificata di Windows, ripartibile.

## 4. Scambio dati fra scansione (server attuale) e re-indicizzatore (server dedicato)
Due componenti separate, che non condividono database né credenziali di scrittura. Lo scambio avviene
**solo per file versionati**, in **pull**, idempotente e con verifica.

| direzione | cosa | formato | trasporto proposto | frequenza |
|---|---|---|---|---|
| scansione → proxy | **perimetro**: host, prefissi ammessi, esclusioni (albo, regole privacy), UA sostituito per sito, URL da mettere nelle sitemap (con ente, CIG, sezione, data), richieste di rimozione | `perimetro/<versione>/` con NDJSON compresso + `manifest.json` (sha256 di ogni file, versione dello schema, data) **firmato** (ed25519, minisign) | il proxy **scarica** dal repo dati pubblico (GitHub Pages) o via ssh in sola lettura sul server di scansione (`rrsync -ro`, chiave dedicata) | ogni ora (controlla il manifest; scarica solo se cambia) |
| proxy → scansione | **registro** dei passaggi (Parquet giornaliero), riepiloghi orari, documenti serviti (sha256), errori delle origini | `registro/<AAAA-MM-GG>/…parquet` + manifest con sha256 | il server di scansione **scarica** via ssh in sola lettura dal proxy (`rrsync -ro`, chiave dedicata) | ogni ora; il giorno si chiude con manifest finale |

Regole:
- Il proxy **non ha accesso in scrittura** al server di scansione, né viceversa. Ognuno scarica dall'altro.
  Una compromissione del proxy, che è esposto a Internet, non tocca la scansione.
- Ogni pacchetto è **immutabile**. Una nuova versione è una nuova cartella, e la versione in uso è indicata
  dal manifest più recente valido. Firma o sha256 non validi: si scarta e si tiene la precedente.
- **Ripresa**: chi scarica tiene l'ultimo manifest applicato. Dopo un'interruzione riprende da lì, senza
  doppi caricamenti.
- La **rimozione su richiesta** viaggia nel perimetro, come elenco di esclusioni con data e motivo, e il
  proxy la applica alla versione successiva. Per le urgenze c'è un file `blocco-immediato` controllato ogni minuto.
- Contratti `perimetro` e `registro_proxy` versionati nello schema JSON del nucleo, con test di compatibilità
  su entrambi i lati.

## 5. Decisioni ancora aperte (Fabio)
1. Dominio del re-indicizzatore (con DNS dotato di API per DNS-01) e server dedicato.
2. Servizi e testo della domanda per i link «chiedi a un'IA».
3. Conservazione del registro grezzo: proposta 12 mesi, aggregati per sempre.
4. Nomi pubblici dei prodotti e quando rendere pubblico il repository.
5. Testi delle PEC e cadenza dei cicli.
6. Repo dati: nomi e organizzazione.
7. Riscrittura della regola su IP e proxy in AGENTS.md di analisi-spesa-ict, secondo §0.

## RUP: fonti reali e perimetro (6/11/2026, Fabio)
Il RUP **non** è negli open data ANAC (nessuno dei 70 dataset CKAN; OCDS senza contactPoint; API PVL senza RUP) e la
scheda pubblica dettaglio-cig, che lo mostra («Incaricati»), è dietro CAPTCHA mosparo: **mai aggirarlo, nessuna
chiamata all'API della scheda CIG o a Superset**. Il RUP serve **solo per i CIG da notificare**: è un passo del ciclo di
notifica (F3), non un'anagrafica generale. Fonti, in ordine:
1. **accesso civico ad ANAC** con allegato l'elenco dei CIG da notificare del ciclo
   (`python -m visibilita_pa.products.pvl.rup notify-list --cycle <ciclo>`, si rigenera a ogni ciclo); bozza in
   analisi-spesa-ict `report/convenzioni/accesso-civico/bozze/anac-incaricati-bdncp.md`, R47; in attesa, non inviata;
2. **estrazione dagli atti** già raccolti (determine/avvisi in PVL e AT): `visibilita_pa/products/pvl/rup.py`
   (regex + LLM solo per gli incerti, con citazione, pagina e sha256), copertura in `esiti/rup-extraction/coverage.json`;
3. **consultazione manuale della scheda CIG da parte di Fabio**, solo per i casi da notificare rimasti senza RUP.
In pubblico solo aggregati o nome + iniziale del cognome; l'elenco completo resta in `lavoro/` (non pubblico).
