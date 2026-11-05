# Diagnosi della beta 1.1.0 del monitor «Amministrazione trasparente» (#61)

**Data:** 4/11/2026. **Esecutore:** Claude (agente), su richiesta di Fabio Pietrosanti.
**Oggetto:** giro 2026-11 della beta (30.701 enti, export del 4/11 15:00 UTC, metodo 1.1.0-beta).
**Prove:** `diagnosi/campione.csv` (223 enti e strati), `diagnosi/confronto.csv` (beta contro rimisura, cause per ente),
`diagnosi/cause.json` (conteggi), misure con log completi sul server in `~/visibilita-pa/lavoro/diagnosi-beta/misure/<cf>.json`
(tracce `curl -v`, intestazioni e corpi nell'archivio sha256 `~/visibilita-pa/archivio/`). Codice: `strumenti/diagnosi_beta.py`.
Per rifare tutto: `strumenti/diagnosi_beta.py campione && … misura && … confronta` (dati della beta in `lavoro/beta/`).

## Executive summary

La beta ha **un problema di esecuzione (ritmo) e cinque difetti di regole o di codice**. Non sono problemi dei siti.

1. **Ritmo per host invece che per server.** 24 fili in parallelo, un filo per *nome* host: centinaia di siti sullo
   stesso server ricevevano richieste in parallelo. Effetto: **1.028 enti con HTTP 509** (limite di banda), il 99 % su due
   IP di Gruppo Spaggiari (217.27.72.228 e .236: 1.186 host su 1.203), e **centinaia di connessioni chiuse** (siscom,
   halley, scuole). Nel campione 28 di questi «irraggiungibili» oggi rispondono a ritmo lento.
2. **«2.231 blocchi non riprodotti» è un'etichetta sbagliata, non un dato.** La conferma confronta solo i *rifiuti HTTP*,
   ma era calcolata anche per enti irraggiungibili o con TLS non valido: **2.089 su 2.231 hanno esito finale non
   accessibile** (1.515 irraggiungibili, 405 TLS, 67 WAF, 60 robots…). Solo **142** sono davvero tornati accessibili.
3. **WAF sovrastimati (13 su 30 confermati).** Tre regole sbagliate: errore TLS del bot contato come blocco
   (**176 enti**, bug), errore di rete del bot contato come rifiuto (**75**), 403 a entrambi i client senza firma = WAF
   (**828**, in parte già corretto nella beta con «accesso negato a tutti i client»).
4. **Irraggiungibili e sezioni non individuate gonfiati dall'host del file L.190.** Se l'ente non è in IndicePA, o se la
   sua home dava errore (anche transitorio), la beta usava la radice dell'host del file L.190, che spesso è un servizio o un
   fornitore: **568 tribunali «irraggiungibili» su sigeg.giustizia.it** e **913 «sezioni non individuate»** cercate sul
   sito di un fornitore (589 su www.siscom.eu).
5. **«Via ANAC e via home coincidono in 9 casi su 277»: denominatore sbagliato e confronto troppo rigido.** Solo **47**
   enti su 300 avevano entrambe le vie; il confronto era fra un URL ANAC non visitato e un URL finale, con uguaglianza
   esatta del percorso. Nel campione, seguendo i redirect e confrontando il contenuto, coincidono 7 su 21.
6. **«Ricerca assente in 158 su 300»: misura sbagliata.** Nel campione (41 enti con «ricerca assente»): **16** hanno un
   campo di ricerca (8 visibile, 8 dietro un pulsante o un menu: la beta guardava 13 selettori e solo campi visibili),
   **12** erano valutati su una pagina di errore o di blocco (503, 403, sfida Seeweb 428); **13** confermati.
7. **Errori di rete illeggibili:** il messaggio era troncato a 200 caratteri prima della causa (**1.240 enti**).

Due fatti nuovi, emersi rimisurando:
- **Blocco per IP del datacenter comparso dopo la beta** sull'hosting Boxxapps (Fastweb, siti Halley `.../zf/index.php`):
  TCP accettato, nessuna risposta HTTP in 60 s dal server; dal portatile (IP residenziale) gli stessi URL rispondono in 3-4 s.
  4 enti del campione erano «accessibili» nella beta. Possibile effetto del giro beta stesso: da verificare con l'hosting.
- **Via «browser normale» (Chrome reale con undetected-chromedriver):** su 167 enti misurati con tutti e quattro i client
  **nessun caso** in cui il solo Chrome reale accede e i client automatici no. Dal datacenter i blocchi sono per IP
  (Akamai su web.spaggiari.eu, 403 di albo.comune.it): bloccato anche Chrome reale. Il Chromium headless è respinto dove
  Chrome reale passa in 10 casi (giustizia.it 403, trasparenza-valutazione-merito.it 500): rilevamento dell'headless,
  ma lì il bot dichiarato e curl passano, quindi non è una violazione per i motori. Dettagli sotto.

## Metodo della diagnosi

- **Campione stratificato di 223 enti** (seme 20261104, al massimo 2 enti per host) con tutti i casi degli indizi:
  vie ANAC/home (30), ricerca assente (20 + sovrapposizioni = 41), WAF del controllo falsi positivi del 3/11 (10),
  WAF da errore TLS (10) e di rete (8) del bot, irraggiungibili 509 (12), connessione chiusa (6), DNS (14), 5xx (6),
  connessione (14), sezione non individuata (25), TLS (8), non riprodotti per transizione (36), controlli (28).
- **Rimisura con log completi**, un ente alla volta, ≥ 5 s per host, dal server (51.158.36.151, AS12876 Scaleway):
  DNS dal resolver di sistema e da 1.1.1.1 e 9.9.9.9; TCP IPv4 e IPv6; TLS con e senza SNI e verifica, SECLEVEL=0;
  `curl -v` con il bot dichiarato, l'UA da browser nuovo (Chrome 154) e quello della beta (Chrome/140.0), IPv4 e IPv6;
  home con individuazione della sezione nel testo, in alt/title/aria-label, nei rimandi e nel DOM renderizzato;
  Chromium headless (Playwright) e Chrome reale con undetected-chromedriver su Xvfb, con ricerca della casella di ricerca
  nel DOM. Per 4 regressioni, controprova dal portatile (IP residenziale).
- **Confronto** automatico beta/rimisura con regole esplicite (`causa()` in `strumenti/diagnosi_beta.py`) e lettura dei log
  per le cause nuove (509 Spaggiari, sigeg, siscom, Boxxapps, Seeweb, TLS dopo redirect).

## Tabella: causa → casi → correzione

Popolazione = conteggio esatto sui dati della beta (30.701 enti). Campione = enti dei 223 in cui la causa è stata osservata
rimisurando (un ente può avere più cause).

| # | Sintomo nella beta | Causa | Tipo | Popolazione | Campione | Correzione (1.2.0) |
|---|---|---|---|---:|---:|---|
| 1 | 509 «irraggiungibile» | ritmo per nome host: 24 fili sullo stesso server (Spaggiari, 2 IP) | ritmo | 1.028 | 11 falsi, 4 «limite di traffico», 2 persistenti | un filo per **IP** (`profili/at/giro.py`); su 429/509 attesa di 60 s e una ripetizione; esito «limite di traffico» |
| 2 | connessione chiusa / 5xx «irraggiungibile» | carico dello stesso server (siscom, halley), errori transitori | ritmo / transitorio | 740 (568 sigeg, v. 4) + 5xx | 17 + 11 non riprodotti | un filo per IP; conferma a ≥ 60 min |
| 3 | «2.231 non riprodotti» | conferma calcolata sui soli rifiuti HTTP anche per esiti di rete/TLS | bug di codice | 2.089 etichette senza senso (142 vere) | — | `conferma` = stesso esito nel giro 2 (≥ 60 min), per esito |
| 4 | tribunali «irraggiungibili» | radice dell'host del file L.190 (sigeg.giustizia.it) presa come home dell'ente | regola | 568 | — | se l'unica home è l'host L.190 e non porta alla sezione: «url non valido» con dettaglio, mai «irraggiungibile» |
| 5 | «sezione non individuata» | home dell'ente in errore (carico) → ricerca sul sito del fornitore del file L.190 (siscom.eu 589, urbi 93, unica.istruzione 59, madisoft 44…) | bug di codice + ritmo | 913 | 6 | nessun ripiego dopo un errore; ritmo per IP |
| 6 | «sezione non individuata» | link non riconosciuto: testo diverso («Fondo/Consiglio trasparente»), menu in JavaScript, home con rimando | regola troppo rigida / JS / redirect | — | 3 + 2 + 1 | `sonde/trova.py`: alt/title/aria-label, `<base>`, meta refresh, `location.href`, frameset, DOM renderizzato |
| 7 | WAF | errore TLS del bot (verifica) + browser senza verifica accettato = «bot respinto» | bug di codice | 176 | 23 | TLS non è mai WAF; errore TLS dopo redirect misurato sull'host finale, client ripetuti senza verifica |
| 8 | WAF | errore di rete del bot (timeout, connessione chiusa) contato come rifiuto | regola troppo rigida | 75 | 14 | conta solo un rifiuto HTTP o una pagina di blocco, ripetuto dopo 30 s |
| 9 | WAF | 403 a entrambi i client senza firma | regola troppo rigida | 828 | 12 (→ accesso negato a tutti), 1 (→ errore del server) | browser headless + Chrome reale: se nessuno passa, «accesso negato a tutti i client» o «errore del server» |
| 10 | TLS → WAF/«solo browser» | redirect http→https con catena incompleta (gazzettaamministrativa.it, esercito.difesa.it) o DH corto: i client HTTP falliscono, i browser no | regola | (nei 176) | 7 + 1 | `misura.py`: `tls_finale`; esito «tls invalido» con tipo |
| 11 | irraggiungibile, causa ignota | messaggio d'errore troncato a 200 caratteri | bug di diagnostica | 1.240 | — | errore completo di curl (`errormsg`, codice) + traccia `-v` archiviata |
| 12 | irraggiungibile (DNS) | dominio inesistente | concorda | 1.390 con NameResolution | 19 concordi, 1 transitorio | DNS anche da resolver pubblici: «inesistente» solo se NXDOMAIN ovunque |
| 13 | irraggiungibile | IndicePA senza schema → https imposto a un sito solo http | regola | — | 2 | home: se https non si connette, si prova http |
| 14 | vie ANAC/home «9 su 277» | denominatore con enti senza una delle due vie (253 su 300) | bug di codice | 253 | 31 | metrica solo su chi ha entrambe le vie |
| 15 | vie ANAC/home | confronto di un URL ANAC non visitato con l'URL finale, uguaglianza esatta | regola troppo rigida | — | 3 equivalenti + 4 coincidenti su 21 | `trova.confronta_vie`: URL finali, normalizzazione, impronta del contenuto; esiti coincidono / stessa sezione / una contiene l'altra / diverse |
| 16 | «ricerca assente» | 13 selettori fissi e solo campi visibili | regola troppo rigida | — | 16 (8 visibili, 8 dietro un pulsante) | `trova.JS_RICERCA` nel DOM: campi, moduli, pulsanti, pagine di ricerca |
| 17 | «ricerca assente» | ricerca valutata su una pagina di errore o di blocco | bug di codice | — | 12 | ricerca valutata solo se la pagina è accettata |
| 18 | accessibile → oggi irraggiungibile | **nuovo**: blocco per IP del datacenter su Boxxapps (Halley), TCP accettato e nessuna risposta | IP | — | 4 (controprova dal portatile) | esito «irraggiungibile» con meccanismo «TCP accettato, nessuna risposta HTTP» e nota «da verificare da IP residenziale» |
| 19 | (non rilevato) | sfida «Seeweb authentic user check» (HTTP 428) ai browser, il bot passa | firma mancante | — | 5 | firma aggiunta (`sonde/sonda.py`) |
| 20 | — | User-Agent della beta («Chrome/140.0», malformato) | User-Agent | — | **0** differenze con l'UA nuovo | UA del Chrome installato (`Chrome/154.0.0.0`) + URL del progetto |
| 21 | — | IPv6 | IPv6 | — | 12 host con AAAA: la via IPv6 del server fallisce (nessuna rotta), ma curl/requests/Chrome ripiegano su IPv4: **nessun esito cambiato** | misura IPv6 registrata; limite noto del server |
| 22 | — | SNI | SNI | — | 0 | TLS senza SNI misurato solo come diagnosi |

## Indizi di partenza, spiegati

| indizio | spiegazione |
|---|---|
| via ANAC e via home coincidono in 9 casi su 277 | 253 enti su 300 non avevano una delle due vie; fra i 47 con entrambe, la beta confrontava URL non visitati con uguaglianza esatta (righe 14-15) |
| 2.231 blocchi della prima prova non si riproducono | 2.089 sono etichette applicate a esiti di rete/TLS rimasti tali; 142 veri (riga 3) |
| solo 13 WAF confermati su 30 | errori TLS e di rete del bot contati come rifiuti; 403 a tutti i client senza firma (righe 7-9); nel campione i 10 enti di quel controllo: 2 WAF (firma Akamai), 7 accesso negato a tutti, 1 TLS |
| 4.461 enti irraggiungibili | 1.028 con 509 (Spaggiari, ritmo), 568 tribunali su sigeg (host del file L.190), connessioni chiuse sotto carico, 1.240 cause illeggibili; DNS inesistenti in gran parte veri |
| 3.034 sezioni non individuate | 913 cercate sul sito del fornitore dopo un errore della home; altre per regole del link, JS, rimandi; circa metà del campione si conferma |
| ricerca assente in 158 enti su 300 | campi non visti (selettori, nascosti) e pagine di errore o di blocco valutate come sezioni (righe 16-17) |

## Via «browser normale» (Selenium + undetected-chromedriver) contro Playwright headless

Matrice degli accessi sui 167 enti con URL della sezione e tutte le identità misurate dal server (S = accettato):

| bot dichiarato | UA browser (curl) | Chromium headless | Chrome reale (uc) | enti | esempi |
|---|---|---|---|---:|---|
| S | S | S | S | 84 | — |
| n | n | n | n | 53 | web.spaggiari.eu (Akamai «Access Denied»), albo.comune.it (403), dgegovpa.it, studiok.it |
| S | S | n | S | 10 | giustizia.it (headless 403), *.trasparenza-valutazione-merito.it (headless 500) |
| n | n | S | S | 8 | gazzettaamministrativa.it (TLS dopo redirect), scuole Spaggiari con 509 |
| S | n | n | n | 5 | *.portaleamministrazionetrasparente.it: sfida Seeweb 428 ai browser, il bot passa |
| S | S | S | n | 5 | scuole Spaggiari (509 al quarto accesso) |
| S | n | S | S | 1 | 509 |
| n | S | S | n | 1 | timeout |

- **«Accessibile a un browser normale ma non ai bot»: 0 casi dal datacenter.** Dove i bot sono respinti per IP, lo è anche
  Chrome reale. Il controllo del 3/11 dal portatile (IP residenziale) aveva mostrato invece Chrome reale accettato su
  web.spaggiari.eu: il discrimine è l'**origine** (datacenter contro residenziale), non il client.
- **Headless rilevato** (10 casi): un sito respinge Chromium headless e accetta Chrome reale; non è una violazione per i
  motori perché il bot dichiarato passa, ma va registrato (meccanismo «solo browser normale» quando anche i client HTTP
  sono respinti).
- Nel giro 1.2.0 Chrome reale si usa solo dove tutto il resto è respinto; l'esito sta nella colonna `via_browser_normale`.

## Pilota 1.2.0 sugli stessi enti

Giro `2026-11-pilota`, metodo 1.2.0, 223 enti del campione, dal server (4/11 16:53-18:41 UTC, giro 2 di conferma ≥ 60 min
dopo il giro 1). Esiti in `pubblica/giri/2026-11-pilota/{enti.csv,riepilogo.json}` sul server; confronto in
`diagnosi/pilota.json` (`strumenti/diagnosi_beta.py pilota --run 2026-11-pilota`, 5/11).

| esito | beta | 1.2.0 |
|---|---:|---:|
| accessibile | 60 | **78** |
| irraggiungibile | 57 | **72** |
| sezione non individuata | 30 | **10** |
| tls invalido | 23 | 11 |
| accesso negato a tutti i client | 16 | 14 |
| bloccato da WAF/anti-bot | 16 | **2** |
| bloccato da robots.txt | 10 | 16 |
| url non valido | 5 | 13 |
| noindex | 6 | 7 |
| violazioni art. 9 (WAF + robots + noindex) | 32 | 25 |

**Conferma.** 1.2.0: 98 confermati, 3 non riprodotti (giro 2 a ≥ 60 min, stesso esito). Beta sugli stessi enti:
35 confermati, 92 «non riprodotti», 3 da confermare. Il difetto della riga 3 non si ripresenta.

**Transizioni principali** (beta → 1.2.0): 55 accessibili restano tali; 12 «sezione non individuata» → accessibile e 10
irraggiungibili → accessibile (righe 1, 5, 6); 14 WAF su 16 cambiano (9 → irraggiungibile, 3 → TLS, 2 → accesso
negato a tutti; righe 7-9); 5 irraggiungibili → robots.txt (sito ora raggiunto); 4 accessibili → irraggiungibile.

**Perché salgono gli irraggiungibili (+15).** 72 = 15 «TCP accettato, nessuna risposta HTTP» (blocco per IP del datacenter,
riga 18, Boxxapps/Halley), 15 DNS della home, 9 TCP in timeout, 9 TLS della home, 7 home in timeout, 7 NXDOMAIN, 8 errori
del server a tutti i client. Non è un peggioramento del metodo: sono cause leggibili al posto di WAF e TLS mal
classificati. I 15 casi «TCP accettato» vanno rimisurati da un'origine residenziale (F2) prima di qualunque uso.

**Difetti residui trovati nel pilota (da correggere prima del giro completo, non ancora corretti):**
1. **Ricerca interna valutata sulle pagine sbagliate.** È valorizzata in 39 enti, di cui 36 «assente», e quasi solo dove la
   sezione **non** è accettata (14 accesso negato, 8 irraggiungibili, 6 TLS, 4 noindex); è vuota in 76 enti accessibili su
   78. È l'opposto della correzione della riga 17: la metrica «ricerca» del pilota non è utilizzabile.
2. **[corretto il 5/11 sera, decisione di Fabio]** «home: TLS» ora classifica **«tls invalido»**; la home si ripete **senza verifica** e, se il contenuto si legge, la navigazione continua (sezione trovata = misurata per intero); il dettaglio dice se il contenuto c'è. Ricalcolo sulle misure del pilota: 18 diventano «tls invalido» (10 catena incompleta, 4 certificato scaduto, 2 DH corto, 2 errore di negoziazione), 2 restano «url non valido» per la regola dell'host L.190. Testo originale del difetto: un
   errore TLS sulla home, senza URL ANAC, è «tls invalido» (riga 10) o «irraggiungibile»; oggi l'esito è incoerente con
   la riga 10.
3. **Via browser normale**: 47 enti «bloccato», nessun «accettato»: conferma dal pilota che dal datacenter Chrome reale
   non aggiunge accessi (v. sopra).

Il cron del sorvegliante del pilota è stato tolto il 5/11.

### Verifica blacklist (R0.4, 5/11 sera, prima parte: dal portatile)

8 URL del pilota rimisurati dal portatile (IP residenziale, curl con UA browser + progetto, 5 s di distanza):

- **Boxxapps/Halley confermata la lista nera dell'IP del server**: 5 host su 7 con «TCP accettato, nessuna
  risposta HTTP» dal server rispondono dal portatile **HTTP 200 in 0,8-4,2 s** (egov.halleysardegna.com,
  castelmassa, ficarolo, manzano, farra). Gli altri 2 non sono silenzio: sac2.halleysac.it risponde subito 403,
  barrali/halleysardegna 500 (errori reali, non blocco dell'origine).
- **Spaggiari**: web.spaggiari.eu risponde subito (403 Akamai al client curl) anche dal portatile: lì il blocco
  è per client/WAF e il 509 è il limite di banda, non una lista nera silenziosa dell'IP.

Conseguenza per il metodo: per gli host Boxxapps l'esito dal solo server non è pubblicabile; serve la conferma
da origine residenziale o Tor (SPECIFICA §4). **Da fare (seconda parte)**: stessa rimisura via Tor, e da Tor/
VPNGate integrati nel nucleo (R3.2).

### Verifica blacklist (R0.4, 5/11, seconda parte: server e Tor a confronto)

I 15 URL con «TCP accettato, nessuna risposta HTTP» della 1.2, rimisurati dal server diretto e da Tor
(curl, UA browser + progetto, 6 s tra richieste, timeout 45 s). Script `strumenti/blacklist_tor.py`, dati
`diagnosi/blacklist-tor-2026-11-05.jsonl`. Exit Tor verificato (`IsTor: true`), e un sito di controllo risponde via Tor in 1 s.

| | dal server (oggi) | da Tor |
|---|---:|---:|
| HTTP 200 | 3 | 0 |
| 301 verso https, poi errore di certificato (curl rc 60) | 9 | 0 |
| 403 immediato (sac2.halleysac.it) | 1 | 0 |
| nessuna risposta in 45 s | 2 (egov.halleysardegna.com) | **15** |

Conclusioni [V sui dati, I sull'interpretazione]:
- Il **blocco dell'IP del server è in gran parte cessato**: 13 casi su 15 rispondono. Era un blocco temporaneo, compatibile
  con un limite di frequenza dopo il giro beta. Resta su egov.halleysardegna.com.
- **Boxxapps/Halley blocca gli exit Tor** in silenzio (TCP accettato, nessuna risposta). Per questi host Tor non è
  un'origine di controprova; serve un IP residenziale o VPNGate. Va scritto nella scala delle origini (SPECIFICA §4, R3.2).
- I 9 «301 + errore certificato» vanno rimisurati con la 1.2.1, dove l'esito atteso è «tls invalido» con la verifica del
  contenuto senza certificato.
