# at-negative-recheck-marche-000966de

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-marche-000966de.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-marche-000966de.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 01754300448 | SOCIETA' DISTRIBUZIONE GAS E SERVIZI MONTE URANO S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01765610447 | ASCOLI SERVIZI COMUNALI SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01873180440 | PICENO PROMOZIONE AZIENDA / SPECIALE CCIAA AP | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02142980412 | UNIONE ROVERESCA DEI COMUNI DI BARCHI ORCIANO DI PESARO PIAGGE SAN GIORGIO DI PESARO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02187100447 | MOBILITY SERVICE SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02266480421 | I.R.MA IMMOBILIARE REGIONE MARCHE SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02352630418 | BARCHI ENERGIA E FUTURO SRL | Enti fuori IndicePA (indicepa-expand) | `found_not_linked` |
| 02392290413 | SAN GIORGIO INNOVAZIONE ENERGIA E TERRITORIO S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02088540444 | Ordine delle Professioni Infermieristiche di Fermo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_not_linked` |
| 80004670438 | Consiglio Notarile Dei Distretti Riuniti di Macerata e Camerino | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80007190442 | Ordine Dei Dottori Agronomi e Dottori Forestali di Ascoli Piceno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80009800436 | Collegio Provinciale Dei Periti Agrari e Dei Periti Agrari Laureati della Provincia di Macerata | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80010780445 | Ordine Interprovinciale Dei Medici Veterinari Ascoli Piceno e Fermo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80011050426 | Collegio dei Geometri e dei Geometri Laureati della Provincia di Ancona | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_from_home` |
| 80011140433 | Collegio Provinciale dei Geometri e dei Geometri Laureati di Macerata | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80032570410 | Collegio Provinciale Ordine dei Consulenti del Lavoro di Pesaro - Urbino | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92022910415 | Collegio dei Periti Industriali e dei Periti Industriali Laureati della Provincia di Pesaro e Urbino | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92031040444 | Ordine Interprovinciale Professione Ostetrica Ascoli Piceno e Fermo  | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92040340413 | Ordine Dei Dottori Commercialisti Ed Esperti Contabili di Pesaro e Urbino | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_from_home` |
| 92045280440 | Ordine dei Dottori Commercialisti e degli Esperti Contabili di Ascoli Piceno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 93007010437 | Ordine Architetti Pianificatori Paesaggisti e Conservatori della Prov. di Macerata | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 93055860436 | Ordine dei Dottori Commercialisti e degli Esperti Contabili di Macerata e Camerino | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 93115120425 | Ordine Dei Dottori Commercialisti e Degli Esperti Contabili di Ancona | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 00944290444 | Consorzio Smaltimento Rifiuti | Gestori di Pubblici Servizi | `no_home_url` |
| 01412920439 | Andreani Tributi srl | Gestori di Pubblici Servizi | `not_found_from_home` |
