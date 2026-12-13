# Regole per gli agenti (visibilita-pa / transparency-monitor)

Valgono per ogni agente o sessione che lavora su questo repository. Valgono anche le regole del progetto padre
(analisi-spesa-ict `AGENTS.md` §3). In caso di dubbio decide Fabio.

## Lingua
- **Tutta la terminologia tecnica è in inglese, senza eccezioni per il codice nuovo** (decisione di Fabio,
  ribadita il 5/11/2026). Rientrano: nomi di directory e file, moduli, funzioni, variabili, costanti, comandi e
  sottocomandi CLI, script, chiavi dei dati nuovi, colonne nuove, nomi di schema, stati, codici di famiglia.
  Esempi: `scripts/recheck.sh` (non `ricontrolla.sh`), `ko_days` (non `giorni_ko`), `tools/` (non `strumenti/`).
- **In italiano**: documentazione (METODO, SPECIFICA, STATE, RAPPORTO…), messaggi di commit, comunicazioni,
  commenti e docstring, ed etichette mostrate nell'interfaccia. Le etichette stanno in tabelle che associano un
  codice inglese a un testo italiano (es. `LABELS` in `dashboards/exemptions.py`), mai nei dati.
- Fanno eccezione, perché sono debiti dichiarati in SPECIFICA §0 e non modelli da copiare:
  - i nomi interni ereditati dalla 1.2.x;
  - le chiavi già pubblicate (`esito`, colonne CSV dei giri AT, tabelle `enti/misure/esiti`);
  - i nomi delle colonne delle fonti (es. `settore`, `modalita_realizzazione` del mirror ANAC).
  Cambiarli è un cambio di formato da dichiarare. Non si aggiungono nuovi nomi italiani accanto a loro.
- Prima di ogni commit: `grep` dei nomi nuovi; il test `tests/test_pvl_exemptions.py::test_identificatori_in_inglese`
  è il modello per i moduli nuovi.

## Metodo
- Ogni cambiamento di misura o classificazione arriva **nello stesso commit** con METODO.md e una riga nel registro
  delle revisioni (regola in testa a METODO.md).
- Le decisioni di perimetro, metodo e comunicazione sono di Fabio: si propongono **prima** in `decisions/`, con il
  perché, e si applicano solo dopo la sua decisione.
- **Ogni classe di violazione ha la sua spiegazione grafica** (Fabio, 9/12/2026): un diagramma che mostra
  tecnicamente dove si rompe la catena e perché si realizza il presupposto della violazione normativa (obbligo →
  che cosa accade qui), in `visibilita_pa/dashboards/violation_diagrams.py`, esportato anche in SVG per le slide.
  Una classe nuova o cambiata arriva con il suo diagramma (test `test_violation_diagrams`).
- Un esito di rete è KO solo dopo **3 giorni diversi** (METODO, 1.3.0). Il campionamento prende almeno 1 URL per
  mese di copertura.

## Operatività
- STATE.md aggiornato, commit e push a ogni passo chiuso.
- **Un ticket GitHub per ogni lavoro** (regola di Fabio del 13/12/2026, valida per tutti i progetti): ogni
  funzionalità da fare, base dati da creare o analisi ha un ticket aperto prima di iniziare, ben documentato (che cosa,
  perché, piano a caselle, quando è fatto), tenuto aggiornato (caselle, commenti con commit e numeri) e chiuso alla
  fine con l'esito. Se lo stesso tema riprende più avanti si apre un ticket nuovo che rimanda al vecchio («Seguito
  di #n»), senza riaprirlo. Ogni commit cita il suo ticket (`#n`).
- Server: nessun uso di `/tmp`; vietati `git stash -u` e `git clean`; i lavori lunghi girano con `nice`, sono
  ripartibili e hanno un watchdog in cron; il giro completo parte solo con il via di Fabio.
- Nessuna PEC e nessuna comunicazione a terzi.
- Divieti di accesso: niente CAPTCHA, niente login, nessuna impersonazione di Googlebot, Bingbot o crawler AI.
- Ritmo: almeno 5 s tra due richieste allo stesso host.
- `esiti/` è in `.gitignore`: i risultati da versionare si aggiungono con `git add -f` e si verifica con
  `git ls-files` che siano entrati.

## Dati per ente e IndicePA arricchito (issue #4, decisioni di Fabio del 2/12/2026)
- **Chi cambia un dato per ente** (sito, sezione AT, ufficio padre, ambito, recapiti…) aggiorna il **proprio file
  pubblicato** (nuovo run o nuova versione, mai riscrittura), ne alza la versione del metodo in METODO.md e annota la
  fonte per riga. Nessun progetto scrive nei file degli altri.
- **Chi consuma** un dato di un altro progetto dichiara la versione usata in un file versionato (es. il run di
  indicepa-expand in `config/` del consumatore, o `config/indicepa-arricchito.txt` con `AAAA-MM`) e la registra in
  `tools/indicepa_enriched/consumers.json`. `python3 tools/indicepa_enriched/check_consumers.py` segnala chi è indietro
  (uscita 1): si esegue prima di ogni rilascio e dopo ogni nuovo run.
- **Il rilascio mensile** `data/releases/indicepa-arricchito/AAAA-MM/` si rigenera solo con
  `nice .venv/bin/python tools/indicepa_enriched/build.py --release AAAA-MM --previous <rilascio precedente>`, mai a
  mano; i file grandi vanno nella release GitHub `indicepa-arricchito-AAAA-MM` (con `inputs.tar.gz` da `--pack-inputs`).
  Un cambio di schema che rompe la compatibilità alza la versione principale e si annuncia un mese prima. I conflitti
  del rilascio diventano issue nel progetto che li ha generati.

## Contributori esterni e loro agenti (decisione di Fabio, 13/12/2026)
- Si parte da [AGENT-QUICKSTART.md](AGENT-QUICKSTART.md): un prompt da dare al proprio agente. La pipeline è in
  [pipeline/PIPELINE.md](pipeline/PIPELINE.md) (`python pipeline/run.py`), la coda di lavoro in
  [research/](research/README.md).
- I contributori esterni lavorano su un branch e aprono una pull request; entra solo con l'approvazione di Fabio, che
  viene notificato. Le sessioni di Fabio (agenti compresi) restano autorevoli e lavorano su `main` come sempre.
- Valgono per tutti le regole di Operatività sopra (5 s per host, niente CAPTCHA né login, nessuna comunicazione agli
  enti) e il contratto degli stadi di PIPELINE.md. I nomi dei RUP sono dati pubblici e restano.
- Le misure dei contributori non diventano verdetti da sole: sono segnalazioni o seconde prove che la pipeline
  riverifica.
- **Chi migliora il metodo lo documenta nella stessa pull request:** METODO.md con il registro delle revisioni, un
  test e, se cambia come lavorano gli agenti, questo file. Uno stadio nuovo o cambiato aggiorna `pipeline/stages.json`.
- Solo italiano per prompt e documentazione; terminologia tecnica in inglese (sezione Lingua).
