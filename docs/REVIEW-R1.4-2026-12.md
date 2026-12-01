# Revisione R1.4 delle dashboard: verifica visiva del 1/12/2026

Verifica fatta dall'agente con il Chrome condiviso del server (`/opt/browser-condiviso`) su 18 pagine, ciascuna in 4
versioni: desktop 1440 px e telefono 390 px, in modo chiaro e in modo scuro. Per ogni pagina sono stati raccolti gli
errori della console, le risorse non caricate, lo scorrimento orizzontale e il testo. I numeri sono stati
confrontati con `build/real/run.json`, con `docs/FINALIZATION-2026-11.md` e con le fonti.

Pagine verificate:

- **Transparency Monitor sui dati veri** (`site-real/`): le 7 pagine principali più 6 schede ente, una per ogni stato
  AT e una su trasparenza-pa.net.
- **Hub:** `finalization.html`.
- **Pagine pubbliche:** indice, esenzioni PVL, indicepa-expand, Transparency Monitor con dati finti.

**Stato (1/12/2026, sera): Fabio ha deciso su tutti i punti e le correzioni sono applicate**, sia al Monitor sia
alle pagine pubbliche. Le decisioni e che cosa è cambiato sono al §7.

## In breve

1. **⛔ Da rifare prima di pubblicare.** Il 70% delle sezioni AT «non indicizzabili» non lo è più: trasparenza-pa.net
   ha corretto il suo robots.txt il **29/11/2026** (dettagli al §1).
2. **⛔ Il «confermato» dei link PVL irraggiungibili comprende link mai riprovati da casa.** Sono il 61% (§2).
3. **⛔ Due totali delle violazioni PVL non coincidono:** 826.810 CIG nel riquadro, 993.036 nel grafico (§3).
4. Sul telefono 12 pagine su 18 scorrono di lato, per le tabelle larghe (§5).
5. Nessun errore JavaScript. Nessun link interno rotto. Unica risorsa negata: `/favicon.ico` con 401 sulle
   pagine pubbliche (§5).

## 1. Punto aperto «regola trasparenza-pa.net»: la regola è superata dai fatti

La misura del 18/11 aveva trovato `trasparenza-pa.net` chiuso a tutti i motori (`tutti (*)` nel robots.txt). Oggi
il file è cambiato su tutti gli host della piattaforma:

| Host | `Last-Modified` del robots.txt | Contenuto oggi |
|---|---|---|
| trasparenza-pa.net (e www.) | 29/11/2026 14:29 GMT | `User-agent: *` con `Disallow` solo su `/cache/`, `/q/`, `/error.html`. Un commento cita l'art. 9 c.1 d.lgs. 33/2013 |
| avcp.trasparenza-pa.net | 29/11/2026 12:24 GMT | uguale |

- **Enti coinvolti.** 2.763 dei 3.932 enti «sezione AT non indicizzabile» lo sono **solo** per trasparenza-pa.net. È
  la piattaforma in cima alla pagina Piattaforme («una correzione del gestore sistemerebbe 2763 enti in un colpo
  solo»): è successo davvero.
- **Che cosa serve.** Rimisurare le sezioni su trasparenza-pa.net prima di qualunque pubblicazione: a 5 s per
  richiesta sono circa 4 ore, dal server, senza tunnel. È anche il primo vero **cambiamento** da mostrare nella
  pagina Cambiamenti, con le prove sha256 prima e dopo.
- **Difetto della mappa AT.** 307 risorse hanno come URL `https://trasparenza-pa.net/error.html`. È la pagina di
  errore su cui finisce un link PVL scaduto, non una sezione AT. Va esclusa: non è né sezione né violazione.
  `/error.html` resta escluso anche nel robots nuovo, quindi quei 307 resterebbero falsi «non indicizzabili».
- **Esito della rimisura (1/12/2026, finita alle 16:16 CET).** Etichetta `tpn-robots-2026-11-29`; la rimisura
  è partita dal server senza tunnel, con almeno 5 s tra le richieste.
  - **Risorse rimisurate:** 2.923, per 2.747 enti. Le registrazioni con le prove sha256 prima e dopo sono in
    `lavoro/at-map/changes-2026-12.jsonl`.
  - **Da «bloccata ai motori» a «indicizzabile»:** 2.490 risorse.
  - **Non più sezioni AT:** 425 risorse. Sono pagine che oggi non sono una sezione AT (`not_at_section`), quasi tutte
    pagine d'errore o link scaduti.
  - **Timeout:** 8 risorse, da riprovare.
  - **Nel Monitor:**
    - tutti i 2.118 enti su trasparenza-pa.net risultano in regola;
    - gli enti «sezione AT non indicizzabile» scendono da 3.932 (misura di novembre) a **1.156**;
    - gli enti «in regola» sono **8.339**;
    - 102 enti passano a «non misurato», perché la loro unica sezione non è più una sezione AT.
  
  Il cambiamento è il primo caso della pagina Cambiamenti.

  Dopo la regola dell'albo della sera (`albo-1`, §7) gli enti «in regola» sono 8.315 e quelli «bloccata ai
  datacenter» 733.
- **La regola «qualunque motore bloccato».** Pesa pochissimo: 7 enti su 3.932, cioè 5 con il solo Bingbot bloccato
  e 2 con il solo Googlebot. Gli altri 3.925 bloccano tutti i motori. Si può tenere, scrivendo nel Metodo che
  basta un motore.

## 2. Punto aperto «KO non confermati da casa»: è il problema più grande dei numeri PVL

Nella riga «link PVL irraggiungibile, confermato su 3 giorni (C2/C3)» ci sono 128.466 CIG, mostrati con
confidenza **confermato**. Ma 78.981 di questi (**61%**) sono link che la controprova da casa non ha ancora
riprovato (`ko_confirmed_residential_pending`).

- **Cosa dice la controprova finora.** Su quelle fonti circa 2 KO su 3 sono blocchi del datacenter: l'ente è
  raggiungibile, la violazione no.
- **Proposta.** Un CIG entra in C2/C3 solo quando la controprova lo ha visto KO anche da casa. Finché manca, resta
  «candidato» e non «confermato».
- **Stato della controprova.** È al 47% (25.756 URL su ~54.400). Nella notte tra il 30/11 e il 1/12 si è bloccata
  su 3 siti con dominio inesistente. Il difetto è corretto (commit 5fa4d40) e dalla prossima notte riparte
  normalmente.

## 3. Punto aperto «C1/C1-bis mostrati come misurati», e totali che non tornano

- **Il livello «misurato» è corretto.** C1-bis e C1 sono una lettura dello snapshot del mirror ANAC: il dato è
  misurato. Proposto è lo stato giuridico. Le due cose sono già dette nelle etichette («C1-bis, proposto») e nel
  riquadro viola. Proposta: tenere «misurato», ma la legenda della scala deve dire che la confidenza riguarda il
  dato, non la qualificazione giuridica (R2.5).
- **Errore vero: il grafico «Violazioni PVL per livello» conta come «misurato» 155.193 CIG con link KO un solo
  giorno** (`unreachable_pending`). Per la regola dei 3 giorni non sono violazioni.
  - Il grafico fa 128.466 + 853.537 + 11.033 = **993.036**.
  - Il riquadro «CIG con violazione PVL» fa **826.810**.
  - La differenza è proprio quella dei KO di un giorno. Vanno tolti dal grafico, oppure mostrati come «candidato».
- **Totali diversi dalle esenzioni pubbliche.** Il Monitor conta 569.633 C1-bis e 128.711 C1. La pagina pubblica
  delle esenzioni e FINALIZATION ne contano 649.925 e 146.901. La differenza (98.482 CIG) sono stazioni appaltanti
  fuori dal perimetro IPA. È corretta, ma nessuna pagina lo spiega. Va aggiunta una riga sotto i riquadri.

## 4. Altre osservazioni sul Transparency Monitor

- **Una sezione decide per tutto l'ente.** Esempio: Comune di Podenzana. Ha due sezioni indicizzabili (hypersicapp,
  rete.toscana) e un albo su studiok.it chiuso ai datacenter. Lo stato dell'ente diventa «bloccata ai datacenter,
  confermato». Bisogna decidere se un albo di terzi pesa quanto la sezione AT principale.
- **Trend con un solo mese.** Le barrette «trend 1 mese» (Panoramica e Violazioni) mostrano un solo valore e non
  dicono nulla. Meglio «primo mese» al posto della barra fino a quando non c'è il secondo run.
- **Colonne prive di informazione** nella pagina Piattaforme:
  - «da approfondire» vale sempre 0;
  - la barra di confidenza è uguale su tutte le righe, tutta «misurato».
  
  Si possono togliere o sostituire con la data della misura.
- **«Come si misura» ripetuto.** Le 4 classi AT hanno lo stesso testo. Va scritto un testo per classe, per esempio
  WAF e controprova per la classe dei datacenter.
- **Confidenza AT allo 0% confermato (8 enti).** È coerente con la regola: solo la controprova conferma un blocco
  per IP. Ma in prima pagina il grafico a ciambella vuoto sembra un errore. Serve una riga di spiegazione accanto.
- **Lingua.** Nelle pagine del Monitor le etichette sono in italiano. Restano solo nomi tecnici voluti
  (`active_block=blocked_waf_ip` nella scheda ente), da spostare in un dettaglio richiudibile.

## 5. Problemi tecnici (tutte le pagine)

| Problema | Dove | Correzione proposta |
|---|---|---|
| Scorrimento orizzontale sul telefono | site-real: 6 schede ente su 6, Panoramica, Approfondimento, Metodo, Piattaforme, Articoli. Pubbliche: indicepa-expand (826 px), Transparency Monitor con dati finti (465 px) | Tabelle in un contenitore con `overflow-x: auto`; nel Metodo spezzare i blocchi `code` lunghi |
| `/favicon.ico` → 401 | tutte le pagine pubbliche (la favicon sta sotto password) | favicon in `public/` o regola Caddy per `/favicon.ico` |
| Etichette ovali deformate nelle tabelle strette | schede ente, colonna «esito», soprattutto in modo scuro | `white-space: nowrap` sull'etichetta oppure colonna più larga |
| Errori JavaScript, link interni rotti | nessuno | — |
| Modo scuro | corretto su tutte le pagine; contrasto adeguato | — |

## 6. Pagine pubbliche (oggi online, nessuna modifica fatta)

- **indicepa-expand.**
  - I riquadri in alto si contraddicono: «6933 siti già verificati dal crawl» accanto a «5866 verificati senza
    riscontro». La tabella sotto dice 1.067 siti misurati, mentre FINALIZATION scrive 1.237.
  - La pagina dice ancora «Vista interna», anche se è pubblica.
  - Alcune etichette sono in inglese (`confirmed`, `measured`, `candidate`), e le categorie sono i codici grezzi in
    maiuscolo.
  
  Va riallineata a fine fase 2b, come previsto in FINALIZATION §3.
- **Esenzioni PVL.**
  - I numeri tornano con FINALIZATION: 796.826 = 649.925 + 146.901; 487.084 esenti; 114.304 non conformità
    candidate.
  - Il testo dice «Uso interno, non validato», ma la pagina è pubblica dal 18/11. Basterebbe «Non validato:
    stati proposti».
- **Transparency Monitor con dati finti.** Resta coerente con il suo riquadro «dati finti»; ha solo lo scorrimento
  orizzontale sul telefono.

## 7. Decisioni di Fabio (1/12/2026) e stato: applicato

| punto | decisione di Fabio | stato |
|---|---|---|
| 1. trasparenza-pa.net | rimisurare subito | **applicato**: rimisura finita alle 16:16 (§1) |
| 2. C2/C3 | un link è «irraggiungibile, confermato» solo dopo la controprova da casa; i KO non ancora riprovati da casa sono «candidato» ovunque | **applicato** |
| 3. Albo di terzi | «Conta solo AT, albo pretorio può non essere raggiungibile»: solo la sezione AT decide lo stato AT dell'ente | **applicato**, regola `albo-1` |
| 4. Correzioni §3-§6 | «Correggi tutto, deve essere coerente»: Monitor e pagine pubbliche | **applicato** |

### 7.1 C2/C3: confermato solo dopo la controprova da casa

| | confermati | candidati |
|---|---:|---:|
| prima della revisione (CIG, 30/11) | 128.466, di cui 78.981 mai riprovati da casa | — |
| dopo la decisione, prima delle articolazioni (CIG, 1/12 mattina) | 54.071 | 64.724 |
| oggi (CIG, con articolazioni, enti autonomi e catena TLS) | **67.308** | **69.472** |
| oggi (URL del livello 1) | **16.717** | **10.764** |

- **Una sola regola per URL.** È `pvl-home-check-0.1`, in `visibilita_pa/products/pvl/home_check.py`. Il Monitor conta
  i CIG, la dashboard PVL livello 1 conta gli URL: i due numeri non si confrontano fra loro, ma la regola è la
  stessa.
- **Dove si vede.**
  - Monitor: riquadri, ciambella, tabella per classe, pagina Violazioni, scheda ente, articoli e `run.json`.
  - Scheda ente: la tabella delle articolazioni aveva una colonna sola che sommava confermati e candidati; ora le
    colonne sono due.
  - Articoli: il titolo dice «confermato su 3 giorni e da casa».
  - Dashboard PVL livello 1: i 56.315 diventano «KO su 3 giorni dal server», con una tabella dello stato dopo la
    controprova e le colonne confermati, candidati e solo datacenter nella tabella degli host.
  - Hub, pagina della controprova e FINALIZATION: stessa distinzione.
- **TLS.** Un certificato TLS non valido resta «confermato» senza controprova: è uguale da ogni IP ed è escluso
  dalla controprova per metodo. Ora è scritto nel Metodo e in pagina.

### 7.2 Albo pretorio: solo la sezione AT decide

- **Perché Podenzana sfuggiva.**
  - La regola del mattino riconosceva l'albo solo da un segmento intero del percorso. L'albo di Podenzana sta su
    `albo.studiok.it/podenzana/trasparenza/`: il percorso dice «trasparenza», mentre l'host e il titolo registrato
    («Albo Pretorio - Comune di Podenzana») dicono albo.
  - Sfuggivano anche 50 pagine con segmenti composti: `dettaglio-albo-pretorio`, `menu-albo-pretorio`,
    `12-albo-pretorio`, `albopretorio.aspx`.
- **Regola generale `albo-1`, senza eccezioni per singoli enti.** Una risorsa è albo se lo dice almeno uno di questi
  segnali:
  1. il segmento più specifico del percorso;
  2. il titolo registrato della pagina;
  3. il primo nome dell'host, quando il percorso non nomina la trasparenza.

  Dettagli in METODO («Perimetro del verdetto e rimisura») e in `decisions/albo-pretorio-2026-12-01.md`.
- **Effetto.** Le risorse albo passano da 109 a 166 e nel Monitor cambiano 41 enti:

  | da | a | enti |
  |---|---|---:|
  | bloccata ai datacenter | in regola | 4: Podenzana, Borgonovo Val Tidone, Gattatico, Pezzaze |
  | bloccata ai datacenter | non ancora misurata | 7 |
  | in regola | non ancora misurata | 29 |
  | non ancora misurata | in regola | 1 |

- **Stato AT degli enti dopo la correzione.**

  | stato AT | enti |
  |---|---:|
  | in regola | 8.315 |
  | non indicizzabile | 1.156 |
  | bloccata ai datacenter | 733 |
  | solo a browser | 11 |
  | non ancora misurata | 13.680 |

### 7.3 Correzioni §3-§6

| sezione | correzione | dove |
|---|---|---|
| §3 | grafico «Violazioni PVL per livello» senza i KO di un solo giorno: grafico e riquadro fanno 895.745 | Monitor |
| §3 | riga sotto i riquadri sul perimetro, ricalcolata: 40.658 CIG fuori dal perimetro (erano 98.482 prima dell'aggregazione delle articolazioni e degli enti autonomi) | Monitor |
| §3 | legenda: la confidenza riguarda il dato, non la qualificazione giuridica | Monitor |
| §4 | «primo mese» al posto della barretta di trend | Monitor |
| §4 | Piattaforme con la data della misura; «sistemerebbe 1 ente» al singolare | Monitor |
| §4 | «come si misura» con un testo per ciascuna delle 4 classi AT | Monitor |
| §4 | riga di spiegazione accanto alla ciambella AT | Monitor |
| §4 | nomi tecnici (`active_block=`…) in un dettaglio richiudibile | Monitor |
| §4 | «scoperta via» in italiano («link PVL», «link dalla home») al posto dei codici | Monitor |
| §4 | tipo di risorsa, via di scoperta e relazione in italiano | Transparency Monitor con dati finti |
| §5 | tabelle in contenitori che scorrono | Monitor, dati finti, indicepa-expand interna |
| §5 | blocchi `code` lunghi spezzati | Monitor, indicepa-expand pubblica (era la causa dei 6 px di troppo a 390 px), hub (pagina STATE, che scorreva di 67 px) |
| §5 | favicon senza password: regola Caddy `handle /favicon.ico { respond 204 }` | tutte le pagine pubbliche, verificato 204 |
| §5 | etichette ovali con `white-space: nowrap` | Monitor |
| §6 | indicepa-expand pubblica | pagina nuova: riquadri coerenti (2.768 = 770 + 1.998; 2.768 + 4.164 = 6.932), etichette e categorie in italiano, niente «Vista interna», fonti con sha256 e riproduzione invariate; aggiunta la riga che riconcilia i 779 controllati MEF con i 770 inclusi |
| §6 | indicepa-expand interna | riquadri coerenti con la tabella (1.299 + 5.634 = 6.933), classi in italiano, «non indicata nella fonte» al posto di «(vuoto)» |
| §6 | esenzioni | «Non validato: stati di esenzione proposti, in attesa di validazione giuridica» (il cubo scaricabile non cambia) |
| §6 | Transparency Monitor con dati finti | nessuno scorrimento laterale a 390 px |

### 7.4 Coerenza dei numeri

| numero | Monitor (`run.json` e pagine) | altre fonti |
|---|---|---|
| CIG con violazione PVL | riquadro 895.745 = ciambella 67.308 + 758.965 + 69.472 | — |
| C1-bis, C1 | 619.241 e 136.927 (perimetro) | esenzioni e FINALIZATION 649.925 e 146.901 (tutto il mirror): differenza 40.658, spiegata sotto i riquadri |
| esenti, non conformità candidate | — | esenzioni e FINALIZATION 487.084 e 114.304 |
| C2/C3 confermati e candidati | 67.308 e 69.472 CIG | PVL livello 1: 16.717 e 10.764 URL (stessa regola, unità diversa, detto in pagina) |
| KO su 3 giorni dal server | — | PVL livello 1, hub e FINALIZATION: 56.315 URL |
| enti AT non in regola | 1.900 = 1.156 + 733 + 11 | REVIEW §1 e STATE aggiornati |
| indicepa-expand | — | pagina pubblica 6.933 / 2.768 / 770 / 4.164; dashboard interna 1.299 siti misurati (FINALIZATION: 1.237 al 24/11, 1.299 al 1/12) |

### 7.5 Verifica visiva

- **Strumento.** Chromium headless proprio (Playwright con il Chrome di sistema), non il Chrome condiviso.
- **Pagine.** 39 pagine, a 1440 e 390 px, in modo chiaro e scuro:
  - Monitor: 8 pagine e 12 schede ente, fra cui Podenzana, Pezzaze e Ciriè;
  - hub, STATE, FINALIZATION, revisione, PVL livello 1, controprova e indicepa-expand interna;
  - pagine pubbliche e sito con dati finti.
- **Esito.** Nessuno scorrimento orizzontale, nessun errore in console, nessuna risorsa negata.

### 7.6 Incoerenze rimaste

- **indicepa-expand.** Tre righe del run pubblicato puntano come «sezione AT» a una pagina d'albo. Sono candidate
  della sonda della beta, non della mappa, e il run è congelato e riproducibile byte per byte. Si correggono al
  prossimo export (`export_extension.py` deve usare `rules.rule_of` anche sulle candidate della beta).
- **Scheda ente su desktop.** La tabella delle sezioni è più larga della pagina e scorre nel suo contenitore.

Gli screenshot sono nello scratchpad della sessione: non vanno nel repo.
