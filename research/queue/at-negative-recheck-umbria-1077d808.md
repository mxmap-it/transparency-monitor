# at-negative-recheck-umbria-1077d808

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 25

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-umbria-1077d808.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-umbria-1077d808.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80002510552 | Collegio Delle Ostetriche della Provincia di Terni | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80006130555 | Ordine degli Avvocati di Terni | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80006410551 | Ordine Periti Industriali di Terni e Provincia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80018200545 | Ordine Dottori Agronomi e Dottori Forestali Provincia di Perugia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80050440553 | Consiglio Provinciale Dei Consulenti del Lavoro di Terni | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 81005090550 | Consiglio dell'Ordine Degli Avvocati di Orvieto | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 91000050558 | Ordine Dei Dottori Agronomi e Dei Dottori Forestali della Provincia di Terni | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 91052050555 | Ordine Dei Dottori Commercialisti e Degli Esperti Contabili di Terni | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 94084650541 | Federazione Regionale Dottori Agronomi e Dottori Forestali Umbria | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 00481650547 | Ente Morale Creusa Brizi Bittoni | Gestori di Pubblici Servizi | `home_unreachable` |
| 00601890718 | DOGRE S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01662910544 | Consorzio Autonoleggiatori Riuniti Soc Coop | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04035100546 | GESENU ENTRATE S.R.L. | Gestori di Pubblici Servizi | `no_home_url` |
| 80002590547 | Istituto Omnicomprensivo Mameli-Magnini | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80011900547 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO PER CIECHI ASSISI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80012220549 | LICEO CLASSICO - ' PROPERZIO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 81002250546 | LICEO CLASSICO - 'PLINIO IL GIOVANE' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 81003230547 | DIREZIONE DIDATTICA - DI VITTORIO/SECONDO CIRC.UMBERT | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 84001860547 | ISTITUTO PROFESSIONALE PER I SERVIZI ALBERGHIERI E RISTORAZIONE - 'G. DE CAROLIS' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91013810543 | Istituto Comprensivo Foligno 3 G. Galilei S. Eraclio Foligno | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92002340542 | ISTRUZIONE SECONDARIA SUPERIORE - RAFFAELE CASIMIRI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92016380542 | Scuola Secondaria di I Grado Mastro Giorgio Nelli | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92023240549 | ISTITUTO COMPRENSIVO GUBBIO 1 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 92023250548 | ISTITUTO COMPRENSIVO GUBBIO 2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93023290542 | ISTITUTO SUPERIORE - I.I.S. TECNICO-PROFESSIONALE SPOLETO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
