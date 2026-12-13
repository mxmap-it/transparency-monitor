# at-negative-recheck-puglia-74ca47f6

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-puglia-74ca47f6.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-puglia-74ca47f6.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80023470729 | ISTITUTO COMPRENSIVO STATALE 'SAN GIOVANNI BOSCO' - MOLFETTA  (BA) | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80033900715 | DIREZIONE DIDATTICA - S. PIO DECIMO - FOGGIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80034880726 | DIREZIONE DIDATTICA - 3 C.D.'DON LORENZO MILANI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81004320719 | Istituto Comprensivo Don Bosco Battisti Cerignola | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82014360729 | DIREZIONE DIDATTICA - 1 C.D. 'IV NOVEMBRE' - ALTAMURA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82015810722 | ISTITUTO SECONDARIO DI I GRADO - S.M.S. ' PADRE PIO ' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 83002580757 | LICEO SCIENTIFICO - LEONARDO DA VINCI MAGLIE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 83003530728 | DIREZIONE DIDATTICA - 3 C.D.'D'ANNUNZIO' TRANI (BT) | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 84004640714 | ISTRUZIONE SECONDARIA SUPERIORE - RODI GARGANICO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90018450750 | Istituto Comprensivo di Botrugno-Nociglia-San Cassiano-Supersano | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90039140752 | ISTITUTO COMPRENSIVO - MATINO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90042860743 | SCUOLA PRIMO GRADO - SMS G.BIANCO-G.PASCOLI FASANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90044950740 | SCUOLA SECONDARIA I GRADO OSTUNI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90044970748 | Circolo Didattico | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90047460713 | ISTITUTO COMPRENSIVO DON GIUSEPPE PUGLISI - G. PAVONCELLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90060490746 | ISTITUTO COMPRENSIVO PRESIDE LUCIA PALAZZO -SECONDO  | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 90091040726 | Istituto Comprensivo De Amicis | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90091070723 | ISTITUTO COMPRENSIVO - G. BOVIO - CD 'MAZZINI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90091080722 | ISTITUTO COMPRENSIVO - 4 C.D.'A. MARIANO' - S.M. 'FERM | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90101490721 | Istituto Comprensivo Garibaldi Leone | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90121930730 | I.C. DELEDDA - SGBOSCO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90142270736 | ISTRUZIONE SECONDARIA SUPERIORE - QUINTO ORAZIO FLACCO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90229670733 | Istituto Leonardo da Vinci | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90229690731 | Iiss Mauro Perrone | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90235710739 | Istituto Comprensivo Vico De Carolis | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
