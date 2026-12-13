# at-negative-recheck-trentino-alto-adige-42523b82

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-trentino-alto-adige-42523b82.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-trentino-alto-adige-42523b82.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 81008160210 | Amministrazione Separata Beni Uso Civico Colfosco | Altri Enti Locali | `not_found_from_home` |
| 81030230213 | Amministrazione Separata Beni Uso Civico Vallarga | Altri Enti Locali | `no_home_url` |
| 81031640212 | Amministrazione Separata B.U.C. Frazione San Benedetto | Altri Enti Locali | `not_found_from_home` |
| 81032140212 | Amministrazione Separata Beni Usi Civici Eores | Altri Enti Locali | `no_home_url` |
| 81034070219 | Amministrazione Separata Beni Usi Civici della Frazione di Maranza | Altri Enti Locali | `no_home_url` |
| 82007090218 | Amministrazione Separata Beni Ad Uso Civico San Felice | Altri Enti Locali | `no_home_url` |
| 82007350216 | Amministrazione Separata Beni Usi Civici Oris | Altri Enti Locali | `found_not_linked` |
| 82007370214 | Amministrazione Separata  Beni Usi Civici Cengles | Altri Enti Locali | `no_home_url` |
| 82007390212 | Amministrazione Separata Beni Usi Civici Tanas | Altri Enti Locali | `not_found_from_home` |
| 82007570219 | Amministrazione B.U.C. di Tabla | Altri Enti Locali | `no_home_url` |
| 82007610213 | Amministrazione Beni Usi Civici di Stava | Altri Enti Locali | `not_found_from_home` |
| 82007930215 | Amministrazione Separata per I Beni di Uso Civico Montefontana | Altri Enti Locali | `not_found_from_home` |
| 82007950213 | Amministrazione Separata Dei Beni di Uso Civico di Castelbello Ciardes | Altri Enti Locali | `not_found_from_home` |
| 82007970211 | Amministrazione Separata Dei Beni di Uso Civico Maragno-lacinigo-montefranco | Altri Enti Locali | `no_home_url` |
| 82008000216 | Amministrazione Separata Dei Beni di Uso Civico Colsano | Altri Enti Locali | `no_home_url` |
| 82008010215 | Amministrazione Separata Dei Beni di Uso Civico Ciardes | Altri Enti Locali | `no_home_url` |
| 82008430215 | Amministrazione Separata Beni Usi Civici di Solda | Altri Enti Locali | `no_home_url` |
| 82027280211 | Amministrazione Separata Beni Usi Civici di Slingia | Altri Enti Locali | `no_home_url` |
| 82027380219 | Amministrazione Separata Beni Usi di Vallelunga | Altri Enti Locali | `home_unreachable` |
| 82027750213 | Amministrazione Separata Beni Usi Civici di Ultimo-Alsago | Altri Enti Locali | `found_not_linked` |
| 83005330226 | Amministrazione Separata Usi Civici Arnago | Altri Enti Locali | `home_unreachable` |
| 86002690229 | Amministrazione Separata Usi Civici Borzago | Altri Enti Locali | `home_unreachable` |
| 86002730223 | Amministrazione Separata Usi Civici Fisto | Altri Enti Locali | `not_found_from_home` |
| 86002750221 | Amministrazione Separata Usi Civici Mortaso | Altri Enti Locali | `home_unreachable` |
| 86002970225 | Asuc Villa Rendena | Altri Enti Locali | `no_home_url` |
