# at-negative-recheck-trentino-alto-adige-9f092e66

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-trentino-alto-adige-9f092e66.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-trentino-alto-adige-9f092e66.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 81013780218 | Vicinia Rina | Enti Pubblici Non Economici | `no_home_url` |
| 00180390221 | SOCIETA' INCREMENTO TURISTICO MOLVENO S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00272610221 | AZIENDA PUBBLICA DI SERVIZI ALLA PERSONA "CENTRO DON ZIGLIO" | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00491270229 | AMMINTRAZIONE SEPARATA USI CIVICI DI CARCIATO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01405600220 | NOVARETI SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01614640223 | DOLOMITI ENERGIA HOLDING S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01617890221 | ACSM TELERISCALDAMENTO SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01685600221 | UNIONE DELL' ALTO PRIMIERO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01699790224 | PRIMIERO ENERGIA SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01722590229 | GIUDICARIE GAS SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01812630224 | DOLOMITI ENERGIA SOCIETA' PER AZIONI | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01840970220 | DOLOMITI ENERGIA SOLUTIONS S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01900420223 | A.C.S.M. TRADING SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01932800228 | SET DISTRIBUZIONE SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02031010222 | TREGAS TRENTINO RETI GAS S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02075180220 | HYDRO DOLOMITI ENERGIA S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02206830222 | VALSUGANA SPORT SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02241910229 | LOZEN ENERGIA S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02298140217 | ITS S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02341970222 | DOLOMITI GNL S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02352570226 | DOLOMITI AMBIENTE S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02482090210 | FERNHEIZWERK SCHLANDERS GMBH | Enti fuori IndicePA (indicepa-expand) | `found_not_linked` |
| 02513370219 | TAUFER GMBH | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03027910235 | DOLOMITI ENERGIA TRADING S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 81001910223 | AZIENDA PUBBLICA DI SERVIZI ALLA PERSONA "SAN VALENTINO" - CITTA' DI LEVICO TERME | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
