# D8 — Giri completi, lavori notturni da casa e watchdog

- **Stato:** **deciso il 2/12: proposta A** («fai il giro completo», `decisions/fabio-answers-2026-12-02.md`): sì da (a)
  a (f); (g) con la regola (g1) e il watchdog opzione 1. Applicazione qui sotto, sezione «Applicazione (2/12)».
- **Il /goal non vale come via.** Il /goal del 1/12 («achieve the measurement goal of AT, PVL, FOIA») autorizza le
  misure necessarie all'obiettivo, ma AGENTS.md («il giro completo parte solo con il via di Fabio»), ROADMAP-AT A7 ⛔ e
  `decisions/at-discovery-funnel-2026-12-01.md` («Da decidere: il giro completo») chiedono un via esplicito.
  Qui si chiede **per ogni giro** (correzione A del critico).
- **Gap:** AT-01, AT-10, PVL-05, PVL-12, FOIA-06, OPS-03, OPS-M3 e i lavori via casa di AT-04, W1-2 e W2-8.
- **Chi applica:** W2-3, W1-2, W3-1, W3-2, W3-3, W1-1.

## Domanda

Sette domande chiuse, ognuna sì o no; per (g) anche quale delle tre regole sotto vale.

| # | domanda | stato di oggi |
|---|---|---|
| **(a)** | Ratifichi il run dell'imbuto AT `full-2026-12` (L0-L4 su 23.813 enti)? Se no, si ferma | **in corso senza via**: avviato il 1/12 alle 22:11 (Roma) su indicazione della sessione del 1/12 sera. Script PID 2665789, log `lavoro/at-discovery/full-2026-12.log`, alle 22:10:44Z a 2.286 enti su 23.813, alle 23:00:14Z a 3.685. Fine stimata tra la sera del 2/12 e la mattina del 3/12. **Stop:** `kill 2665789`, poi il processo Python `discovery run --run full-2026-12` (PID 2678147 alle 23:58; STATE) |
| **(b)** | Le notti L5 dell'imbuto (residenziale, solo 00-07, solo dopo la fine della controprova)? | pronte, non lanciate (`scripts/at_discovery_l5.sh`) |
| **(c)** | Il build AT di W2-3 (`map.py build` sull'export L0-L4, circa 23.800 enti)? È il giro AT completo | non partito |
| **(d)** | Il ricontrollo di W1-2 (13.407 sezioni in 3 giorni UTC diversi, stesso client e stesso UA della prima misura)? Si dichiara come **conferma**, non come giro: serve a D1 | non partito |
| **(e)** | Il giro PVL di dicembre su tutti i 790.235 URL (circa 2 giorni, asmecomm circa 43 h), con l'aggiornamento del mirror ANAC in analisi-spesa-ict (W3-1)? | non partito |
| **(f)** | Il giro FOIA completo (circa 7 h più il residuo), dopo le correzioni del pilota (`docs/FOIA-PILOT.md`, ultima sezione) (W3-3)? | non partito |
| **(g)** | I lavori via casa oltre la controprova, entro i limiti sotto? | l'approvazione del 24/11 copre **solo** la controprova |

Per (g) si chiede quale regola vale per il volume via casa, perché oggi ce ne sono due diverse (sezione «Già
deciso»):
- **(g1)** tetto comune di **2.800 URL a notte** per tutti i lavori insieme. È il ritmo che la controprova approvata
  tiene già. È una **deroga** a LEGGIMI («decine di richieste, mai migliaia»: 2.800 sono migliaia) e aggiunge un tetto
  che P1 del 6/11 non aveva;
- **(g2)** P1 senza tetto: solo il ritmo per host e per IP, le 3 connessioni e la finestra. LEGGIMI va riscritto;
- **(g3)** LEGGIMI alla lettera per i lavori nuovi: decine di richieste a notte. Gli altri lavori via casa slittano al
  ciclo di gennaio; la controprova resta coperta dal 24/11.

Per (g) si chiede anche una scelta sul watchdog:
- **opzione 1:** righe nuove in `scripts/jobs_watchdog.sh` per i lavori lunghi (imbuto e L5, W1-2, W1-3, W1-6, W1-9),
  nessun orario nuovo;
- **opzione 2:** niente righe nuove, con la procedura di ripresa a mano scritta in STATE per ciascun lavoro.

## Già deciso

- **P1, 6/11** (`PROBING-METHOD.md` §8): «Nessun tetto fisso di URL per notte». L'unico limite è il ritmo per
  destinazione: ≥ 5 s fra richieste allo stesso host e allo stesso IP. Il conto di P1: circa 600-900 URL per IP per
  notte, moltiplicati per il numero di IP distinti.
- **Quando, 6/11 sera** (`PROBING-METHOD.md`, origine residenziale): «quando serve, anche di giorno». Supera la
  finestra 01-06 della prima stesura. Decine di richieste in parallelo, mai migliaia di istanze, `--parallel` al più
  32.
- **LEGGIMI del tunnel** (`/opt/residenziale/LEGGIMI.md`, ultima modifica 30/11): «Ritmo umano: decine di
  richieste, mai migliaia; pausa >= 5 s per host», e solo per i siti che bloccano il server.
- **24/11** (`decisions/finalization-2026-11-24.md`, punto 3): approvata la controprova, con il campione di 2 URL per
  host.
- **Piano di dicembre** (W1-0 e critico, gruppo A): uno slot di `core/tunnel.py` per lavoro, 3 connessioni in tutto,
  finestra 00-07.

**Il conflitto da sciogliere.** P1 e LEGGIMI non dicono la stessa cosa: P1 non mette tetti, LEGGIMI parla di decine
di richieste. La controprova approvata gira già a circa 2.800 URL a notte, quindi oltre LEGGIMI. Il piano di dicembre
è più stretto del 6/11 sulla finestra: 00-07 invece di «anche di giorno». (g) chiede a Fabio quale regola vale.

## Domanda notturna: quanto lavoro chiede la linea di casa

`/opt/residenziale/LEGGIMI.md`: «Ritmo umano: decine di richieste, mai migliaia», linea di circa 30 Mbit, IP
personale. Il tetto comune è 3 connessioni in tutto, finestra 00-07, con uno slot di `core/tunnel.py` (W1-0).

| lavoro via casa | volume | notti stimate | fonte |
|---|---|---|---|
| controprova PVL e AT residua (già approvata) | 8.563-14.200 URL su 7.249 host | 3-5 notti utili, circa 2.800 URL a notte | piano §2, PVL-04; `run.json`: «IN CORSO: 25756 verdetti; 10764 URL KO ancora in coda» |
| 1.061 errori rc97 del 26/11 (tunnel conteso) | 1.061 URL | meno di 1 | OPS-14 |
| cross-pvl residenziale (avanza col cron esistente) | coppie restanti | — | AT-06 |
| L5 dell'imbuto, punto (b) | pilota: 18 enti in coda su 180 (10%). Se la quota tiene, circa 2.400 enti su 23.813 | da misurare dopo L0-L4 | STATE, imbuto |
| AT-04, seconda origine per i 733 bloccati | 1.106 sezioni × 2 notti | 2 | W1-1 |
| L5 dell'accesso civico | da stimare dopo L0-L4 FOIA | — | W2-8 |
| coda residenziale del ricontrollo W1-2 | da stimare dopo la prima passata | — | W1-2 |
| prova d'esito di D3 (ricerche nei motori dal Chrome condiviso, che esce da casa) | fino a 733 ricerche | da stimare | D3 |
| seconda origine per «home irraggiungibile», se D7 sceglie B (soglia di #85: almeno 3 prove in ≥ 7 giorni, due origini) | `full-2026-12` alle 23:00Z: 13 enti su 3.685 (0,35%); pilota: 16 su 180. Se la quota del giro tiene, circa 100 enti × 2 URL (home IPA e URL ANAC) × 1-3 prove da casa. #85 vuole anche una prova in orario d'ufficio: fuori dalla finestra 00-07, quindi dal server o di giorno (P1) | da stimare a fine L0-L4, su almeno 7 giorni | D7; log `lavoro/at-discovery/full-2026-12.log` |

## Opzioni

- **A.** Sì da (a) a (f), tutti lanciati a mano.
  - (g) sì, con la regola (g1) e questi limiti: solo dopo il `.finished` della controprova; uno slot per lavoro;
    3 connessioni in tutto; tetto di 2.800 URL a notte per tutti i lavori insieme; prima la controprova, poi rc97,
    AT-04, L5 imbuto, seconda origine di D7, W1-2, L5 FOIA.
  - Watchdog: opzione 1, solo righe per i lavori esistenti, nessun orario nuovo.
- **B.** Come A, ma (a) si ferma ora e riparte dopo la chiusura di W1-2, perché il Pacer condiviso dà precedenza alla
  conferma.
- **C.** Solo (d), cioè la conferma. Tutti i giri si rinviano al ciclo di gennaio.

## Proposta

**A.**
- **(a)** è già oltre un decimo (3.685 enti su 23.813 alle 23:00Z) e ha avuto un pilota verificato a mano (STATE):
  fermarlo spreca il lavoro fatto. Riparte col Pacer condiviso quando (a) lo riavvia (W1-0).
- **(d)** è la condizione di D1: senza, l'AT resta senza nessun confermato fuori dai 733.
- **(g1)** non aggiunge carico alla linea rispetto a oggi: il tetto è il ritmo che la controprova approvata tiene già.
  Mette in fila gli altri lavori invece di sommarli e rende esplicita la deroga a LEGGIMI, che oggi è solo di fatto.
  Del P1 resta tutto, tranne l'assenza di tetto. Se Fabio preferisce P1 senza tetto (g2), LEGGIMI va riscritto; con
  (g3) i lavori via casa oltre la controprova slittano al ciclo di gennaio.
- **Watchdog:** le righe sono quelle già proposte in STATE per l'imbuto, più le analoghe per W1-2, W1-3, W1-6 e W1-9.

## Numeri

Fonte: `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z.

| | valore |
|---|---:|
| enti AT non misurati | 13.680 |
| AT measured, cioè con un solo passaggio (li conferma (d)) | 9.482 |
| CIG `link_not_sampled`, mai misurati (li copre (e)) | 250.849 |
| URL PVL misurati al livello 1, sul campione di novembre | 597.420 su 790.235 |
| enti FOIA misurati (pilota), su 10.215 con sezione AT misurata | 200 |

## Se Fabio approva

- Ogni pacchetto lancia il suo lavoro come mxmap.it, in background e ripartibile, con PID, log e comando di stop
  scritti in STATE.
- Le righe del watchdog entrano solo con il sì all'opzione 1.

## Applicazione (2/12, pomeriggio)

PID, log e comandi di stop di ogni lavoro: STATE.md, voce «D8 applicata».

- **(a)** Ratificato `full-2026-12`: gira dalle 08:08Z del 2/12 col Pacer condiviso (script PID 482222, Python
  482228). Non riavviato. Riga nel watchdog.
- **(b)** L5 dalla riga del watchdog. Parte solo se esiste `lavoro/residential/countercheck-2026-11.finished`, solo
  di notte e solo col tunnel su. Prende uno slot e gira con un filo, entro il tetto della notte.
- **(c)** `scripts/at_build_run.sh`, in attesa del `.finished` dell'imbuto. Poi `discovery export` e
  `map build --run at-home-2026-12 --ladder`.
- **(d)** Ricontrollo W1-2: lasciato com'è, più le righe del watchdog.
- **(e)** Giro PVL `2026-12-pvl`: 790.710 URL, cioè i 790.235 distinti più 475 link scritti male. Partito alle
  12:39Z, in parallelo a `2026-12-recheck`, che aspetta ancora l'imbuto. Il Pacer condiviso tiene i 5 s per IP
  fra i due. Il mirror ANAC si aggiorna in analisi-spesa-ict con i suoi strumenti, come mxmap.it. Restano aperti
  link_cig e L0 di dicembre (STATE).
- **(f)** Il pilota `foia-pilot-2026-12b` era già finito (08:26Z, 200 su 200, 0 errori di validazione). Il giro
  completo `foia-2026-12` parte dal watchdog alla fine dell'imbuto, perché l'universo prende le ricette da
  `discovery.sqlite`. Nessuna PEC.
- **(g)** g1 in `core/tunnel.py`, versione ops-pace-0.4, con test, METODO e riga nel registro. Righe del watchdog
  solo per imbuto, L5, W1-2, W1-3, W1-6, giro PVL e giro FOIA. Nessun cron nuovo.
