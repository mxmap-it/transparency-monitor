# Coda di lavoro per i contributori

- `queue/`: un file per compito, generato dai buchi nei dati con `python pipeline/run.py run research-queue`. Non si
  modifica a mano: si rigenera a ogni run.
- `claims/`: un file per compito preso, `<task_id>.md`, con chi lo svolge e la data. Chi prende un compito apre subito
  una pull request con il solo file di claim. Un claim senza pull request di risultati dopo 14 giorni si considera
  libero.
- `results/`: i risultati, `<task_id>.csv`, nel formato scritto nel compito.

## Famiglie di compiti

| famiglia | che cosa si chiede | da dove viene |
|---|---|---|
| `at-negative-recheck` | trovare la sezione «Amministrazione trasparente» degli enti per cui il Monitor non l'ha trovata | enti `at_not_measured` dell'ultimo run |

Le famiglie nuove si aggiungono in `pipeline/queue.py`, con la loro descrizione qui e un test.

## Come si usano i risultati

Un risultato non entra nel Monitor da solo (decisione di Fabio, 13/12/2026): la pipeline rimisura ogni sezione
segnalata con le proprie regole. Se la sezione c'era e il software non l'aveva trovata, è un difetto del software:
apriamo un ticket in `docs/tickets/` e il metodo si corregge con un test.
