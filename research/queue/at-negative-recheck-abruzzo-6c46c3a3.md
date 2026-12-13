# at-negative-recheck-abruzzo-6c46c3a3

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-abruzzo-6c46c3a3.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-abruzzo-6c46c3a3.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 91090880682 | Nuova Scuola Comunale di Musica | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `home_unreachable` |
| 00724810676 | CIRSU SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00884890674 | MONTAGNE TERAMANE E AMBIENTE S.P.A.  (ABBREVIATA "MO.TE.AMBIENTE S.P.A.") | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01560580662 | ABRUZZO ENGINEERING SOCIETA' CONSORTILE PER AZIONI IN LIQUIDAZIONE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01587020668 | ITALICA ENERGIA SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01595440684 | AMBITO TERRITORIALE OTTIMALE N.4 DEL PESCARESE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01762890661 | AZIENDA PER LO SVILUPPO DEL TERRITORIO S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01842400663 | COMUNITA'MONTANA MONTAGNA MARSICANA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01952200663 | SEGEN HOLDING S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02147910695 | FB SERVIZI S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 90019350694 | UNIONE DEI COMUNI "CITTA' DELLA FRENTANIA E COSTA DEI TRABOCCHI " | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 91072120685 | ISTITUZIONE PER I SERVIZI SOCIALI DELL'AMBITO VESTINA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80003130665 | Consiglio Notarile L'Aquila | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80003970664 | Ordine Delle Ostetriche della Provincia di L'Aquila | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80004090660 | Collegio Dei Periti Industriali e Dei Periti Industriali Laureati della Provincia di L' Aquila | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80005830692 | Ordine Dei Consulenti del Lavoro Consiglio Provinciale di Chieti | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80007960661 | Consiglio Provinciale Dei Consulenti del Lavoro L'Aquila | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80007960679 | Ordine dei Medici Veterinari della Provincia di Teramo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80008950679 | Consiglio Notarile di Teramo e Pescara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80012530665 | Ordine Dottori Agronomi e Dottori Forestali Prov. Aquila | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80012870681 | Ordine della professione di Ostetrica della Provincia di Pescara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 90013700696 | Consiglio Notarile Dei Distretti Riuniti di Chieti Lanciano e Vasto | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 90032500663 | Ordine dei Dottori Commercialisti e degli Esperti Contabili di Avezzano | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 91001530699 | Collegio Provinciale Degli Agrotecnici e Degli Agrotecnici Laureati di Chieti | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 91012180682 | Albo Professionale Agrotecnici Collegio di Pescara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
