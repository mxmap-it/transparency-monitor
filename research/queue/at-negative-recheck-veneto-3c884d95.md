# at-negative-recheck-veneto-3c884d95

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-veneto-3c884d95.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-veneto-3c884d95.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 00215120239 | AGSM AIM S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00895620250 | AZIENDA SPECIALE AGORDO SERVIZI | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01065350256 | FELTRINASERVIZI SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01180920256 | VALPE AMBIENTE SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01187850258 | SERVIZI ALLA PERSONA LONGARONE ZOLDO A.S.C. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01196340259 | A.S.C.A. AZIENDA SPECIALE CONSORTILE AGORDINA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01209290293 | FONDAZIONE SAN SALVATORE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01293960298 | AZIENDA SPECIALE PER I MERCATI ORTOFRUTTICOLI DI LUSIA E ROSOLINA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03004930248 | VALORE AMBIENTE S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03052780248 | AGNO-CHIAMPO-AMBIENTE - SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03069670275 | VE.LA SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03175050248 | IPARK S.R.L. - UNIPERSONALE - | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03178060236 | V-RETI S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03350700260 | TREVISO ACI SERVIZI S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03444320232 | AGSM AIM POWER S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03521030233 | S.G.L. MULTISERVIZI S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03684950276 | IN HOUSE S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03696050271 | MUSILE SERVIZI E PATRIMONIO S.R.L. - SOCIETA' UNIPERSONALE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03697860280 | UNIONE DEI COMUNI MEGLIADINA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03771720285 | ZONA INDUSTRIALE TECNOLOGICA E ARTIGIANALE CITTADELLESE SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 04147220232 | AGSM AIM SMART SOLUTIONS S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 04856530235 | AGSM AIM CALORE S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 95063510242 | UNIONE COMUNI COLLI BERICI VAL LIONA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80001170259 | Ordine Dei Medici Veterinari della Provincia di Belluno | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80004110294 | Ordine Provinciale Dei Medici Veterinari di Rovigo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
