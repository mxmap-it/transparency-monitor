# at-negative-recheck-puglia-65bbb5cd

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-puglia-65bbb5cd.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-puglia-65bbb5cd.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80009730732 | Ordine Dei Dottori Agronomi e Dei Dottori Forestali della Provincia di Taranto | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_from_home` |
| 80010020727 | Ordine Dei Dottori Agronomi e Dei Dottori Forestali della Provincia di Bari | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80010430736 | Collegio dei Periti Agrari e dei Periti Agrari Laureati della Provincia di Taranto | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80011580729 | Collegio dei Periti Agrari e dei Periti Agrari Laureati della Provincia di Bari | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80012330736 | Ordine Dei Farmacisti della Provincia di Taranto | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80017590722 | Consiglio Provinciale Ordine Consulenti del Lavoro Bari | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80018340739 | Ordine degli Architetti Pianificatori Paesaggisti e Conservatori della Provincia di Taranto | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `captcha_challenge` |
| 80030060711 | Ordine Degli Avvocati di Foggia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 82001810710 | Collegio Circondariale Dei Geometri e Geometri Laureati di Lucera | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_not_linked` |
| 83001980727 | Consiglio Notarile Distrettuale di Trani | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 90019060731 | Collegio Provinciale Degli Agrotecnici e Degli Agrotecnici Laureati di Taranto | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 90045870723 | Ordine dei Tecnologi Alimentari della Regione Puglia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 90082620726 | Collegio Periti Agrari e Periti Agrari Laureati Provincia Barletta Andria Trani | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 91005710743 | Collegio Provinciale Dei Periti Agrari e Periti Agrari Laureati di Brindisi | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 91045010740 | Ordine Dei Medici Veterinari della Provincia di Brindisi | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92058320729 | Ordine Dei Dottori Commercialisti e Degli Esperti Contabili di Trani | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 93340100721 | Commissione Regionale di Disciplina Puglia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 94015190716 | Ordine dei Dottori in Chimica della Provincia di Foggia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 00134010719 | FERROVIE DEL GARGANO S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01868450717 | Ge.s.a.p. Srl | Gestori di Pubblici Servizi | `no_home_url` |
| 02197220730 | Emmegi S.R.L. | Gestori di Pubblici Servizi | `home_unreachable` |
| 03400910752 | Alba Service S.R.L. | Gestori di Pubblici Servizi | `home_unreachable` |
| 03549560716 | Sant'Agata Servizi Srl | Gestori di Pubblici Servizi | `home_unreachable` |
| 03687790752 | FUTURE SERVICE SRL | Gestori di Pubblici Servizi | `no_home_url` |
| 03738160757 | GLOBAL SERVICE S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
