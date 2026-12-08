# T-006 · Censimento della struttura di ogni sezione AT (tutte le sotto-sezioni, primo e secondo livello)

- **Aperto:** 8/12/2026, su domanda di Fabio («rilevare automaticamente tutte le AT e tutte le strutture delle AT»).
- **Collegati:** T-005 (stato «senza struttura», decisione dell'8/12), METODO at-confirm, ROADMAP R14.

## Problema

Oggi il software usa la struttura della sezione solo per **riconoscerla**: `discovery.validate_landing` cerca le 23
sotto-sezioni di primo livello dell'all. A del d.lgs. 33/2013 (`SUBSECTIONS`) e ne chiede almeno 3. Non registra, per
ogni ente, **quali** sotto-sezioni ci sono e quali mancano, non guarda il secondo livello, non segue i link delle
sotto-sezioni e non distingue i modelli per tipo di ente (comuni, scuole, società, ordini professionali hanno
obblighi diversi). Lo stato «senza struttura» (meno di 3) è una soglia, non una misura della completezza.

## Proposta

1. **Primo livello, per ogni sezione misurata:** elenco delle 23 sotto-sezioni trovate/mancanti con il testo del link e
   l'URL di ciascuna (dal DOM reso, come L2-L3, menu aperti), registrato nella risorsa (`structure`), con sha256.
2. **Secondo livello:** per ogni sotto-sezione di primo livello, una GET (≥ 5 s per host) e il confronto con le
   sotto-sezioni di secondo livello dell'all. A (tabella della delibera ANAC 1310/2016 e degli schemi standard
   ANAC 2024-2025 dove applicabili), una tabella `at_structure` per ente.
3. **Obblighi per tipo di ente:** matrice tipo di ente × sotto-sezione (non tutte valgono per tutti: es. «strutture
   sanitarie private accreditate», «interventi straordinari»), da validare con Fabio/giurista prima dell'uso pubblico.
4. **Misura pubblica:** indice di completezza per ente (sotto-sezioni presenti / dovute), mai una violazione per
   singola sotto-sezione senza la validazione giuridica; pagina di verifica per tipo.
5. **Ciclo di retroazione:** campione manuale per tarare i sinonimi (le etichette reali variano), ogni etichetta
   non riconosciuta diventa una regola con test.

## Verifica

Campione stratificato di 100 sezioni (tipo di ente × piattaforma): precisione e richiamo per sotto-sezione ≥ 95%
prima della pubblicazione.

## Decisioni da chiedere a Fabio

- fonte normativa della matrice degli obblighi per tipo di ente;
- se la completezza va pubblicata come indice o come elenco delle mancanze.
