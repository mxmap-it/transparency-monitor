# at-negative-recheck-lombardia-37880e2a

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lombardia-37880e2a.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lombardia-37880e2a.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 01254100173 | CONSORZIO SERVIZI VALLE CAMONICA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01304660200 | INDECAST S.R.L. A SOCIO UNICO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01486540188 | AQUAGEST S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01896350988 | CONSORZIO FORESTALE E MINERARIO DELLA VALLE ALLIONE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01925090126 | S.A.P. S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02169270200 | SEI SERVIZI ENERGETICI INTEGRATI SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02169280209 | MANTOVA AMBIENTE S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02286490962 | A.GE.S. AZIENDA GESTIONE SERVIZI PADERNO DUGNANO S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02320480136 | AZIENDA LOMBARDA PER L'EDILIZIA DI LECCO - A.L.E.R. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02326030984 | BORGOSATOLLO SERVIZI SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02338780188 | UNIONE DEI COMUNI DEL TIDONE PAVESE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02340630983 | CONSORZIO FORESTALE DUE PARCHI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02343950123 | AZIENDA SPEC. GEST. FARMACIA E SERVIZI SOCIO SANITARI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02349420980 | VALLE CAMONICA SERVIZI VENDITE S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02399890207 | TEA RETELUCE S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02428570986 | BRESCIA MUSEI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02508380983 | MONTICHIARI MULTISERVIZI S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02606030209 | DEPURA S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02641080961 | AMBIENTE ENERGIA BRIANZA SOCIETA' PER AZIONI IN ACRONIMO A E B S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02913900128 | PROMOVARESE S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02919250122 | SARONNO SERVIZI - SOCIETA' SPORTIVA DILETTANTISTICA A.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02944230982 | ACQUE OVEST BRESCIANO DUE S.R.L. IN BREVE ANCHE A.O.B. DUE S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03000010136 | FARMACIA COMUNALE E SERVIZI DI MONTANO LUCINO S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03001470164 | GE.S.IDR.A. S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03002550162 | CASIRATE GAS S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
