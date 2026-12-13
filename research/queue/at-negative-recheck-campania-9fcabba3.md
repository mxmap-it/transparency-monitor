# at-negative-recheck-campania-9fcabba3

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-campania-9fcabba3.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-campania-9fcabba3.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80101920637 | ISTITUTO SECONDARIO DI I GRADO - GUARANO MELITO DI NAPOLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80103890630 | ISTITUTO COMPRENSIVO CASORIA 3 CARDUCCI - KING | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80160310639 | ISTITUTO COMPRENSIVO - VOLLA - I.C. V. DE SICA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 81000690610 | DIREZIONE DIDATTICA - D. D. 'MILANI' - VILLA LITERNO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81000930610 | DIREZIONE DIDATTICA - D. D. AVERSA SECONDO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81001090612 | ISTITUTO SUPERIORE ALESSANDRO VOLTA AVERSA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 81001650654 | ISTITUTO COMPRENSIVO - IST.COMPR. OGLIASTRO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81002140622 | ISTITUTO COMPRENSIVO - I.C. 'A. DE BLASIO' GUARDIA S. | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81002250629 | ISTITUTO COMPRENSIVO - IC 'S.G. BOSCO' S.SALVATORE T. | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82000980613 | ISTITUTO COMPRENSIVO - I.A.C. GIOIA SANNITICA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82001030616 | ISTITUTO PROFESSIONALE PER I SERVIZI ALBERGHIERI E RISTORAZIONE - 'E.V. CAPPELLO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82001950656 | LICEO SCIENTIFICO - ENRICO MEDI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82002150652 | ISTITUTO SUPERIORE - PARMENIDE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82007810631 | DIREZIONE DIDATTICA - C.MARE DI STABIA 3 S. MARCO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82008130633 | DIREZIONE DIDATTICA - POGGIOMARINO 2 - TORTORELLE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82008240630 | ISTITUTO SECONDARIO DI I GRADO - BONITO-COSENZA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 82008260638 | ISTITUTO COMPRENSIVO - C.MARE DI STABIA I.C. DI CAPUA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `captcha_challenge` |
| 82008530634 | DIREZIONE DIDATTICA - TORRE ANN.TA 2 - G. SIANI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82008750638 | ISTRUZIONE SECONDARIA SUPERIORE - I.S.IS. GRAZIANI DI TORRE ANN. | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82008970632 | DIREZIONE DIDATTICA - CIRCOLO DIDATTICO A. DE CURTIS | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82010050639 | ISTITUTO COMPRENSIVO - CAPRI - I.C. NIEVO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82011670633 | ISTITUTO COMPRENSIVO - POMPEI IC MATTEO DELLA CORTE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82013140635 | ISTITUTO COMPRENSIVO - I.C. CASOLA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `captcha_challenge` |
| 83000520615 | CONVITTO NAZIONALE - A. NIFO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 83001000617 | ISTRUZIONE SECONDARIA SUPERIORE - TADDEO DA SESSA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
