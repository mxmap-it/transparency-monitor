# at-negative-recheck-trentino-alto-adige-99121829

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-trentino-alto-adige-99121829.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-trentino-alto-adige-99121829.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 00136120219 | Azienda di Soggiorno e Turismo di Bolzano | Agenzie ed Enti per il Turismo | `not_found_from_home` |
| 00147920219 | Amministrazione Separata  Beni Usi Civici di Clusio | Altri Enti Locali | `not_found_from_home` |
| 00159010214 | Amministrazione Beni Usi Civici di Naturno | Altri Enti Locali | `no_home_url` |
| 00166730218 | Amministrazione Sep. B.U.C. Braies di Fuori | Altri Enti Locali | `not_found_from_home` |
| 00166740217 | Amministrazione Sep. B.U.C. Braies di Dentro | Altri Enti Locali | `not_found_from_home` |
| 00173450214 | Amministrazione Separata Beni Usi Civici Resia | Altri Enti Locali | `home_unreachable` |
| 00173460213 | Amministrazione Separata Dei Beni di Uso Civico Graun | Altri Enti Locali | `not_found_from_home` |
| 00182830216 | Amministrazione Seprarata Beni Usi Civici Nova Ponente | Altri Enti Locali | `not_found_from_home` |
| 00182840215 | Amministrazione Seprarata Beni Usi Civici Ega | Altri Enti Locali | `not_found_from_home` |
| 00182980219 | Amministrazione Seprarata Beni Usi Civici Monte San Pietro | Altri Enti Locali | `not_found_from_home` |
| 00182990218 | Amministrazione Separata Beni Uso Civico Burgusio | Altri Enti Locali | `not_found_from_home` |
| 00188220214 | Amministrazione Separata Beni Usi Civici Tarres | Altri Enti Locali | `home_unreachable` |
| 00191690213 | Amministrazione Separata Beni Usi Civici Lasa Centro | Altri Enti Locali | `not_found_from_home` |
| 00196500219 | Amministrazione Separata Beni Usi Civici Velturno | Altri Enti Locali | `home_unreachable` |
| 00236170221 | Amministrazione Separata Usi Civici Darzo | Altri Enti Locali | `not_found_from_home` |
| 00377810221 | Amministrazione Separata Usi Civici di Livo | Altri Enti Locali | `home_unreachable` |
| 00434200218 | Amministrazione Separata Beni Uso Civico di San Giovanni | Altri Enti Locali | `not_found_from_home` |
| 01124250224 | Amministrazione Separata Usi Civici di Dardine | Altri Enti Locali | `no_home_url` |
| 01124260223 | Amministrazione Separata Beni Usi Civici di Taio | Altri Enti Locali | `no_home_url` |
| 01124270222 | Amministrazione Separata Usi Civici di Segno | Altri Enti Locali | `no_home_url` |
| 02319970220 | Amministrazione Separata Usi Civici di Villamontagna | Altri Enti Locali | `not_found_from_home` |
| 02378480210 | Amministrazione Separata Beni Usi Civici Vezzano | Altri Enti Locali | `home_unreachable` |
| 02378490219 | Amministrazione Separata Beni Usi Civici Silandro | Altri Enti Locali | `home_unreachable` |
| 02405490224 | Amministrazione Separata Usi Civici di Smarano | Altri Enti Locali | `no_home_url` |
| 02408340228 | Amministrazione Separata Usi Civici di Dare | Altri Enti Locali | `no_home_url` |
