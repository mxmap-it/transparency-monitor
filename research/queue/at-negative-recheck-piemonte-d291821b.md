# at-negative-recheck-piemonte-d291821b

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-piemonte-d291821b.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-piemonte-d291821b.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 01739060059 | SIVA SERVICE S.R.L. | Gestori di Pubblici Servizi | `no_home_url` |
| 01753480068 | Gal Giarolo Leader S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02751850047 | BENTLEY SOA S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02971560046 | AREA S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03094370040 | FARMACIE COMUNALI DI CUNEO SRL | Gestori di Pubblici Servizi | `home_unreachable` |
| 03687610042 | Telenergia s.r.l. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04915230017 | Ca.Nova S.P.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 09244150018 | Asa Servizi Srl | Gestori di Pubblici Servizi | `home_unreachable` |
| 10201260014 | Superstrada Pedemontana Veneta S.p.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 10596000017 | Assist spa | Gestori di Pubblici Servizi | `home_unreachable` |
| 12588890017 | FONDAZIONE GERMANA ERBA'S FRIENDS ETS | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80005610060 | Casa di Riposo Ospedale Santa Croce | Gestori di Pubblici Servizi | `home_unreachable` |
| 80092060013 | ENDAS PIEMONTE ETS-APS | Gestori di Pubblici Servizi | `not_found_from_home` |
| 83004590028 | U.S.D. Città di Cossato | Gestori di Pubblici Servizi | `not_found_from_home` |
| 84003730011 | Consorzio del Canale Demaniale di Caluso | Gestori di Pubblici Servizi | `not_found_from_home` |
| 94573100016 | FONDAZIONE ITS PROFESSIONALITA' PER LO SVILUPPO DEI SISTEMI ENERGETICI ECOSOSTENIBILI | Gestori di Pubblici Servizi | `home_unreachable` |
| 96092640042 | ISTITUTO TECNICO SUPERIORE AGROALIMENTARE PER IL PIEMONTE | Gestori di Pubblici Servizi | `home_unreachable` |
| 97807770017 | Istituto Tecnico Superiore Turismo e Attività Culturali | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02862420011 | Convitto Statale per Sordomuti | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80005400058 | Istituto Superiore Giobert di Asti | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80005440054 | SCUOLA PRIMARIA - IST. SCOLASTICA I CIRCOLO ASTI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80012920031 | ISTITUTO COMPRENSIVO - ITALO CALVINO GALLIATE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80090950017 | ISTITUTO TECNICO COMMERCIALE - ITC G. SOMMEILLER | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80093100016 | LICEO SCIENTIFICO - G. FERRARIS | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80098950019 | ISTRUZIONE SECONDARIA SUPERIORE - G. GIOLITTI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
