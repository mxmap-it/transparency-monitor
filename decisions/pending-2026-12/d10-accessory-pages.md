# D10 — Pagine accessorie: sintesi del 7/11, sezioni del Monitor, articoli

- **Stato:** deciso il 7/12 (`decisions/fabio-answers-2026-12-07.md`, seconda risposta).
- **Correzione del piano.** Il punto (i) del piano partiva da un fatto falso: «oggi ha il riquadro "superata"». Non è
  vero (correzione C del critico, verificata qui sotto). Il riquadro è lavoro di W1-15.
- **Gap:** PVL-M3, PUBLIC-16, PUBLIC-24. **Chi applica:** W1-15 (riquadro), W2-5 (articoli), W3-4 (indice pubblico).
- **Fonti:**
  - `decisions/publication-2026-11-18.md`: la sintesi del 7/11 è pubblica come `docs/web/monitoraggio-2026-11-07.html`;
  - SPECIFICA §6: articoli «solo dopo revisione di Fabio», con «[? flusso di approvazione]».

## Fatto verificato

`grep -c superata` restituisce **0** su `docs/web/monitoraggio-2026-11-07.html`, l'ultimo commit (987d59d) è del
18/11. Restituisce 0 anche sulla copia pubblica `build/public/monitoraggio-2026-11-07.html`. Verifica fatta il 1/12
alle 23:19. La sintesi del 7/11 è quindi pubblica **senza** l'avviso che i suoi numeri sono superati: per esempio
C2/C3 «confermati» prima della decisione del 1/12.

## Domanda

Tre punti, sì o no.

- **(i)** Quando W1-15 ha messo il riquadro «superata», la sintesi del 7/11 esce dall'indice pubblico all'uscita del
  Monitor? La pagina resta raggiungibile al suo indirizzo, con il riquadro.
- **(ii)** PVL livello 1 e Mappa AT diventano **sezioni del Monitor** invece che dashboard separate? Dal 1/12 sera
  `tools/build_hub.py` le collega da `/public/` come pagine a sé: `pvl-level1`, `residential`, `foia`.
- **(iii)** Gli articoli si approvano uno per uno, con un link a ogni misura citata (SPECIFICA §6)?

## Opzioni

- **A.** Sì a tutti e tre.
- **B.** (i) e (iii) sì; (ii) no: le dashboard restano separate e il Monitor le collega.
- **C.** (i) no: la sintesi resta nell'indice con il riquadro.

## Proposta

**A.**
- **(i)** Una pagina con numeri superati non deve restare tra le prime voci.
- **(ii)** Una sola pagina con un solo filtro di confidenza (D1) evita totali diversi per lo stesso fatto. Oggi la
  dashboard PVL L1 conta URL e il Monitor conta CIG (REVIEW §7.4).
- **(iii)** Un articolo pubblico è una comunicazione: serve l'ok di Fabio (AGENTS.md).

## Numeri

Fonte: `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z.

**Articoli generati, 3**, nessuno con un flusso di approvazione:
- `hoster-pvl-irraggiungibili`;
- `hoster-pvl-datacenter`;
- `hoster-at-sbloccabili`.

**Stessa regola, unità diverse** (REVIEW §7.4):

| fatto | Monitor (CIG) | dashboard PVL L1 (URL) |
|---|---:|---:|
| C2/C3 confermati | 67.308 | 16.717 |
| candidati | 69.472 | 10.764 |

## Se Fabio approva

- W1-15 mette il riquadro.
- W3-4 toglie la sintesi dall'indice e integra le sezioni nel Monitor.
- W2-5 aggiunge lo stato «approvato da Fabio» a ogni articolo e i link alle misure.
