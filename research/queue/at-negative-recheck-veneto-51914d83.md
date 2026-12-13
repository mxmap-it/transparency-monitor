# at-negative-recheck-veneto-51914d83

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-veneto-51914d83.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-veneto-51914d83.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80004130292 | Ordine delle Professioni Infermieristiche di Rovigo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80004750297 | Collegio Provinciale Geometri e Geometri Laureati di Rovigo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80006340253 | Ordine Degli Avvocati di Belluno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80007700257 | Ordine Dei Dottori Agronomi e Dei Dottori Forestali della Provincia di Belluno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80009090293 | Consiglio Notarile Distrettuale di Rovigo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80020070241 | Ordine Provinciale Consulenti del Lavoro di Vicenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80020400232 | Ordine Dei Dottori Commercialisti e Degli Esperti Contabili di Verona | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80024160287 | Consiglio Provinciale Ordine Consulenti del Lavoro di Padova | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80037230283 | Collegio Dei Periti Agrari e Dei Periti Agrari Laureati della Provincia di Padova | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_from_home` |
| 82010180261 | Collegio Dei Periti Agrari e Periti Agrari Laureati della Provincia di Treviso | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 92004000243 | Collegio Provinciale Agrotecnici e Agrotecnici Laureati di Vicenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 93011140253 | Collegio Provinciale Degli Agrotecnici e Degli Agrotecnici Laureati di Belluno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 00065030256 | Passuello Fratelli S.r.l. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 00233500230 | Seminario Vescovile di Verona | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01825900234 | Covigas S.R.L. | Gestori di Pubblici Servizi | `no_home_url` |
| 02790030239 | 12.12.12 RIPARTENZE PERSONE IN MOVIMENTO S.R.L | Gestori di Pubblici Servizi | `no_home_url` |
| 02859640241 | esna soa s.p.a. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03030490274 | Rochdale Società cooperativa sociale | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03043550247 | Alto Vicentino Servizi Spa | Gestori di Pubblici Servizi | `home_unreachable` |
| 03443420231 | GLOBAL POWER S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03627040276 | Caorle Patrimonio Srl | Gestori di Pubblici Servizi | `found_from_home` |
| 03730020272 | San Michele Patrimonio e Servizi Srl | Gestori di Pubblici Servizi | `home_unreachable` |
| 03770230286 | Esu Gestioni e Servizi Srl | Gestori di Pubblici Servizi | `no_home_url` |
| 04032290233 | GLOBAL POWER PLUS S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04225880279 | MIT SERVIZI SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
