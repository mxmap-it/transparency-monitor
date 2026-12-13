# at-negative-recheck-campania-d48b6dea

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-campania-d48b6dea.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-campania-d48b6dea.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 93103730615 | Scuola Secondario di I Grado Carlo Gallozzi | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93117020615 | Istituto Comprensivo Giacomo Vitale | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 94000440654 | LICEO SCIENTIFICO - LS B.RESCIGNO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94018990617 | Istituto Comprensivo di San Prisco | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94058920631 | ISTITUTO SUPERIORE - I.S. - ITC - IPC - 'TILGHER' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 94076700650 | I Istituto Comprensivo Nocera Inferiore | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94076730657 | IV Istituto Comprensivo Statale di Nocera Inferiore | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94099880638 | Istituto Comprensivo 4 Pestalozzi Sant'Antimo | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94143500638 | ISTITUTO COMPRENSIVO - NA - I.C. BORSELLINO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94156070636 | ISTITUTO SECONDARIO DI I GRADO - VIALE DELLE ACACIE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 95015570617 | Istituto Comprensivo Statale San Leone IX | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 95015600612 | ISTITUTO COMPRENSIVO MATILDE SERAO-E.FERMI CELLOLE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 95146530654 | ISTITUTO COMPRENSIVO CAVA TIRRENI GIOVANNI XXIII | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 95170120638 | ISTITUTO COMPRENSIVO - VOLLA IC SAN GIOVANNI BOSCO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 95170130637 | ISTITUTO COMPRENSIVO - ERCOLANO IC 5 IOVINO SCOTELLARO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 95170360630 | ISTITUTO COMPRENSIVO - NA IC BARACCA VITT.EMANUELE II | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 95170860639 | ISTITUTO COMPRENSIVO - NA IC 68 RODINO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 95182830653 | Istituto Comprensivo Matteo Mari | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 95186890638 | ISTITUTO COMPRENSIVO 53 GIGANTE NEGHELLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 95186900635 | Istituto Comprensivo 42 Circolo Didattico Carafa Salvemini | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 95186920633 | Istituto d'IIstruzione Superiore D'Este Caracciolo | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 95186940631 | T. L. Caro - C.D. 85 Berlingieri | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 95201630654 | ISTITUTO COMPRENSIVO BARRA MARI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 95201680659 | ISTITUTO COMPRENSIVO SAN TOMMASO D'AQUINO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 95317520633 | I.S. "Galiani - da Vinci" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
