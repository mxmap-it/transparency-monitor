# at-negative-recheck-sicilia-a65e1014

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sicilia-a65e1014.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sicilia-a65e1014.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 02088000811 | Terra Dei Fenici Spa in Liquidazione | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `not_found_from_home` |
| 02680950835 | Ato Me 3 in Liquidazione | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `home_unreachable` |
| 02683040832 | Ato Me 2 S.P.A. in Liquidazione | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `no_home_url` |
| 02683660837 | Ato Me 1 Spa in Liquidazione | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `not_found_from_home` |
| 91025350868 | Consorzio Autorita A.T.O. N. 5 - Enna | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `home_unreachable` |
| 92039930851 | Ambito Territoriale Ottimale di Caltanissetta in Liquidazione | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `not_found_from_home` |
| 93035790844 | Consorzio di Ambito di Agrigento S.I.I. | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `home_unreachable` |
| 97072340835 | A.A.T.O. Me 3 S.I.I. in Liquidazione | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `not_found_from_home` |
| 97126260831 | Assemblea Territoriale Idrica di Messina | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `not_found_from_home` |
| 00122000821 | Istituto Sperimentale Zootecnico per La Sicilia | Enti e Istituzioni di Ricerca Pubblici | `home_unreachable` |
| 93162840875 | Registro Tumori Integrato Catania-Messina-Siracusa-Enna | Enti e Istituzioni di Ricerca Pubblici | `no_home_url` |
| 01058960863 | ENNA EUNO SPA IN LIQUIDAZIONE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01253590879 | S.A.C. SOCIETA' AEROPORTO CATANIA S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02330500840 | UNIONE DEI COMUNI "FEUDO D'ALI'" | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02658020835 | TIRRENOAMBIENTE S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02686040839 | ACME SERVICE SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03002660839 | UNIONE TERRA DEI LANCIA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03244190827 | GES.A.P. - SOCIETA' DI GESTIONE DELL' AEROPORTO DI PALERMO S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03609000876 | SAC SERVICE S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 04363250871 | PUBBLISERVIZI SPA IN AMMINISTR AZIONE STRAORDINARIA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 05209620821 | CONSORZIO UNIVERSITARIO DELLA PROVINCIA DI PALERMO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 05744870824 | UNIONE DEI COMUNI''DEI VENTIMIGLIA'' | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 05779360824 | CONSORZIO DI RICERCA PER L'INNOVAZIONE TECNOLOGICA, SICILIA AGROBIO E PESCA ECOCOMPATIBILE S.C.A.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 91007400897 | CONSORZIO DI BONIFICA 10 SIRACUSA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 91008630823 | UNIONE VALDEMONE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
