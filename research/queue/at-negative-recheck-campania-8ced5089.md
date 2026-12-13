# at-negative-recheck-campania-8ced5089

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-campania-8ced5089.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-campania-8ced5089.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 95329260632 | NA55 IC PISCICELLI-MAIURI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 95329300636 | LICEO UMBERTO BOCCIONI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `captcha_challenge` |
| 95361700636 | IC 39 LEOPARDI DORIA MINNITI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 95361720634 | I.C. DI GIACOMO GRAMSCI IMPASTATO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 96003630652 | ISTITUTO COMPRENSIVO - IST.COMPR. RAVELLO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 96013670631 | DIREZIONE DIDATTICA - QUARTO 2 CASELANNO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 96029330634 | ISTITUTO COMPRENSIVO - POZZUOLI I.C. 6 QUASIMODO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 96031210634 | Istituto Comprensivo di Quarto Don Lorenzo Milani | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 98000100655 | ISTITUTO SUPERIORE - 'E.FERMI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92053140643 | Ente Parco Regionale del Partenio | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `home_unreachable` |
| 93140430617 | Comitato di Gestione Provvisoria Parco Nazionale del Matese | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `home_unreachable` |
| 05025651216 | Afragolanet S.R.L. Unipersonale | Societa' in Conto Economico Consolidato | `home_unreachable` |
| 00277940631 | SOCIETA' NOLANA PER IMPRESE ELETTRICHE - S.N.I.E. S.P.A. | Stazioni Appaltanti | `not_found_from_home` |
| 01346480625 | Centro Regionale Information Communication Technology | Stazioni Appaltanti | `not_found_from_home` |
| 01513210581 | Tangenziale di Napoli S.p.A. | Stazioni Appaltanti | `not_found_from_home` |
| 01846550638 | IPE - Istituto per ricerche e attività educative | Stazioni Appaltanti | `not_found_from_home` |
| 03139570646 | Cooperativa Sociale learning Academy Amirante | Stazioni Appaltanti | `not_found_from_home` |
| 04139080610 | Centro Studi Eos srl | Stazioni Appaltanti | `no_home_url` |
| 05365180966 | Società Immobiliare Belvedere s.r.l. | Stazioni Appaltanti | `no_home_url` |
| 05392260633 | I.M.M. SRL ISTITUTO MARIA MONTESSORI IMPRESA SOCIALE | Stazioni Appaltanti | `not_found_from_home` |
| 07749561218 | CONSORZIO PUA SARNELLA | Stazioni Appaltanti | `no_home_url` |
| 08623831214 | L'Oasi SRL | Stazioni Appaltanti | `home_unreachable` |
| 08623851212 | Oasi srl | Stazioni Appaltanti | `not_found_from_home` |
| 09328461216 | Training & Job cooperativa arl | Stazioni Appaltanti | `not_found_from_home` |
| 80012150639 | PROVINCIA DI NAPOLI DELL ORDINE DEI SERVI DI MARIA | Stazioni Appaltanti | `no_home_url` |
