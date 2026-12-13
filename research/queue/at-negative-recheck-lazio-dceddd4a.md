# at-negative-recheck-lazio-dceddd4a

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-dceddd4a.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-dceddd4a.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 90054570586 | Associazione Centro Ricerche e Attivita Onlus | Gestori di Pubblici Servizi | `not_found_from_home` |
| 90096940565 | Fondazione ITS Agroalimentare | Gestori di Pubblici Servizi | `home_unreachable` |
| 90097600564 | Istituto Tecnico Superiore per le Nuove Tecnologie peri l Made in Italy nel Settore dei Servizi alle Imprese | Gestori di Pubblici Servizi | `no_home_url` |
| 92083390606 | FONDAZIONE ISTITUTO TECNICO SUPERIORE MECCATRONICO DEL LAZIO | Gestori di Pubblici Servizi | `not_found_from_home` |
| 93002970585 | Cep S.P.A - Consorzio Enti Pubblici - | Gestori di Pubblici Servizi | `not_found_from_home` |
| 96151860580 | Consorzio Interuniversitario Nazionale per L'Ingegneria Delle Georisorse | Gestori di Pubblici Servizi | `not_found_from_home` |
| 96531160586 | Fondazione Istituto Tecnico Superiore Maria Gaetana Agnesi Tech & Innovation Academy | Gestori di Pubblici Servizi | `not_found_from_home` |
| 96534350580 | ITS ECO STEM GENERATION | Gestori di Pubblici Servizi | `not_found_from_home` |
| 96553340587 | FONDAZIONE CONTATTO | Gestori di Pubblici Servizi | `home_unreachable` |
| 97612860581 | ISTITUTO TECNICO SUPERIORE PER LE TECNOLOGIE INNOVATIVE PER I BENI E LE ATTIVITA' CULTURALI - TURISMO | Gestori di Pubblici Servizi | `not_found_from_home` |
| 97962900581 | Saint Camillus International University of Health Sciences | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80004300598 | ISTITUTO COMPRENSIVO - G.GIULIANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80005530599 | LICEO SCIENTIFICO - LS G. B. GRASSI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80005890605 | ISTITUTO TECNICO INDUSTRIALE - I.T.I.S. M.O.V.M. DON MOROSINI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80007870597 | ISTITUTO COMPRENSIVO - DON MILANI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80012690576 | ISTITUTO COMPRENSIVO - CASPERIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80019410564 | ISTITUTO COMPRENSIVO - BASSANO ROMANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80196290581 | ISTITUTO TECNICO COMMERCIALE - PAOLO TOSCANELLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80198930580 | DIREZIONE DIDATTICA - CIAMPINO I - V. BACHELET | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80200130583 | LICEO SCIENTIFICO - VITO VOLTERRA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80201230580 | ISTITUTO SUPERIORE -  VIA DELLA VASCA NAVALE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `captcha_challenge` |
| 80203790581 | ISTITUTO MAGISTRALE - MARGHERITA DI SAVOIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80209830589 | LICEO SCIENTIFICO - IGNAZIO VIAN | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80211390580 | ISTRUZIONE SECONDARIA SUPERIORE - IS LEOPOLDO PIRELLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80223210586 | ISTITUTO SUPERIORE -  VICOLO DEL CASAL LUMBROSO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
