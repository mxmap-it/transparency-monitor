# at-negative-recheck-campania-0d5a237f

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-campania-0d5a237f.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-campania-0d5a237f.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 06022880659 | AZIENDA SPECIALE SARNO SERVIZI INTEGRATI | Gestori di Pubblici Servizi | `no_home_url` |
| 06357451217 | G.LM. RISTORAZIONE SRL  | Gestori di Pubblici Servizi | `no_home_url` |
| 06667530486 | BUSITALIA CAMPANIA SPA | Gestori di Pubblici Servizi | `home_unreachable` |
| 07064871218 | ROCCA SERVIZI SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 07192310634 | Organismo Bilaterale per La Formazione in Campania | Gestori di Pubblici Servizi | `not_found_from_home` |
| 07260621219 | Campania Ambiente e Servizi Spa | Gestori di Pubblici Servizi | `home_unreachable` |
| 07892601217 | SOUL HEALTH SOLUTION SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 08408701210 | Posta Trade srl | Gestori di Pubblici Servizi | `no_home_url` |
| 08818381215 | Fondazione ITS Moda Campania | Gestori di Pubblici Servizi | `no_home_url` |
| 09892761215 | Sirio S.r.l. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 09915751219 | EXICOR SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 09921421211 | PABLO NERUDA SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 10427281216 | R.T. GAS & POWER S.R.L. | Gestori di Pubblici Servizi | `no_home_url` |
| 83000850616 | Consorzio Aurunco di Bonifica | Gestori di Pubblici Servizi | `no_home_url` |
| 92040460625 | Universita' Telematica Giustino Fortunato | Gestori di Pubblici Servizi | `not_found_from_home` |
| 92074080620 | Fondazione Istituto tecnico superiore Energy lab | Gestori di Pubblici Servizi | `not_found_from_home` |
| 92085960620 | Fondazione ITS - Istituto Tecnologico Superiore - ICT CAMPUS ITS Academy | Gestori di Pubblici Servizi | `not_found_from_home` |
| 92104080640 | Fondazione ITS ACADEMY ERMETE | Gestori di Pubblici Servizi | `not_found_from_home` |
| 93073970613 | FONDAZIONE ITS TEC MOS TECNOLOGIE E SICUREZZA PER LA MOBILITA' SOSTENIBILE | Gestori di Pubblici Servizi | `not_found_from_home` |
| 95058600636 | Centro Studi Interdisciplinari Gaiola ETS | Gestori di Pubblici Servizi | `not_found_from_home` |
| 95124690637 | FONDAZIONE ITS ACADEMY BACT | Gestori di Pubblici Servizi | `not_found_from_home` |
| 95194580650 | Fondazione Istituto Tecnologico Superiore Academy Terra di Lavoro - TE.LA. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 95318900636 | ISTITUTO TECNOLOGICO SUPERIORE ACADEMY NUOVE SCIENZE E TECNOLOGIE PER LA VITA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 95319740635 | FONDAZIONE ITS MA.DE ACADEMY | Gestori di Pubblici Servizi | `not_found_from_home` |
| 95319950630 | ISTITUTO TECNOLOGICO SUPERIORE ACADEMY CASA CAMPANIA | Gestori di Pubblici Servizi | `not_found_from_home` |
