# at-negative-recheck-trentino-alto-adige-b0bb439a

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-trentino-alto-adige-b0bb439a.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-trentino-alto-adige-b0bb439a.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80013810223 | Amministrazione Separata Beni di Uso Civico Frazione di Falesina | Altri Enti Locali | `no_home_url` |
| 80016450225 | Amministrazione Separata Usi Civici di S.Mauro | Altri Enti Locali | `no_home_url` |
| 81001890219 | Amministrazione Separata Beni Usi Civici Mules Con Cave | Altri Enti Locali | `no_home_url` |
| 81002910214 | Amministrazione Separata Beni Uso Civico Dobbiaco | Altri Enti Locali | `home_unreachable` |
| 81003190212 | Amministrazione Separata Beni Usi Civici Prato alla Drava Paese | Altri Enti Locali | `no_home_url` |
| 81003290210 | Amministrazione Separata B.U.C. Frazione Acereto | Altri Enti Locali | `no_home_url` |
| 81003310216 | Amministrazione Separata Beni Usi Civici Caminata | Altri Enti Locali | `no_home_url` |
| 81003330214 | Amministrazione Separata B.U.C. Frazione di Riva | Altri Enti Locali | `no_home_url` |
| 81003350212 | Amministrazione Separata Beni Usi Civici Molini | Altri Enti Locali | `not_found_from_home` |
| 81003370210 | Amministrazione Separata Beni Usi Civici Frazione Campo Tures | Altri Enti Locali | `no_home_url` |
| 81003590213 | Amministrazione Separata Beni Usi Civici Frazione di Chiens | Altri Enti Locali | `not_found_from_home` |
| 81003610219 | Amministrazione Separata Beni Usi Civici Casteldarne | Altri Enti Locali | `no_home_url` |
| 81006460216 | Amministrazione Separata Beni Uso Civico San Martino Valbassa | Altri Enti Locali | `not_found_from_home` |
| 81006600217 | Amministrazione Separata Beni Usi Civici Rodengo | Altri Enti Locali | `not_found_from_home` |
| 81006640213 | Amministrazione Separata Beni Usi Civici Stegona | Altri Enti Locali | `no_home_url` |
| 81006720213 | Amministrazione Separata Dei Beni di Uso Civico della Frazione di San Giorgio | Altri Enti Locali | `not_found_from_home` |
| 81006740211 | Amministrazione Separata Beni Usi Civici Villa Santa Caterina | Altri Enti Locali | `no_home_url` |
| 81006760219 | Amministrazione Separata Beni Usi Civici Riscone | Altri Enti Locali | `no_home_url` |
| 81006910210 | Amministrazione Separata Beni Usi Civici San Vito | Altri Enti Locali | `no_home_url` |
| 81007130214 | Amministrazione Separata Beni Usi Civici Frazione di Valles | Altri Enti Locali | `home_unreachable` |
| 81007440217 | Amministrazione Separata Promisquita di Tesido | Altri Enti Locali | `not_found_from_home` |
| 81007620214 | Amministrazione Separata Beni Usi Civici Lappago | Altri Enti Locali | `home_unreachable` |
| 81008080210 | Ebnr Spinges | Altri Enti Locali | `home_unreachable` |
| 81008140212 | Amministrazione Separata B.U.C. Pescosta | Altri Enti Locali | `no_home_url` |
| 81008150211 | Amministrazione Separata Buc Corvara | Altri Enti Locali | `no_home_url` |
