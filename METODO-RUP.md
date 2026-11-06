# Come reperire il RUP dei CIG da notificare

Stato: **metodo definito, prototipo da fare** (Fabio, 7/11/2026). Il codice in `visibilita_pa/products/pvl/rup.py` è un
primo abbozzo archiviato: non va esteso finché non facciamo il prototipo insieme.

## Perimetro

- Il RUP serve **solo per i CIG da notificare** di un ciclo (violazioni PVL o AT). È un passo del ciclo di notifica
  (F3), non un'anagrafica di tutti i CIG.
- Input: l'elenco dei CIG del ciclo (`python -m visibilita_pa.products.pvl.rup notify-list --cycle <ciclo>`).
- **Niente accesso civico ad ANAC per i RUP** (decisione di Fabio, 7/11/2026).

## Perché non c'è una fonte in blocco [V, 6/11/2026]

- Negli open data ANAC il RUP non c'è:
  - nessuno dei 70 dataset CKAN lo contiene;
  - i CSV di CIG, smartCIG, aggiudicazioni, stazioni appaltanti, pubblicazioni e centri di costo non hanno nomi;
  - gli OCDS bulk non hanno `contactPoint`;
  - l'API degli avvisi PVL dà ente e aggiudicatari, non il RUP.
- La scheda pubblica `https://dettaglio-cig.anticorruzione.it/cig/<CIG>` mostra la sezione «Incaricati» (nome, cognome,
  ruolo). L'abbiamo visto nel codice JS pubblico della pagina; le prove, con sha256, stanno in analisi-spesa-ict
  `report/convenzioni/accesso-civico/prove-anac-incaricati/`. La scheda è dietro il CAPTCHA mosparo.

## Metodo 1: navigazione web

- Pagina: quella che indicherà Fabio. Finché non la indica, il metodo resta in attesa.
- Strumento: **Chrome vero**, non headless, con il profilo di Fabio.
- Ritmo: un CIG alla volta, con pause lunghe fra i click e fra le pagine. Mai in parallelo e mai fuori dal ritmo
  concordato.
- **CAPTCHA:** se la pagina lo presenta, lo risolve **Fabio a mano**. Mai in automatico, neppure quando è
  «solo una spunta»: è un sistema anti-bot e non si aggira (AGENTS.md). Dopo il CAPTCHA si prosegue nella stessa sessione.
- Niente chiamate dirette alle API dietro la pagina, né alla scheda CIG né a Superset.
- Prova per ogni CIG: URL, data e ora, sha256 della pagina salvata, campo letto (nome, cognome, ruolo).

## Metodo 2: analisi degli atti

- Fonti: determine, avvisi e documenti di gara già raccolti per il CIG, cioè link PVL e sezione AT «Bandi di gara e
  contratti».
- Estrazione:
  - regex su «RUP», «R.U.P.», «Responsabile Unico del Progetto» e «Responsabile Unico del Procedimento» seguiti da un nome;
  - LLM solo per i casi incerti.
- Prova: citazione testuale, pagina del documento, sha256 del documento.
- Confidenza: alta se c'è una dicitura esplicita con nome completo, media se viene dall'LLM, bassa se è ambigua.
- Limite: per i CIG con problemi PVL spesso l'atto manca o non è accessibile, quindi questo metodo copre meno proprio lì.

## Dati e riconciliazione

- Una riga per (CIG, metodo) con: `cig`, `cycle`, `method` (web/acts), `given_name`, `family_name`, `role`, `source_url`,
  `sha256`, `quote`, `page`, `confidence`, `collected_at`.
- Se i due metodi danno nomi diversi vale la scheda ANAC. La discrepanza si annota (cambio di RUP? atto vecchio?) e il
  caso va a revisione.
- Ordine consigliato: prima gli atti, poi la navigazione web solo per i CIG rimasti scoperti, per ridurre i click.

## Privacy

- Il RUP è un ruolo pubblico, ma accanto a «violazione» diventa un dato delicato.
- In pubblico solo aggregati, oppure nome e iniziale del cognome.
- L'elenco completo resta in `lavoro/` (non pubblico) e serve solo per la notifica all'ente: il RUP si raggiunge tramite
  l'RPCT.

## Prossimo passo

Prototipo con Fabio, una volta indicata la pagina: un ciclo di prova su pochi CIG, misurando copertura per metodo e
tempo per CIG. Va archiviato qui per quando servirà.
