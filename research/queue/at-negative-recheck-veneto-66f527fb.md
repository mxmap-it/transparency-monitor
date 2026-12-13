# at-negative-recheck-veneto-66f527fb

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-veneto-66f527fb.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-veneto-66f527fb.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 90142680272 | Commissario Delegato Emergenza Traffico e Mobilita' Province di Tv e Vi | Altri Enti Locali | `not_found_from_home` |
| 92013700270 | Fondazione Musicale Santa Cecilia | Altri Enti Locali | `not_found_from_home` |
| 93049280253 | Amministrazione Separata Beni Usi Civici Frassene | Altri Enti Locali | `home_unreachable` |
| 92095400286 | Consorzio Obbligatorio per lo Smaltimento Dei Rifiuti Solidi Urbani Bacino Padova 4 | Autorita' di Bacino | `home_unreachable` |
| 00207250259 | Asilo Infantile Scuola Materna | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 00509380267 | Scuola Materna E. De Amicis | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 00545230260 | Opere Pie di Onigo | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 00762420289 | Ipab - Scuola dell'Infanzia Emilia Girardello Ferrari Farinazzo | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 02375100241 | Ipab G. Bisognin Servizi Socio Assistenziali | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 80003690239 | Ipab - Colonie Alpine Veronesi | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 80007990247 | Opera Pia Asili Scuole Materne | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 80012130276 | Fondazione Enzo e Silvio Chiari | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 80012490266 | Ipab Asilo Infantile Monumento Ai Caduti | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 80015070248 | Asilo Infantile Monumento Ai Caduti | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 80018140287 | Fondazione Moscon Gazza | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 82000130292 | Casa del Sorriso di Badia Polesine | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 82001370236 | Casa di Riposo di Legnago | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 82004470280 | Pensionato Pietro e Santa Scarmignan | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 83000470258 | Residenza per Anziani Beata Gaetana Sterni | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 83000730297 | Centro Dei Servizi Sociali Villa Resemini | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 84001950264 | Ipab Ente Morale Asilo Monumento | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 85001950246 | I.P.A.B. Scuola Materna Asilo Infantile | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 90023340277 | Opera Pia Legato Barone Alpi Gaetano | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 92032150283 | Ipab Associazione Volontariato Villaggio Marino Ca' Roman | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 94020070275 | Opere Riunite Buon Pastore | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
