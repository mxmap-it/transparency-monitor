# at-negative-recheck-campania-39fcc062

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-campania-39fcc062.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-campania-39fcc062.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 92018460623 | IST PROF PER I SERVIZI ALBERGHIERI E RIS - IPSAR 'LE STREGHE' BENEVENTO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 92019730636 | DIREZIONE DIDATTICA - NOLA 2 - SANSEVERINO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92019830634 | DIREZIONE DIDATTICA - S.GIUSEPPE VES. 2 - | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 92029070627 | ISTITUTO COMPRENSIVO - IC 'DE FILIPPO' MORCONE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 92029130629 | ISTITUTO COMPRENSIVO - I.C. VITULANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 92029230627 | ISTITUTO COMPRENSIVO - IC 'F.DE SANCTIS' MOIANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92044650635 | ISTITUTO SUPERIORE SAVIANO MARIGLIANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92046250640 | ISTITUTO COMPRENSIVO - I.C. DON LORENZO MILANI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92057600626 | ISTITUTO SUPERIORE - I.S. 'PALMIERI-RAMPONE-POLO' BENEVENTO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92057610625 | ISTITUTO COMPRENSIVO - I.C. 'S. ANGELO A SASSO' BN | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92057630623 | ISTITUTO COMPRENSIVO 1 MONTESARCHIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92071280637 | ISTITUTO SUPERIORE MASULLO-THETI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92075710639 | IC ISTITUTO COMPRENSIVO BRUSCIANO CAPOLUOGO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 92097180647 | Istituto Comprensivo E.Cocchia-F.Scandone | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92097210642 | Istituto Superiore A. Amatucci | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92121250648 | ISTITUTO COMPRENSIVO STATALE GIOVANNI XXIII DI MONTEFALCIONE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93006830637 | ISTITUTO COMPRENSIVO ARZANO IC 3 KAROL WOITYLA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93023970655 | ISTITUTO COMPRENSIVO - IST. COMPR. ROFRANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 93025430658 | Istituto Comprensivo Statale Santa Marina-policastro | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93030180652 | Istituto Comprensivo Pollica G. Patroni | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93053280637 | ISTITUTO COMPRENSIVO - CAIVANO IC 3 PARCO VERDE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 93060490633 | Istituto Comprensivo Casavatore 1 B.Croce | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93092820633 | IC 4 FALCONE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93092830632 | I.C. 3 CATULLO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 93092840631 | Istituto Comprensivo 2 Ponte Omero | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
