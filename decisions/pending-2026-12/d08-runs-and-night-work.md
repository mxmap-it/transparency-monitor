# D8 — Giri completi, lavori notturni da casa e watchdog

- **Stato:** da decidere, punto per punto.
- **Il /goal non vale come via.** Il /goal del 1/12 («achieve the measurement goal of AT, PVL, FOIA») autorizza le
  misure necessarie all'obiettivo, ma AGENTS.md («il giro completo parte solo con il via di Fabio»), ROADMAP-AT A7 ⛔ e
  `decisions/at-discovery-funnel-2026-12-01.md` («Da decidere: il giro completo») chiedono un via esplicito.
  Qui si chiede **per ogni giro** (correzione A del critico).
- **Gap:** AT-01, AT-10, PVL-05, PVL-12, FOIA-06, OPS-03, OPS-M3 e i lavori via casa di AT-04, W1-2 e W2-8.
- **Chi applica:** W2-3, W1-2, W3-1, W3-2, W3-3, W1-1.

## Domanda

Sette domande chiuse, ognuna sì o no.

| # | domanda | stato di oggi |
|---|---|---|
| **(a)** | Ratifichi il run dell'imbuto AT `full-2026-12` (L0-L4 su 23.813 enti)? Se no, si ferma | **in corso senza via**: avviato il 1/12 alle 22:11 (Roma) su indicazione della sessione del 1/12 sera. Script PID 2665789, log `lavoro/at-discovery/full-2026-12.log`, alle 22:10:44Z a 2.286 enti su 23.813. Fine stimata tra la sera del 2/12 e la mattina del 3/12. **Stop:** `kill 2665789`, poi il processo Python `discovery run --run full-2026-12` (STATE) |
| **(b)** | Le notti L5 dell'imbuto (residenziale, solo 00-07, solo dopo la fine della controprova)? | pronte, non lanciate (`scripts/at_discovery_l5.sh`) |
| **(c)** | Il build AT di W2-3 (`map.py build` sull'export L0-L4, circa 23.800 enti)? È il giro AT completo | non partito |
| **(d)** | Il ricontrollo di W1-2 (13.407 sezioni in 3 giorni UTC diversi, stesso client e stesso UA della prima misura)? Si dichiara come **conferma**, non come giro: serve a D1 | non partito |
| **(e)** | Il giro PVL di dicembre su tutti i 790.235 URL (circa 2 giorni, asmecomm circa 43 h), con l'aggiornamento del mirror ANAC in analisi-spesa-ict (W3-1)? | non partito |
| **(f)** | Il giro FOIA completo (circa 7 h più il residuo), dopo le correzioni del pilota (`docs/FOIA-PILOT.md`, ultima sezione) (W3-3)? | non partito |
| **(g)** | I lavori via casa oltre la controprova, entro i limiti sotto? | l'approvazione del 24/11 copre **solo** la controprova |

Per (g) si chiede anche una scelta sul watchdog:
- **opzione 1:** righe nuove in `scripts/jobs_watchdog.sh` per i lavori lunghi (imbuto e L5, W1-2, W1-3, W1-6, W1-9),
  nessun orario nuovo;
- **opzione 2:** niente righe nuove, con la procedura di ripresa a mano scritta in STATE per ciascun lavoro.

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

## Opzioni

- **A.** Sì da (a) a (f), tutti lanciati a mano.
  - (g) sì, con questi limiti: solo dopo il `.finished` della controprova; uno slot per lavoro; 3 connessioni in tutto;
    tetto di 2.800 URL a notte per tutti i lavori insieme; prima la controprova, poi rc97, AT-04, L5 imbuto, W1-2, L5
    FOIA.
  - Watchdog: opzione 1, solo righe per i lavori esistenti, nessun orario nuovo.
- **B.** Come A, ma (a) si ferma ora e riparte dopo la chiusura di W1-2, perché il Pacer condiviso dà precedenza alla
  conferma.
- **C.** Solo (d), cioè la conferma. Tutti i giri si rinviano al ciclo di gennaio.

## Proposta

**A.**
- **(a)** è già a un decimo e ha avuto un pilota verificato a mano (STATE): fermarlo spreca il lavoro fatto. Riparte
  col Pacer condiviso quando (a) lo riavvia (W1-0).
- **(d)** è la condizione di D1: senza, l'AT resta senza nessun confermato fuori dai 733.
- **(g)** dà ordine e tetto ai lavori via casa: senza un tetto comune la somma dei lavori notturni supera le «decine di
  richieste».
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
