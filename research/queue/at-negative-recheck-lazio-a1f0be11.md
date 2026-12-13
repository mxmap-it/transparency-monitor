# at-negative-recheck-lazio-a1f0be11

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-a1f0be11.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-a1f0be11.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80228590586 | ISTITUTO COMPRENSIVO - MILANESI GUIDO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80230610588 | ISTITUTO COMPRENSIVO - I.C. GIOVAN BATTISTA VALENTE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80230830582 | ISTITUTO COMPRENSIVO - TACITO - GUARESCHI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 81003410594 | ISTITUTO ISTRUZIONE SUPERIORE E.FERMI-G. FILANGIERI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 81003890597 | IST PROF PER I SERVIZI ALBERGHIERI E RISTORAZIONE - IPSAR 'CELLETTI' FORMIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81004020608 | LICEO SCIENTIFICO - LICEO SCIENTIFICO 'PELLECCHIA' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 84000920581 | LICEO CLASSICO - MARCO TULLIO CICERONE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 84001300585 | LICEO SCIENTIFICO - BRUNO TOUSCHEK | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 87005210585 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO LEONE XIII | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90012690591 | ISTITUTO COMPRENSIVO - I.C. SCAURI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90027950592 | ISTITUTO OMNICOMPRENSIVO-LICEO SCIENTIFICO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 90048300595 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO ITRI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90049410583 | ISTITUTO SECONDARIO DI I GRADO - UMBERTO NOBILE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 90056680565 | ISTITUTO COMPRENSIVO - IC CAPRAROLA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91026720606 | Istituto Istruzione Superiore Cesare Baronio | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 92013790586 | ISTITUTO COMPRENSIVO - I.C.DI MONTECOMPATRI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 92044120589 | ISTITUTO D'ISTRUZIONE SUPERIORE "M.PANTALEONI-M.BUONARROTI" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 92057050608 | ISTRUZIONE SECONDARIA SUPERIORE - I.I.S. ANTON GIULIO BRAGAGLIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92064620609 | ISTITUTO COMPRENSIVO - I.C. 2^ ANAGNI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92070770604 | I.P.S.S.E.O.A.  M. BUONARROTI FIUGGI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93008700580 | ISTITUTO COMPRENSIVO - I.C. DI OLEVANO ROMANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94005500585 | ISTITUTO COMPRENSIVO - GUIDONIA MONTEC.E.DE FILIPPO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94032530589 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO - ARSOLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 94032540588 | ISTITUTO COMPRENSIVO - IC MONTECELIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94032700588 | ISTITUTO COMPRENSIVO PISONIANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
