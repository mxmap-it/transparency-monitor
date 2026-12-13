# at-negative-recheck-emilia-romagna-c8a9897e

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-emilia-romagna-c8a9897e.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-emilia-romagna-c8a9897e.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 02365600390 | Ciclat Trasporti Ambiente Società Cooperativa | Gestori di Pubblici Servizi | `home_unreachable` |
| 02702541208 | Virgilio S.R.L. | Gestori di Pubblici Servizi | `home_unreachable` |
| 03103641209 | Fondazione Ordine Giornalisti dell'Emilia Romagna | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03120341205 | VELOCE' INDUSTRY SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03406671200 | Comunica Soc Cons a R L | Gestori di Pubblici Servizi | `home_unreachable` |
| 03479071205 | Inrete Distribuzione Energia S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03553671201 | Trenitalia Tper S.C.A.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03811630361 | Fondazione La Locomotiva ETS | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04245520376 | Hera Spa  | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04381801200 | Sosty scarl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 91177400404 | FONDAZIONE RETE PROFESSIONI TECNICHE PROVINCIA DI RIMINI | Gestori di Pubblici Servizi | `not_found_from_home` |
| 91294450373 | I.R.I.D.Es. Istituzioni Riunite Infanzia Disabilita' e Sociale | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80008080386 | LICEO CLASSICO - LICEO GINNASIO 'L.ARIOSTO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80008550339 | ISTITUTO COMPRENSIVO - IC MONTICELLI D'ONGINA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80010050344 | ISTITUTO MAGISTRALE - 'ALBERTINA SANVITALE' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80011010347 | ISTITUTO TECNICO COMMERCIALE - 'MELLONI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 80011570365 | DIREZIONE DIDATTICA - FORMIGINE 2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80012210334 | ISTITUTO COMPRENSIVO - IC 'M.K. GANDHI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80013530334 | ISTITUTO MAGISTRALE - IM GIULIA MOLINO COLOMBINI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80013950367 | ISTITUTO COMPRENSIVO SANDRO PERTINI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80034510414 | Istruzione Secondaria Superiore - I.S.I.S.S. 'Tonino Guerra' Polo S. Novafeltria | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80071310371 | ISTITUTO MAGISTRALE - LICEO LAURA BASSI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80074330376 | DIREZIONE DIDATTICA - D.D. DI CASTEL MAGGIORE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80102010347 | ISTITUTO COMPRENSIVO - 'ALBERTELLI-NEWTON' - PARMA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 81001250380 | ISTRUZIONE SECONDARIA SUPERIORE - I.S.I.T. 'U.BASSI - P.BURGATTI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
