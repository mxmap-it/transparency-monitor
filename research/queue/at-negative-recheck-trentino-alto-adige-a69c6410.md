# at-negative-recheck-trentino-alto-adige-a69c6410

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 14

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-trentino-alto-adige-a69c6410.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-trentino-alto-adige-a69c6410.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80024320212 | Grundschulsprengel Auer | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82006390213 | Schulsprengel Prad Am Stilfserjoch | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94077040213 | Istituto Comprensivo di Appiano | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94077140211 | Schulsprengel Tschoegglberg | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 96001610227 | Conservatorio di musica Francesco Antonio Bonporti | Istituzioni per l'Alta Formazione Artistica, Musicale e Coreutica - AFAM | `found_from_home` |
| 02345730226 | Autostrada Campogalliano Sassuolo S.P.A | Societa' in Conto Economico Consolidato | `not_found_from_home` |
| 01920730221 | B.E.L. COREDO SPA | Stazioni Appaltanti | `home_unreachable` |
| 02331030227 | LEDRO ENERGIA SRL | Stazioni Appaltanti | `not_found_from_home` |
| 02638450227 | TRENTINO LUNCH S.R.L. | Stazioni Appaltanti | `not_found_from_home` |
| 03043430218 | MO.RE S.r.l. | Stazioni Appaltanti | `no_home_url` |
| 80000150211 | CONSORZIO DI BONIFICA FOCE ISARCO-MONTE | Stazioni Appaltanti | `found_not_linked` |
| 80010330217 | Consorzio di bonifica Monte-Salorno | Stazioni Appaltanti | `not_found_from_home` |
| 94150250218 | Consorzio di miglioramento fondiario di 2 grado Caldaro sulla strada del vino | Stazioni Appaltanti | `not_found_from_home` |
| 03216400212 | Multiservizi Vipiteno Srl. | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
