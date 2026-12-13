# at-negative-recheck-campania-32ab8043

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-campania-32ab8043.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-campania-32ab8043.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80100660614 | Ordine Consulenti del Lavoro | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 90003110641 | Collegio Provinciale Agrotecnici Avellino | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 90018140641 | Collegio Regionale Maestri di Sci Campania | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_not_linked` |
| 90027630632 | Consiglio dell'Ordine Degli Avvocati di Torre Annunziata | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 93033730610 | Ordine dei Medici Veterinari della Provincia di Caserta | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 95008400657 | Ordine degli Architetti Pianificatori Paesaggisti e Conservatori della Provincia di Salerno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 95022500656 | Collegio Provinciale Degli Agrotecnici e Degli Agrotecnici Laureati di Salerno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_not_linked` |
| 95126000637 | Federazione Regionale Degli Ordini Dei Dottori Agronomi e Dei Dottori Forestali della Campania | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 95312420631 | ORDINE DEI BIOLOGI DELLA CAMPANIA E DEL MOLISE | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 00523090645 | Centro di Diagnostica Bio-Chimica di Angela Tucci e C. S.N.C. | Gestori di Pubblici Servizi | `home_unreachable` |
| 02842830651 | GAMMA TRIBUTI SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03460420619 | Appia Servizi Srl | Gestori di Pubblici Servizi | `no_home_url` |
| 03530920655 | Sistema Cilento Scpa | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03743800611 | CONSORZIO ATENA | Gestori di Pubblici Servizi | `no_home_url` |
| 03854550658 | FISCIANO SVILUPPO S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04416310615 | RES Publica S.r.l. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04453331219 | ALILAURO S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04526460615 | aerarium p.a. srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04631821214 | caf fenalca srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04633491214 | Enam Spa | Gestori di Pubblici Servizi | `no_home_url` |
| 04870650654 | GRS SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 05288720658 | Cooperazione e Rinascita Srl | Gestori di Pubblici Servizi | `no_home_url` |
| 05491900634 | SOCIETA' GESTIONE RISCOSSIONE TRIBUTI  | Gestori di Pubblici Servizi | `not_found_from_home` |
| 05634980659 | Fly Network Srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 05716730659 | AZIENDA SPECIALE SAM  | Gestori di Pubblici Servizi | `home_unreachable` |
