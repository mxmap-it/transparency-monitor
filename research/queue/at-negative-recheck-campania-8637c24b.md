# at-negative-recheck-campania-8637c24b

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-campania-8637c24b.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-campania-8637c24b.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 04532180652 | MONTECORVINO PUGLIANO MULTISERVIZI E SPORT S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 04709971214 | ARPAC MULTISERVIZI SOCIETA' A RESPONSABILITA' LIMITATA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80001270620 | UFFICIO SCOLASTICO REGIONALE AMBITO TERRITORIALE BENEVENTO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80005370616 | CONSORZIO PER L'AREA DI SVILUPPO INDUSTRIALE DELLA PROVINCIA DI CASERTA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 80048260634 | CENTRO PER LA PROMOZIONE E LO SVILUPPO TECNOLOGICO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 84003460650 | AMMINISTRAZIONE BENI DEMANIALI ACQUAVELLA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 90018450651 | UNIONE DEI COMUNI VALLE DELL'ALENTO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 92010610621 | AZIENDA MOBILITA' TRASPORTI SANNIO AMTS | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 95005650635 | EUROSPORTELLO SERVIZI INFORMATIVI PER LE IMPRESE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 80000910622 | Collegio Delle Ostetriche di Benevento | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80003610625 | Collegio Periti Industriali di Benevento | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80008410625 | Collegio Dei Periti Agrari e Dei Periti Agrari Laureati della Provincia di Benevento | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80008950646 | Collegio dei Periti Agrari e dei Periti Agrari Laureati di Avellino | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80014240644 | Consiglio Notarile Avellino | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80018580631 | Ordine Degli Architetti, Pianificatori, Paesaggisti e Conservatori di Napoli e Provincia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80019870650 | Ordine dei Consulenti del Lavoro della Provincia di Salerno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80020960656 | Ordine dei Medici Veterinari della Provincia di Salerno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80022290656 | Collegio dei Periti Agrari e dei Periti Agrari Laureati della Provincia di Salerno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80024900633 | Collegio Periti Agrari e Periti Agrari Laureati della Provincia di Napoli | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80027440652 | Consiglio Notarile di Salerno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80028330654 | Ordine TSRM e PSTRP di Salerno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80031390653 | Consiglio Ordine Avvocati Salerno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80033400633 | Collegio Geometri e Geometri Laureati della Provincia di Napoli | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80039740636 | Ordine Dei Medici Veterinari della Provincia di Napoli | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80042290652 | Ordine Dei Dottori Agronomi e Dei Dottori Forestali della Provincia di Salerno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
