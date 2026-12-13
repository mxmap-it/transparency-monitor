# at-negative-recheck-lombardia-01690dd2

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lombardia-01690dd2.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lombardia-01690dd2.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 03342080169 | FARMACIA SAN LEONE MAGNO SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03357410137 | ASME SERVIZI S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03666300169 | MORNICO ENERGIA SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03668300167 | ECO ENERGIA BASSA BERGAMASCA SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03737190987 | BLU RETI GAS S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03743620969 | OFFERTA SOCIALE AZIENDA SPECIALE CONSORTILE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 04020340164 | UNIONE DI COMUNI LOMBARDA ASTA DEL SERIO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 04152790962 | RETIPIU' SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 04153040961 | GELSIA AMBIENTE SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 04939590966 | AMGA SPORT SOCIETA' SPORTIVA DILETTANTISTICA A RESPONSABILITA' LIMITATA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 05970420963 | GELSIA S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 06055030966 | AZIENDA LOMBARDA PER L'EDILIZIA RESIDENZIALE (A.L.E.R.) DELLA PROVINCIA DI MONZA E BRIANZA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 09525280963 | UNIONE LOMBARDA DEI COMUNI DI BELLUSCO E MEZZAGO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 11557110969 | SERVIZI COMUNALI MILANO MONZA BRIANZA S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 11673420151 | AZIENDA SPECIALE PLURISERVIZI DI MAGNAGO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 11806680960 | GAIA SPORT - SOCIETA' SPORTIVA DILETTANTISTICA  A RESPONSABILITA' LIMITATA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 11824270158 | AZIENDA SPECIALE DI SERVIZI CASALPUSTERLENGO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 11900430155 | EUROIMMOBILIARE LEGNANO SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 12901350152 | A.S.GA. AZIENDA SERVIZI GAGGIANO SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 13025840151 | AZIENDA SPECIALE FARMACIE COMUNALI DI SEDRIANO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 85004470150 | ZEROC S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 90006020185 | UNIONE DEI COMUNI SAN ZENONE AL PO E SPESSA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 90006500186 | UNIONE DEI COMUNI DI ZERBO E COSTA DE' NOBILI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 91003560181 | UNIONE DEI COMUNI DI PIEVE DEL CAIRO E GAMBARANA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 92040950138 | UNIONE CENTRO VALSASSINA E DELLA GRIGNA SETTENTRIONALE FRA I COMUNI DI CORTENOVA INTROBIO PARLASCO PASTURO PRIMALUNA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
