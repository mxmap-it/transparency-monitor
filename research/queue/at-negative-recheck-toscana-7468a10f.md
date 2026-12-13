# at-negative-recheck-toscana-7468a10f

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-toscana-7468a10f.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-toscana-7468a10f.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 00551150451 | ACI SERVICE MASSA CARRARA S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01166590529 | ENTE PER I SERVIZI TECNICO AMMINISTRATIVI AREA VASTA SUD EST | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01168460531 | CIVITELLA PAGANICO 2000 S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01254780495 | ACI LIVORNO SERVICE S.U.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01261000499 | ASIU SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01387550476 | ACI PISTOIA SERVIZI SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01388690487 | A.E.R. - AMBIENTE ENERGIA RISORSE S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01425010491 | CAPUT LIBERUM S.R.L | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01546280478 | BLUBUS SOCIETA' CONSORTILE A RESPONSABILITA' LIMITATA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01604590461 | SERMAS SERVIZI S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01760310506 | ENTE PER SERVIZI TECNICO-AMMINISTRATIVI DI AREA VASTA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01896070511 | CASENTINO SERVIZI S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02030730465 | LUCCA PROMOS S.C.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02107930469 | BORGO SERVIZI SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02134160510 | AISA IMPIANTI S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03447690482 | INTERPORTO DELLA TOSCANA CENTRALE S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 05577300485 | ENTE PER I SERVIZI TECNICO AMMINISTRATIVI DI AREA VASTA CENTRO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 05591710487 | LE SOLUZIONI - S.C.A.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 05608890488 | TOSCANA ENERGIA SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 06111950488 | INGEGNERIE TOSCANE S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 81000950469 | SERCHIO VERDE AMBIENTE S.P.A. IN LIQUIDAZIONE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 82002660460 | CONSORZIO DI BONIFICA VERSILIA-MASSACIUCCOLI | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 90030170519 | UNIONE DEI COMUNI DEI TRE COLLI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 91034400480 | SOCIETA' DELLA SALUTE DI EMPOLI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80003400522 | Consiglio Provinciale Consulenti del Lavoro di Siena | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
