# at-negative-recheck-emilia-romagna-2b347c44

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-emilia-romagna-2b347c44.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-emilia-romagna-2b347c44.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 90054380374 | Consorzio Via Case Nuove e Via Buonasera | Altri Enti Locali | `no_home_url` |
| 91040870346 | Consorzio Strada Vicinale Monticello Selga | Altri Enti Locali | `no_home_url` |
| 01555270337 | Asp Citta' di Piacenza | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80009050347 | A.S.P. Rodolfo Tanzi | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 81000570333 | Casa Protetta Vassalli Remondini | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 82005290406 | Asilo D'Infanzia Maria Ceccarini Riccione | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 82006950404 | Opera Pia Beato Amato Ronconi-Ipab | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 90002170349 | Pio Istituto Manara | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 91446900374 | SOGGETTO RESPONSABILE OCDPC 1123-24 OCDPC 1120-24 OCDPC 1087-24 OCDPC 872-22 ZONA EMILIA ROMAGNA | Commissari Straordinari Governativi | `no_home_url` |
| 91453710377 | SOGGETTO RESPONSABILE OCDPC 1120-24 OCDPC 1087-24 OCDPC 940-22 ZONA EMILIA ROMAGNA | Commissari Straordinari Governativi | `no_home_url` |
| 91456430379 | SOGGETTO RESPONSABILE OCDPC 1149-25 OCDPC 1120-24 OCDPC 1087-24 OCDPC 966-23 ZONA EMILIA-ROMAGNA | Commissari Straordinari Governativi | `no_home_url` |
| 91468270375 | SOGGETTO RESPONSABILE OCDPC 1216-26 OCDPC 1120-24 OCDPC 1100 E 1109-2024 ZONA EMILIA ROMAGNA | Commissari Straordinari Governativi | `no_home_url` |
| 91475000377 | SUB-COMMISSARIO DL 61-23 ART 20 QUINQUIES COMMA 4 BIS ZONA EMILIA-ROMAGNA | Commissari Straordinari Governativi | `no_home_url` |
| 00124590332 | Azienda Consortile Servizi Val D'Arda | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00217050418 | Comune di Pennabilli | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00231170333 | Comune di Ottone | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00231550336 | Comune di Zerba | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00392080404 | Comune di Verucchio | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00613010404 | Comune di Montegridolfo | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00675950364 | Comune di Marano Sul Panaro | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00969570332 | Consorzio Casa Protetta Dottor Ellenio Silva | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 80018050338 | Consorzio Acquedotto Val Nure | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 82005670409 | Comune di Gemmano | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 82006930406 | Comune di Saludecio | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 91023570335 | Consorzio Intercomunale Gasdotto Val Trebbia | Comuni e loro Consorzi e Associazioni | `no_home_url` |
