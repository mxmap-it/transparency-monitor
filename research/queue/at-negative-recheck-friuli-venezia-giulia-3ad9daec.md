# at-negative-recheck-friuli-venezia-giulia-3ad9daec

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-friuli-venezia-giulia-3ad9daec.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-friuli-venezia-giulia-3ad9daec.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 90160400322 | Agenzia Lavoro e Sviluppoimpresa | Agenzie ed Enti Regionali del Lavoro | `home_unreachable` |
| 80011190321 | Ente Zona Industriale Trieste - EZIT | Altri Enti Locali | `home_unreachable` |
| 80016180327 | Pro Senectute A.S.P. | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 01337320327 | Azienda Sanitaria Universitaria Giuliano Isontina | Aziende Sanitarie Locali | `home_unreachable` |
| 90010490937 | Consorzio Dei Comuni del Bacino Imbrifero Montano del Piave dell'Alta Valcellina | Consorzi di Bacino Imbrifero Montano | `found_from_home` |
| 00137530317 | CONSORZIO DI SVILUPPO INDUSTRIALE ED ARTIGIANALE DI GORIZIA (IN BREVE COSVIND) | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00180570301 | AZIENDA TERRITORIALE PER L'EDILIZIA RESIDENZIALE DELL'ALTO FRIULI | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00226320307 | CONSORZIO PER LO SVILUPPO INDUSTRIALE DELLA ZONA DELL'AUSSA-CORNO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00344630314 | C.C.I.A.A. DI GORIZIA - AZIENDA SPECIALE PER IL PORTO DI MONFALCONE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00415070937 | ACI SERVICE PN S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00500670310 | ARRIVA UDINE S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01103880322 | INNOVATION FACTORY S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01286500309 | MTF SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01458550934 | ECO SINERGIE SOCIETA' CONSORTILE A RESPONSABILITA' LIMITATA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01586360933 | CONCENTRO AZIENDA SPECIALE DELLA CAMERA DI COMMERCIO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01683140931 | HYDROGEA SPA | Enti fuori IndicePA (indicepa-expand) | `found_not_linked` |
| 01856920309 | EXE SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02431160304 | U.C.I.T. S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02445630300 | AZ. OSP.-UNIVERSITARIA S. MARIA DELLA MISERICORDIA DI UDINE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02740620303 | CONSORZIO INNOVA FVG | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 80001430307 | CONSORZIO BONIFICA BASSA FRIUL. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 82000530301 | CONSORZIO PER LO SVIL.IND. ED ECON. ZONA PEDEM. ALTO FRIULI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 94096480309 | TURISMO FRIULI VENEZIA GIULIA | Enti fuori IndicePA (indicepa-expand) | `found_not_linked` |
| 80007530316 | Consiglio Notarile di Gorizia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80009500309 | Ordine Consulenti del Lavoro di Udine | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
