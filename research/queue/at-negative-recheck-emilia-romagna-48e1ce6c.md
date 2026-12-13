# at-negative-recheck-emilia-romagna-48e1ce6c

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-emilia-romagna-48e1ce6c.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-emilia-romagna-48e1ce6c.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 91059000330 | Consorzio Casa Protetta Alta Val Nure | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 02875691202 | Consorzio Interuniversitario per L'Ottimizzazione e La Ricerca Operativa | Consorzi Interuniversitari di Ricerca | `not_found_from_home` |
| 80007130349 | Consorzio Intercomunale del Bacino Imbrifero Montano di Parma | Consorzi di Bacino Imbrifero Montano | `no_home_url` |
| 90000800343 | Consorzio Imbrifero Montano del Taro | Consorzi di Bacino Imbrifero Montano | `home_unreachable` |
| 00243260387 | S.I.PRO. - AGENZIA PROVINCIALE PER LO SVILUPPO S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00358700391 | ATR-SOCIETA CONSORTILE A RESPONSABILITA LIMITATA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00387110372 | FINANZIARIA BOLOGNA METROPOLITANA S.P.A. IN LIQUIDAZIONE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01032170399 | ACITOUR SERVICE S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01245520372 | IDROPOLIS PISCINE SRL | Enti fuori IndicePA (indicepa-expand) | `captcha_challenge` |
| 01385770332 | TEMPI AGENZIA S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01589850351 | S.A.BA.R. SPA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01713570347 | A.C.I. SERVICE PARMA SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01789031208 | MONTECATONE REHABILITATION INSTITUTE S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02155060342 | SOCIETA' PER LA MOBILITA' E IL TRASPORTO PUBBLICO S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02388260347 | PARMA GESTIONE ENTRATE S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02460240357 | S.A.BA.R. SERVIZI SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02558190357 | AGENZIA MOBILITA' SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02564601207 | CONSORZIO OSSERVANZA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02607931207 | BOLOGNA SERVIZI FUNERARI S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02662420351 | STU REGGIANE SPA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02698070352 | AZIENDA SPECIALE CONSORTILE TEATRO APPENNINO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02771231202 | GE.S.CO. LOIANO SRL SOCIO UNICO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02797611205 | MOLINELLA FUTURA S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02806131203 | A.S.P. "LUIGI GALUPPI - FRANCESCO RAMPONI" | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02809211200 | AZIENDA PUBBLICA DI SERVIZI ALLA PERSONA "DONINI - DAMIANI" | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
