# T-008 · Impacchettare il Transparency Monitor: esiti, workflow visuali, cruscotto live dei lavori

- **Aperto:** 14/12/2026, richiesta di Fabio: «Dobbiamo impacchettare al meglio il transparency monitor, rivediamo i
  rendiconti di outcome e statistiche, introduciamo workflow visuali che spiegano come funziona ovunque e una
  dashboard live che mostra job schedulati di controllo, ricontrollo o che devono partire o sono finiti».
- **Ticket GitHub:** da aprire quando mxmap.it avrà l'accesso a `gh` (regola «un ticket per lavoro», 13/12); fino ad
  allora vale questo file, e ogni commit cita `T-008`.
- **Collegati:** `tools/build_status.py`, `visibilita_pa/dashboards/portal.py` (pagina «Lavori in corso»),
  `scripts/jobs_watchdog.sh`, `pipeline/stages.json`, `visibilita_pa/dashboards/violation_diagrams.py`.

## Perché

- **Lavori in corso è scollegata dalla realtà.** I lotti sono scritti a mano in `build_status.py`, e oggi la controprova
  da casa di dicembre (in corso dal 12/12) risulta «conclusa» perché la scheda guarda ancora il marcatore di novembre.
- **Mancano diversi lavori:** le righe del watchdog, i cron (sito, stato, backup, snapshot, OONI, fine finestra) e le
  dipendenze («parte dopo X», «aspetta il tunnel», «solo di notte»).
- **Non si vede come funziona il Monitor:** ci sono diagrammi per le violazioni e per il perimetro, ma non per il
  flusso di misura (imbuto AT, regola dei 3 giorni PVL, controprova da casa, conferma dei negativi, rilascio).

## Piano

### Fase 1 — un solo registro dei lavori e un cruscotto live

- [x] `pipeline/jobs.json`: ogni lavoro (watchdog, cron, a mano) con id, titolo, pilastro, tipo (misura,
      ricontrollo, controprova, scoperta, pubblicazione, manutenzione), che cosa fa, innesco (watchdog o cron),
      condizioni (notte, tunnel, dopo un altro lavoro), log, lock, marcatore, file di stop e avanzamento.
- [x] `tools/build_status.py` legge il registro e calcola lo stato: in corso, pronto, in attesa (con il motivo),
      pianificato (prossima esecuzione del cron), fermo, concluso (con la data).
- [x] Test: ogni riga `job`/`script_job` del watchdog ha una voce nel registro; parser cron; stati.
- [x] Pagina «Lavori in corso»: contatori per stato, filtri per pilastro e tipo, le prossime 24 ore, le catene di
      dipendenza, il tunnel e la finestra.

### Fase 2 — workflow visuali ovunque

- [x] Generatore SVG dei flussi (stesso stile dei diagrammi delle violazioni: colori fissi su fondo chiaro, validi anche per le slide, scaricabili).
- [x] Flussi: pipeline complessiva; AT (imbuto L0-L5, mappa, ricontrollo, conferma dei negativi); PVL (livello 1,
      regola dei 3 giorni, controprova da casa); FOIA; rilascio e snapshot.
- [x] Nelle pagine: pagina nuova «Come funziona» (menu e piè di pagina), home, metodo, PVL, gruppi AT e PVL di
      Violazioni; ogni lavoro di «Lavori in corso» rimanda al suo flusso.

### Fase 3 — revisione dei rendiconti di esito e delle statistiche

- [ ] Rileggere statistiche, violazioni e pagine dei pilastri: denominatori espliciti, stessi numeri tra le pagine,
      stato della misura (provvisorio o confermato) e data di ogni cifra.
- [ ] Un «rendiconto di esito» per ogni giro: universo, misurati, esiti per classe, confermati, in attesa.
- [ ] Integrare il giro PVL di dicembre quando la controprova da casa finisce (STATE.md, punto di ripresa).

## Fatto quando

La pagina «Lavori in corso» mostra ogni lavoro reale con lo stato vero, i diagrammi dei flussi sono nelle pagine,
le cifre delle statistiche tornano tra le pagine, i test passano e la CI è verde.

## Registro

- 14/12: fase 1 e 2. Registro `pipeline/jobs.json` (34 lavori: 27 del watchdog o a mano, 7 cron), stato con motivi
  e prossima esecuzione, pagina «Lavori in corso» rifatta (contatori per stato cliccabili, filtri per pilastro e tipo,
  prossime 24 ore, «parte dopo»), 5 flussi SVG e pagina «Come funziona». Corretto: la controprova da casa di dicembre
  risultava «conclusa» (la scheda guardava il marcatore di novembre).
