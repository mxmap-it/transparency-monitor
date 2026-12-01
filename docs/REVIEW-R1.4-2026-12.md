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

**Nessuna dashboard pubblica è stata modificata.** Le correzioni proposte aspettano l'ok di Fabio.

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

## 7. Decisioni per Fabio

1. **trasparenza-pa.net.** Rimisuro subito le 2.763 sezioni (circa 4 ore, dal server) e registro il cambiamento del
   29/11 come primo caso della pagina Cambiamenti?
2. **C2/C3.** Un link conta come «irraggiungibile, confermato» solo dopo la controprova da casa? Proposta: sì.
3. **Albo di terzi.** Un albo su una piattaforma esterna, chiuso ai datacenter, decide lo stato AT di tutto l'ente,
   o solo la sezione AT principale?
4. **Correzioni senza effetti sui numeri** (§5, §6: tabelle sul telefono, favicon, testi «uso interno»). Le applico
   anche alle pagine pubbliche?

Gli screenshot (72) sono nello scratchpad della sessione: non vanno nel repo.
