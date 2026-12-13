# at-negative-recheck-lombardia-a5bcca75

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lombardia-a5bcca75.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lombardia-a5bcca75.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 84502770153 | Comune di Cornegliano Laudense | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 84507570152 | Comune di Lodi | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 85001010173 | Comune di Visano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 87001990172 | Comunita' Montana Parco Alto Garda Bresciano | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 95067540120 | Comunita' Montana del Piambello | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 84003210139 | Consorzio del Bacino Imbrifero Montano del Lago di Como del Brembo e Serio | Consorzi di Bacino Imbrifero Montano | `home_unreachable` |
| 09411310155 | C.T.L. 3 Consorzio per Il Tempo Libero | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 83004140188 | Consorzio Intercomunale per Un Piano di Sviluppo Alta Lomellina | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 90007540199 | Consorzio Casalasco Servizi Sociali | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 90015440135 | Consorzio Impegno Sociale | Consorzi tra Amministrazioni Locali | `captcha_challenge` |
| 91002710134 | Consorzio Parco Lago Segrino | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 92001250122 | consorzio tutela lago monate | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 97725670158 | Pinacoteca di Brera | Enti autonomi non presenti in IndicePA | `home_unreachable` |
| 97927190153 | Museo nazionale dell'Arte Digitale | Enti autonomi non presenti in IndicePA | `not_found_from_home` |
| 00050800143 | AZIENDA LOMBARDA PER L'EDILIZIA RESIDENZIALE DELLA PROVINCIA DI SONDRIO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00216180125 | AZIENDA LOMBARDA PER L'EDILIZIA RESIDENZIALE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00299340174 | BANCO NAZIONALE DI PROVA PER LE ARMI DA FUOCO PORT. E PER LE MUNIZ. C. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00565610128 | CONSORZIO SCUOLE DELL'INFANZIA DEL COMUNE DI GALLARATE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00623580149 | BORMIO SERVIZI S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00641160148 | SERVIZI ECOLOGICI AMBIENTALI S.R.L. - SOCIO UNICO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00757920152 | METANO SANT'ANGELO LODIGIANO SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00826040156 | SOCIETA' P.A. ESERCIZI AEROPORTUALI S.E.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00828840157 | SEA PRIME S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00885210146 | ACISERVIZI SONDRIO S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01110410196 | AZIENDA FARMACEUTICA MUNICIPALE SRL IN ACRONIMO A.F.M. S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
