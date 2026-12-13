# at-negative-recheck-emilia-romagna-221847d8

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-emilia-romagna-221847d8.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-emilia-romagna-221847d8.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 81007940406 | DIREZIONE DIDATTICA - CD CESENA 3 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82002550364 | ISTRUZIONE SECONDARIA SUPERIORE - GIUSEPPE LUOSI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 83000140364 | ISTRUZIONE SECONDARIA SUPERIORE - G. A. CAVAZZI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90001050351 | ISTRUZIONE SECONDARIA SUPERIORE - IS BERTRAND RUSSELL | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90003100394 | ISTITUTO PROFESSIONALE PER I SERVIZI ALBERGHIERI E RISTORAZIONE - P.ARTUSI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90009340333 | ISTITUTO COMPRENSIVO - IC U. AMALDI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90009640336 | ISTITUTO COMPRENSIVO - IC FIORENZUOLA D'ARDA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90041170409 | ISTITUTO COMPRENSIVO - IC LONGIANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90041220402 | ISTITUTO COMPRENSIVO - IC BAGNO DI ROMAGNA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91066040337 | ISTITUTO COMPRENSIVO - IC E. CARELLA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91109850338 | Centro Provinciale Istruzione Adulti | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91135890332 | ISTITUTO COMPRENSIVO 1 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 91135930336 | ISTITUTO COMPRENSIVO 2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91135940335 | Istituto Comprensivo 3 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91136840401 | ISTITUTO COMPRENSIVO - IC IGEA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91180540352 | Istituto di Istruzione Superiore Angelo Secchi | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91201430377 | ISTITUTO COMPRENSIVO - I.C. N.13 VIA TOSCANA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92080700393 | Istituto Comprensivo I.C. Ricci - Muratori | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92089450404 | Istituto Comprensivo N. 9 Forli | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92104610404 | IC VALLE DEL BIDENTE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 93036670367 | Istituto Comprensivo Sassuolo I Centro Est | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93076250385 | ISTRUZIONE SECONDARIA SUPERIORE - IST. ISTRUZ. SUP. 'G.B.ALEOTTI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93076260384 | ISTITUTO TECNICO ECONOMICO "VITTORIO BACHELET" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93082990388 | I.I.S. N. Copernico - A. Carpeggiani | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94177180364 | Istituto Comprensivo 3 Modena | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
