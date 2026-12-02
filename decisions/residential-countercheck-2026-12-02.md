# Controprova residenziale: screenshot di chiusura e riprova dal server (proposte, 2/12/2026)

Pacchetto W1-1, dopo la verifica della residential-countercheck-0.2. Sono scelte di metodo: le propongo qui e le
applico solo quando Fabio decide. Fanno eccezione i punti segnati «applicato», che seguono regole già decise.
Il metodo è in METODO «Controprova residenziale», revisione 0.2.

## 1. Screenshot di chiusura (PROBING-METHOD §4 e P8)

**Che cosa c'è.** Il codice fa uno screenshot WebP < 80 KB della pagina vista da casa (`citizen_view`). Per
`datacenter_blocked` ne fa anche uno della pagina vista dal server (`datacenter_view`). Le due immagini insieme
documentano l'accesso parziale. Ogni screenshot porta una fascia con URL, ora, origine neutra
(`residential/line-1`, mai un nome di persona) e versione del metodo.

**(i) Quando: applicato in via provvisoria, da ratificare.** Durante la controprova gli screenshot non si fanno
(`--screenshots none` nella riga del watchdog), si fanno dopo il `.finished` con il comando `screenshots`.
- Perché: ogni foto apre un Chromium nuovo. Un errore di rete costa fino a 45 s, e per `datacenter_blocked` le foto
  sono due.
- Il `.finished` blocca cross-pvl-residential, il ripasso dei 1.061 rc97, l'L5 dell'imbuto e AT-04 da casa:
  rallentare la controprova sposta tutto il calendario.
- Il prezzo: la foto è di qualche giorno dopo il verdetto. L'ora sta nella fascia e nella tabella `screenshots`,
  quindi lo scarto si vede sempre.
- Al 2/12 i casi da fotografare sono 3.447 coppie host × verdetto, più quelle delle prossime notti.
- **Domanda.** Va bene così? Se sì, serve una riga del watchdog che lanci `countercheck.py screenshots --until 07:00`
  dopo il `.finished` (D8). Senza la riga lo lancio a mano.

**(ii) Quanti.** Uno per host e verdetto (`--screenshots host`), perché campione e verdetto sono per host.
PROBING-METHOD §4 parla di uno screenshot «per caso chiuso».
- Per caso: circa 16.000 URL `datacenter_blocked` più 2.400 `blocked_everywhere` già chiusi, cioè 5-6 volte le foto
  e le notti.
- **Proposta:** uno per host e verdetto. `--screenshots all` resta per i casi da pubblicare uno per uno.

**(iii) Pagina d'errore.** Quando la pagina non si apre, Chromium headless (la shell di Playwright) non disegna la
propria pagina d'errore. La controprova fotografa allora una pagina sua, con il codice di Chromium (es.
`ERR_CONNECTION_TIMED_OUT`), e lo dichiara nella pagina stessa.
- L'alternativa è il Chromium «nuovo headless», che disegna la pagina d'errore vera, ma va installato e provato.
- **Proposta:** tenere la pagina della controprova, con il codice di Chromium.

**(iv) Oltre 80 KB: applicato.** Qualità 60, 45, 30 e 20 a grandezza piena. Se non basta, la foto si riduce al 75%
e poi al 50% della grandezza. Se nemmeno così sta sotto 80 KB non si salva: l'errore si registra e il verdetto non
cambia. La riduzione va nella colonna `scale`.

## 2. Un solo client per le risposte HTTP delle liste esterne: applicato

Questa scelta segue una regola già decisa: le passate di conferma usano lo stesso client e lo stesso UA della prima
misura.
- La lista di W1-3 (`pvl-level1-http-2026-12`: 404, 401, altri 4xx) viene dal PVL L1. Il PVL L1 scarica con curl e
  UA da browser, cioè `browser_ua`.
- Da casa si prova solo `browser_ua`. Se passa, la riprova dal server usa lo stesso client.
- La scala completa (bot, `browser_ua`, Chromium headless) costerebbe 3 richieste per URL, con il browser, senza
  dire nulla di più su un 404.
- Una lista che viene da un'altra misura dichiara il suo client nella colonna `client`.

## 3. Riprova dal server con un client diverso da quello che è passato da casa (da decidere)

**Il problema.** Quando un URL passa da casa, la controprova lo riprova subito dal server, sempre con il bot (curl).
Se da casa era passato solo un gradino browser, il confronto mette insieme due cose diverse:
- l'effetto dell'origine (casa o datacenter);
- l'effetto del client (curl o browser).

**I numeri** (DB del 2/12, 01:00 ora italiana):
- 2.841 righe `datacenter_blocked` sono passate da casa solo con un gradino browser: 2.789 con Chromium headless e
  52 con `browser_ua`, su 464 host.
- In 2.478 di queste ogni rifiuto, sia da casa sia dalla riprova del server, è un errore TLS. Le fonti sono
  `cross-pvl` (125 righe su 125 host) e `pvl-level1` (2.353 righe su 323 host).
- In questi casi il server raggiunge il sito fino alla stretta di mano TLS e curl fallisce sulla catena incompleta.
  Chromium la completa via AIA.
- Per la decisione del 1/12 (`decisions/tls-incomplete-chain-2026-12-01.md`) è un avviso tecnico, non un blocco
  dell'origine. Oggi invece risultano «bloccati solo dal datacenter», cioè accesso parziale.
- Fra questi casi ci sono anche le 125 sezioni AT di `cross-pvl`, che toccano i 733 enti di AT-04.

**Proposta, in due parti.**
- **(a) Da subito.** Riprova dal server con lo stesso client che è passato da casa. Per Chromium headless vuol dire un
  Chromium dal server: circa 10 s in più sul 15% degli URL accettati.
- **(b) Le righe già chiuse.**
  - Le 2.478 righe «solo TLS» passano, senza nuove richieste, a `recovered` con l'avviso `tls_incomplete_chain`. Il
    verdetto si ricava dalla scala registrata.
  - Le altre 363 righe tornano in coda (`requeue`) e si rifanno con la regola (a).
- Cambia il significato di un verdetto, quindi serve la decisione di Fabio, una nuova versione del metodo
  (residential-countercheck-0.3) e il ricalcolo di AT-04.
- Finché Fabio non decide, la 0.2 riprova con il bot come la 0.1. Il limite è scritto in METODO.
