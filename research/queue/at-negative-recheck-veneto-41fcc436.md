# at-negative-recheck-veneto-41fcc436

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-veneto-41fcc436.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-veneto-41fcc436.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 04252610284 | A.S.P. S.R.L. Anguillara Servizi e Patrimonio | Gestori di Pubblici Servizi | `home_unreachable` |
| 04327550275 | ITS MARCO POLO - FONDAZIONE PER LA MOBILITA' SOSTENIBILE NEL SISTEMA PORTUALE E AEROPORTUALE | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04381390238 | ECONOMICS LIVING LAB | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04613260241 | Domodossola parking srl | Gestori di Pubblici Servizi | `home_unreachable` |
| 04845460239 | ARYA S.R.L. | Gestori di Pubblici Servizi | `home_unreachable` |
| 06070650582 | Sistemi Territoriali S.P.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 90000900242 | Protezione Civile Montecchio Maggiore ODV | Gestori di Pubblici Servizi | `not_found_from_home` |
| 91035160265 | FONDAZIONE ISTITUTO TECNICO SUPERIORE "NUOVE TECNOLOGIE PER IL MADE IN ITALY" COMPARTO AGROALIMENTARE E VITIVINICOLO | Gestori di Pubblici Servizi | `not_found_from_home` |
| 92045150288 | Ceav Onlus Cancro e Assistenza Volontaria | Gestori di Pubblici Servizi | `home_unreachable` |
| 00435870274 | ISTITUTO SUPERIORE - ANTONIO  PACINOTTI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80003140250 | ISTITUTO MAGISTRALE - IM GIUSTINA RENIER | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80015210240 | ISTITUTO COMPRENSIVO - IC VICENZA 2 - VIA PIOVENE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80015930243 | ISTITUTO TECNICO AGRARIO - ITA 'ALBERTO TRENTIN' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80016010243 | ISTITUTO COMPRENSIVO - IC VICENZA 5 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80016190243 | ISTITUTO COMPRENSIVO - IC LONIGO 'RIDOLFI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80017780232 | "LICEO ARTISTICO NANI-BOCCIONI" di Verona | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80026500233 | Istituto Comprensivo Statale di Sona | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 81000460246 | ISTITUTO TECNICO INDUSTRIALE - ITI 'GALILEO GALILEI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 81002250264 | LICEO CLASSICO - LC/LS GIORGIONE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 81004350286 | Istituto Tecnico Statale G. Girardi | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82001890233 | Istituto Comprensivo di Sanguinetto e Casaleone | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82005200272 | ISTITUTO TECNICO INDUSTRIALE - CARLO ZUCCANTE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82005420250 | LICEO SCIENTIFICO - GIORGIO DAL PIAZ | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82007980277 | ISTITUTO COMPRENSIVO - ANTONIO GRAMSCI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82009090281 | ISTITUTO COMPRENSIVO DI BORGO VENETO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
