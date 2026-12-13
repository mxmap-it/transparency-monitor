# at-negative-recheck-toscana-575a227c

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-toscana-575a227c.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-toscana-575a227c.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 00528540479 | Publicontrolli S.R.L. | Gestori di Pubblici Servizi | `home_unreachable` |
| 01155680539 | etruria servizi srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01213480476 | A.S.P. AZIENDA SERVIZI PUBBLICI | Gestori di Pubblici Servizi | `no_home_url` |
| 01376940530 | CAMPAGNATICO SERVIZI SRL | Gestori di Pubblici Servizi | `no_home_url` |
| 01382620530 | Massa Marittima Multiservizi Srl | Gestori di Pubblici Servizi | `found_from_home` |
| 01383150479 | Consorzio di Bonifica Ombrone Pistoiese Bisenzio | Gestori di Pubblici Servizi | `home_unreachable` |
| 01441160478 | CNP CONSORZIO NOLEGGIATORI PISTOIESI  | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01498300498 | Marciana Civitas S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01528040502 | Sailpost S.p.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 02070410507 | Associazione SPORVIC2 COMMUNITY | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03067200356 | SILVE S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04105740486 | NIVI S.P.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 04628270482 | Register Società per Azioni | Gestori di Pubblici Servizi | `home_unreachable` |
| 04855090488 | PLURES S.P.A. | Gestori di Pubblici Servizi | `found_not_linked` |
| 05483800487 | SOCIETA' ACQUEDOTTO VALLE DEL LAMONE SRL | Gestori di Pubblici Servizi | `home_unreachable` |
| 05843590489 | Doccia Service Srl | Gestori di Pubblici Servizi | `home_unreachable` |
| 09387560155 | Acque Toscane S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80007710496 | Venerabile Confraternita di Santa Lucia VM e Misericordia di Antignano ODV | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80045870484 | PARROCCHIA SAN PIETRO A EMA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 92143320494 | Fondazione ATE | Gestori di Pubblici Servizi | `not_found_from_home` |
| 94266120487 | Fondazione Studi Consulenti del Lavoro di Firenze | Gestori di Pubblici Servizi | `not_found_from_home` |
| 94275240482 | Fondazione dell'Ordine Dei Giornalisti della Toscana | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80002640516 | Istituto Istruzione Secondaria Superiore Vittoria Colonna | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80003820463 | ISTITUTO COMPRENSIVO - ALTOPASCIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80006560496 | ISTITUTO COMPRENSIVO - BORSI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
