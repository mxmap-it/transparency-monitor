# at-negative-recheck-regione-ignota-10dd67c2

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 15

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-regione-ignota-10dd67c2.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-regione-ignota-10dd67c2.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 00124190224 | AZIENDA CONSORZIALE SERVIZI MUNICIPALIZZATI S.P.A. IN SIGLA ACSM S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00371220419 | 00371220419 | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01267930251 | ACI BELLUNO SERVICE SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01467840417 | AUTO CLUB PESARO SERVICE S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01951840907 | SILENE MULTISERVIZI - S.U.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02121330795 | LAMEZIAEUROPA S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02210610750 | ACI SERVICE TRE MARI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02239670215 | IB GMBH EINZIGER GESELLSCHAFTER - SOCIO UNICO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02404330223 | AZIENDA RETI ELETTRICHE SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03613720782 | ACI SERVIZI COSENZA SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 05350810650 | PAGANI SERVIZI S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 80013510344 | ORDINE DEI DOTTORI AGRONONI E DEI DOTTORI FORESTALI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 94005280212 | LANDESBIBLIOTHEK "DR. FRIEDRICH TESSMANN" | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 94106000212 | AGENZIA PROVINCIALE PER LA MOBILITA' | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 94119310210 | AGENTUR SUEDTIROL MARKETING | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
