# at-negative-recheck-trentino-alto-adige-f0870b9c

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-trentino-alto-adige-f0870b9c.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-trentino-alto-adige-f0870b9c.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 02447190220 | Amministrazione Separata Usi Civici di Deggiano | Altri Enti Locali | `no_home_url` |
| 02447210226 | Amministrazione Separata Usi Civici di Piano | Altri Enti Locali | `no_home_url` |
| 02450080227 | Amministrazione Separata Beni di Uso Civico Comunita' Vigo Rendena | Altri Enti Locali | `no_home_url` |
| 02454330214 | Amministrazione Separata Beni Uso Civico Frazione Salorno | Altri Enti Locali | `no_home_url` |
| 02491430225 | Amministrazione Separata Usi Civici di Vigo di Fassa del Comune di Sen Jan | Altri Enti Locali | `no_home_url` |
| 02882020213 | Amministrazione Beni Uso Civico St.Sigmund | Altri Enti Locali | `no_home_url` |
| 03326470212 | GEOPARC Bletterbach Azienda Speciale | Altri Enti Locali | `not_found_from_home` |
| 80004970226 | Amministrazione Separata Usi Civici di Ricaldo di Pine | Altri Enti Locali | `not_found_from_home` |
| 80005090222 | Amministrazione Separata Usi Civici di Mala | Altri Enti Locali | `found_not_linked` |
| 80005510229 | Amministrazione Separata Usi Civici di Baselga di Pine | Altri Enti Locali | `not_found_from_home` |
| 80005530227 | Amministrazione Separata Usi Civici di Faida di Pine | Altri Enti Locali | `not_found_from_home` |
| 80005550225 | Amministrazione Separata Usi Civici di Miola di Pine | Altri Enti Locali | `not_found_from_home` |
| 80005570223 | Amministrazione Separata Usi Civici di Montagnaga di Pine | Altri Enti Locali | `not_found_from_home` |
| 80005630225 | Amministrazione Separata Usi Civici di Tressilla di Pine | Altri Enti Locali | `not_found_from_home` |
| 80005650223 | Amministrazione Separata Usi Civici di Vigo di Pine | Altri Enti Locali | `not_found_from_home` |
| 80007430228 | Amministrazione Separata Usi Civici Sant'Orsola | Altri Enti Locali | `no_home_url` |
| 80008490221 | Amministrazione Separata Usi Civici di Campodenno | Altri Enti Locali | `home_unreachable` |
| 80008510226 | Amministrazione Separata Usi Civici di Dercolo | Altri Enti Locali | `not_found_from_home` |
| 80008530224 | Amministrazione Separata Usi Civici Lover | Altri Enti Locali | `not_found_from_home` |
| 80008550222 | Amministrazione Separata Usi Civici di Quetta | Altri Enti Locali | `no_home_url` |
| 80008570220 | Amministrazione Separata Beni Usi Civici di Termon | Altri Enti Locali | `not_found_from_home` |
| 80009020217 | Amministrazione Separata B. U. C. Valas | Altri Enti Locali | `no_home_url` |
| 80012410223 | Asuc Sopramonte | Altri Enti Locali | `home_unreachable` |
| 80013530227 | Amministrazione Separata Usi Civici di Seregnano | Altri Enti Locali | `no_home_url` |
| 80013550225 | Amministrazione Separata Usi Civici di S.Agnese | Altri Enti Locali | `no_home_url` |
