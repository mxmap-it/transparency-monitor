# at-negative-recheck-toscana-42e295e7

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-toscana-42e295e7.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-toscana-42e295e7.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80005030517 | Consiglio Provinciale Consulenti del Lavoro di Arezzo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80005930484 | Consiglio Notarile di Firenze | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80007190517 | Ordine Dottori Agronomi e Dottori Forestali della Provincia di Arezzo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80009780513 | Consiglio Notarile di Arezzo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80011750470 | Ordine Consulenti del Lavoro Provincia Pistoia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80021510484 | ORDINE DEI PERITI INDUSTRIALI E DEI PERITI INDUSTRIALI LAUREATI DELLA PROVINCIA DI FIRENZE | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80056830534 | Ordine Provinciale Consulenti del Lavoro di Grosseto | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 82003660451 | Ordine Consulenti del Lavoro Consiglio Provinciale di Massa Carrara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 90007980478 | Ordine Provinciale dei Medici Veterinari di Pistoia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 91030150451 | Ordine Dottori Commercialisti Esperti Contabili di Massa Carrara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92001420527 | ORDINE DEGLI ARCHITETTI DELLA PROVINCIA DI SIENA | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92004860539 | Collegio dei Periti Industriali e dei Periti Industriali Laureati della Provincia di Grosseto | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92011170484 | Collegio Interprovinciale Degli Agrotecnici e Degli Agrotecnici Laureati di Firenze e Prato | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92012100530 | Ordine Dei Medici Veterinari della Provincia di Grosseto | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `captcha_challenge` |
| 92025170488 | Ordine degli Ingegneri della Provincia di Prato | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92048230525 | Ordine Dei Dottori Commercialisti e Degli Esperti Contabili di Siena | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92056740464 | Collegio Interprovinciale dei Periti Agrari e dei Periti Agrari Laureati di Lucca, Pisa, Pistoia, Livorno e Massa Carrara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92057130517 | Ordine Dei Dottori Commercialisti e Degli Esperti Contabili di Arezzo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92060730535 | Ordine Dei Dottori Commercialisti e Degli Esperti Contabili di Grosseto | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92096630493 | Ordine Dei Dottori Commercialisti e Degli Esperti Contabili di Livorno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 93064080505 | Ordine Dei Dottori Commercialisti e Degli Esperti Contabili di Pisa | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 94019410482 | Federazione Regionale Toscana Degli Ordini Provinciali Dottori Agronomi e Dottori Forestali | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 94145420488 | Co.Re.Di. Commissione Amministrativa Regionale di Disciplina per La Circoscrizione Territoriale della Toscana | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 94152840487 | Ordine Dei Dottori Commercialisti e Degli Esperti Contabili di Firenze | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 00382060507 | Azienda Pubblica di Servizi alla Persona Centro Residenziale Matteo Remaggi | Gestori di Pubblici Servizi | `not_found_from_home` |
