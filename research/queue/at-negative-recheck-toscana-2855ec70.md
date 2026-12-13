# at-negative-recheck-toscana-2855ec70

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-toscana-2855ec70.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-toscana-2855ec70.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80006820510 | ISTRUZIONE SECONDARIA SUPERIORE - GIOVANNI DA CASTIGLIONE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80008010474 | ISTITUTO COMPRENSIVO - 'A. FRANK - CARRADORI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80008770473 | ISTITUTO PROFESSIONALE PER I SERVIZI COMMERCIALI E TURISTICI - LUIGI EINAUDI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80020350486 | Istituto Comprensivo Amerigo Vespucci | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 81001270453 | DIREZIONE DIDATTICA - AULLA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81001870492 | DIREZIONE DIDATTICA - ALIGHIERI DANTE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81002930493 | DIREZIONE DIDATTICA - CD LOC. GHIACCIONI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82002150496 | ISTRUZIONE SECONDARIA SUPERIORE - RAFFAELLO FORESI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82002900494 | ISTITUTO TECNICO COMMERCIALE - G. CERBONI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82012150460 | ISTITUTO COMPRENSIVO - IST.COMPRENSIVO MASSAROSA 2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90001330480 | ISTITUTO SUPERIORE -  CHINO CHINI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90009530495 | Scuola Secondaria Statale Di I Grado Andrea Guardi | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90018360488 | Istituto Comprensivo Scarperia San Piero A Sieve | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90042410499 | ISTITUTO COMPRENSIVO 2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91008100504 | ISTITUTO COMPRENSIVO - I.C. BUONARROTI PONTE A EGOLA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91017110486 | DIREZIONE DIDATTICA - CD FUCECCHIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91017120485 | ISTITUTO COMPRENSIVO - BACCIO DA MONTELUPO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91018620483 | ISTITUTO COMPRENSIVO - IC CERTALDO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91032330457 | ISTITUTO COMPRENSIVO DON FLORINDO BONOMI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92038730468 | ISTITUTO COMPRENSIVO PORCARI MONTECARLO VILLA BASILICA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 92082420511 | Istituto Comprensivo Cortona 1 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92137870496 | Istituto Comprensivo E. Solvay - D. Alighieri | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92144990493 | I.C. DE AMICIS EDMONDO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93003030462 | ISTITUTO COMPRENSIVO - IST.COMPRENSIVO 'G. PUCCINI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93003510455 | ISTITUTO COMPRENSIVO - FLAVIO TORELLO BARACCHINI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
