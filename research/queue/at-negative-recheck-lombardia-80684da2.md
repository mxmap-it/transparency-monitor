# at-negative-recheck-lombardia-80684da2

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lombardia-80684da2.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lombardia-80684da2.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 97786530150 | Ordine della professione di ostetrica/o interprovinciale di Bergamo, Cremona, Como, Lecco, Lodi, Milano, Monza Brianza e Sondrio | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 00578620189 | STUDIO RADIOLOGICO PAVESE S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 00959330168 | Trasporti Bergamo Sud Ovest S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01515320180 | Consorzio di Bioingegneria e Informatica Medica | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01879020517 | Aruba Posta Elettronica Certificata S.P.A. in sigla "Aruba PEC S.P.A." | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01927790186 | Line Servizi per La Mobilita Spa | Gestori di Pubblici Servizi | `home_unreachable` |
| 02133120150 | Università Cattolica del Sacro Cuore | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02237090028 | Servizi Intercomunali Ecologici s.r.l. | Gestori di Pubblici Servizi | `home_unreachable` |
| 02371210135 | Pragma Spa | Gestori di Pubblici Servizi | `home_unreachable` |
| 02372600128 | STUDIO RADIOLOGICO DIAGNOSTICA PER IMMAGINI SRL  | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02414630182 | Fondazione ITS Academy JOBSFACTORY - Lombardia | Gestori di Pubblici Servizi | `home_unreachable` |
| 02520050309 | Fintel Engineering S.R.L. | Gestori di Pubblici Servizi | `home_unreachable` |
| 02575140203 | Azienda Servizi alla Persona del Territorio Suzzarese - Socialis - | Gestori di Pubblici Servizi | `found_not_linked` |
| 02640870966 | AZIENDA SPECIALE SOLARO MULTISERVIZI  | Gestori di Pubblici Servizi | `found_from_home` |
| 02649900129 | TERMOIDRAULICA PONTI SAS | Gestori di Pubblici Servizi | `no_home_url` |
| 02780480964 | Intesi Group S.p.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03002730160 | Casirate Gas 2 Srl | Gestori di Pubblici Servizi | `home_unreachable` |
| 03300640160 | Serio Servizi Ambientali Srl | Gestori di Pubblici Servizi | `home_unreachable` |
| 03988240960 | Brianzacque Srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04142440728 | San Marco S.p.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04844890584 | NUOVA ACCADEMIA SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 05073720962 | Pegaso Soa Spa | Gestori di Pubblici Servizi | `no_home_url` |
| 06139880964 | Gmb Srl Societa' di Servizi del Collegio Geometri della Provincia di Monza e della Brianza | Gestori di Pubblici Servizi | `no_home_url` |
| 06241760963 | Giochi24 S.r.l. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 06369180150 | FEDERAZIONE ITALIANA MOTONAUTICA | Gestori di Pubblici Servizi | `not_found_from_home` |
