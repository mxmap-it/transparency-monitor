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
- Un esito di rete è KO solo dopo **3 giorni diversi** (METODO, 1.3.0). Il campionamento prende almeno 1 URL per
  mese di copertura.

## Operatività
- STATE.md aggiornato, commit e push a ogni passo chiuso.
- Server: nessun uso di `/tmp`; vietati `git stash -u` e `git clean`; i lavori lunghi girano con `nice`, sono
  ripartibili e hanno un watchdog in cron; il giro completo parte solo con il via di Fabio.
- Nessuna PEC e nessuna comunicazione a terzi.
- Divieti di accesso: niente CAPTCHA, niente login, nessuna impersonazione di Googlebot, Bingbot o crawler AI.
- Ritmo: almeno 5 s tra due richieste allo stesso host.
- `esiti/` è in `.gitignore`: i risultati da versionare si aggiungono con `git add -f` e si verifica con
  `git ls-files` che siano entrati.
