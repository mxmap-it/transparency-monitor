# at-negative-recheck-emilia-romagna-7ff696b0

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-emilia-romagna-7ff696b0.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-emilia-romagna-7ff696b0.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80013630332 | Collegio dei Periti Agrari e dei Periti Agrari Laureati della Provincia di Piacenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80013910403 | Ordine Dei Dottori Agronomi e Dei Dottori Forestali Delle Province di Forli'-Cesena e Rimini | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80019640335 | Ordine Dei Dottori Agronomi e Dottori Forestali della Provincia di Piacenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80033130354 | Ordine Dei Dottori Agronomi e Dottori Forestali di Reggio Emilia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80039170370 | Ordine dei Giornalisti della Regione Emilia Romagna | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80064010376 | Ordine dei Periti Industriali della Provincia di Bologna | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80150810374 | Ordine Dei Dottori Agronomi e Forestali della Provincia di Bologna | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 91019530350 | Collegio Provinciale Degli Agrotecnici e Degli Agrotecnici Laureati Di Reggio Emilia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 91021630339 | Collegio Degli Agrotecnici e Degli Agrotecnici Laureati di Piacenza e Parma | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 91030780406 | Ordine dei Medici Veterinari della Provincia di Rimini | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 91196040355 | ORDINE DELLA PROFESSIONE SANITARIA DI FISIOTERAPISTA DI MODENA E REGGIO EMILIA | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 92009500403 | Collegio Interprovinciale Degli Agrotecnici e Degli Agrotecnici Laureati di Forli' Cesena e Rimini | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92017840379 | Collegio Provinciale degli Agrotecnici e degli agrotecnici Laureati di Bologna | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92045030373 | Federazione Regionale Degli Ordini Dei Dottori Agronomi e Dei Dottori Forestali dell'Emilia-romagna | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92093960406 | Collegio Dei Periti Agrari e Dei Periti Agrari Laureati della Romagna | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 93018740386 | Ordine dei Dottori Agronomi e dei Dottori Forestali della Provincia di Ferrara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 00112500335 | AZIENDA CASA EMILIA ROMAGNA DELLA PROVINCIA DI PIACENZA | Gestori di Pubblici Servizi | `found_from_home` |
| 00848600334 | Soc.Coop.Soc. Casa del Fanciullo | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01383290390 | Terre Naldi S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01591110356 | Iren Ambiente s.p.a | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01813730387 | A Tutta Rete S.R.L. | Gestori di Pubblici Servizi | `home_unreachable` |
| 01832340382 | FONDAZIONE ITS TEC TERRITORIO ENERGIA COSTRUIRE | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01887790341 | Montagna 2000 Spa | Gestori di Pubblici Servizi | `home_unreachable` |
| 02241250394 | Sorit Societa' Servizi e Riscossioni Italia Spa | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02252620402 | CONSORZIO CFA SOCIETA' COOPERATIVA SOCIALE | Gestori di Pubblici Servizi | `not_found_from_home` |
