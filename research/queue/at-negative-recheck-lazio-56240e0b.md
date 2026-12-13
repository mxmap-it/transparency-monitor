# at-negative-recheck-lazio-56240e0b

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-56240e0b.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-56240e0b.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 90000420605 | SOCIETA' AMBIENTE FROSINONE S.P.A. (COSTITUITA EX ART. 113 D. LGS. 267/2000) | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 97645290582 | COMMISSARIO STRAORDINARIO DEL GOVERNO - ROMA CAPITALE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 97814710584 | MINISTERO DEI BENI CULTURALI E DEL TURISMO- DIREZIONE GENERALE PER LE POLITICHE DEL TURISMO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80001880592 | Collegio Provinciale Geometri e Geometri Laureati di Latina | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80007420609 | Consiglio Notarile Distrettuale di Frosinone | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80011090562 | Ordine Dei Consulenti del Lavoro della Provincia di Viterbo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_not_linked` |
| 80011450600 | Ordine Degli Avvocati di Frosinone | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80013650595 | Consiglio Notarile di Latina | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80018710576 | Ordine Provinciale Consulenti del Lavoro di Rieti | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80029890565 | Ordine Dottori Agronomi e Dottori Forestali della Provincia di Viterbo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80033490584 | Collegio Provinciale dei Geometri e Geometri Laureati di Roma | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80195790581 | Ordine Dei Medici Veterinari della Provincia di Roma | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80230130587 | Ordine degli Avvocati di Roma | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 87006890583 | Ordine Degli Avvocati di Velletri | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `captcha_challenge` |
| 90008550569 | Collegio dei Periti Agrari e dei Periti Agrari Laureati di Rieti Latina e Viterbo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_from_home` |
| 90067860560 | Ordine della Professione Ostetrica Provincia di Viterbo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 91098240590 | Ordine dei Dottori Commercialisti e degli Esperti Contabili di Latina | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92002940606 | Collegio Provinciale Periti Agrari e Periti Agrari Laureati | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92003160600 | Ordine Dottori Agronomi e Dottori Forestali di Frosinone | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 96331660587 | Collegio Maestri di Sci del Lazio | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 97004100588 | Consiglio Nazionale Attuari | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 97093800585 | Federazione Regionale Degli Ordini di Dottori Agronomi e Dottori Forestali del Lazio | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 97131960581 | Consiglio Nazionale dell'Ordine Degli Assistenti Sociali | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 00448590588 | Fondazione Teatro dell'Opera di Roma | Fondazioni Lirico, Sinfoniche | `found_not_linked` |
| 00187950613 | GE.TE.T. SPA | Gestori di Pubblici Servizi | `not_found_from_home` |
