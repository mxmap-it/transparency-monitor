# at-negative-recheck-emilia-romagna-37853374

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-emilia-romagna-37853374.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-emilia-romagna-37853374.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 03001490360 | MARANELLO PATRIMONIO SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03013751205 | GEOSIDE S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03024470365 | SERRAMAZZONI PATRIMONIO SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03077890360 | CAMBIAMO S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03279090363 | UNIONE DI COMUNI MONTANI VALLI DOLO, DRAGONE E SECCHIA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80002130344 | A.S.P. BASSA EST SAN MAURO ABATE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 80008820385 | MIUR UFFICIO VI AMBITOTERRITORIALE PROVINCIA FERRARA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 80026270357 | AEROPORTO DI REGGIO EMILIA SPA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 81005690409 | CONSORZI STRADALI RIUNITI | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 91089180359 | UNIONE DEI COMUNI ALTO APPENNINO REGGIANO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 91323640374 | UNIONE GRANAGLIONE-PORRETTA TERME | Enti fuori IndicePA (indicepa-expand) | `captcha_challenge` |
| 97171640580 | FONDAZIONE FEDERICO ZERI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80004420396 | Ordine Provinciale Consulenti del Lavoro Ravenna | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80005370343 | Ordine Dei Farmacisti della Provincia di Parma | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80005580404 | Consiglio Notarile Dei Distretti Riuniti di Forli' e Rimini | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80005940384 | Consiglio Notarile di Ferrara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80006730388 | Ordine della Professione di Ostetrica della Provincia di Ferrara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80007400387 | Ordine dei Periti Industriali e dei Periti Industriali Laureati della Provincia di Ferrara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80007910369 | Ordine Dei Consulenti del Lavoro di Modena | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80008550347 | Collegio Dei Periti Industriali e Dei Periti Industriali Laureati della Provincia di Parma | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80008870349 | Ordine degli Ingegneri della Provincia di Parma | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80009990336 | Ordine Consulenti del Lavoro Consiglio Provinciale di Piacenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80010050351 | Ordine dei Medici Veterinari della Provincia di Reggio Emilia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80010370361 | Ordine dei Periti Industriali della provincia di Modena | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80010690362 | Ordine dei Dottori Agronomi e Dottori Forestali di Modena | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
