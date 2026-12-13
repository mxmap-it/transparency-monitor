# at-negative-recheck-piemonte-fe6d220d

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-piemonte-fe6d220d.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-piemonte-fe6d220d.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 81002420032 | ISTITUTO SUPERIORE - IS 'MAGGIA' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 81024080020 | ISTITUTO TECNICO INDUSTRIALE - Q. SELLA - ITI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82002290045 | LICEO SCIENTIFICO - BRA 'G.GIOLITTI-G.B.GANDINO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82003170022 | ISTRUZIONE SECONDARIA SUPERIORE - VINCENZO LANCIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 82003520069 | ISTITUTO COMPRENSIVO - VIGNALE MONFERRATO 'F.MEZZADRA' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82504010016 | ISTITUTO COMPRENSIVO - I.C. BRANDIZZO - RODARI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82506520012 | LICEO SCIENTIFICO - I. NEWTON | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 83001790035 | ISTITUTO SECONDARIO DI I GRADO - SCUOLA MEDIA STATALE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 83003610041 | Istituto Comprensivo Centallo Villafalletto | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 86004550041 | ISTITUTO COMPRENSIVO - 'CAVALLERMAGGIORE' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 86011330015 | ISTRUZIONE SECONDARIA SUPERIORE - O. ROMERO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90066370041 | ISTITUTO COMPRENSIVO NEIVE - SANTO STEFANO BELBO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90066380040 | Istituto Comprensivo Alba Centro Storico e Mussotto | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90067580028 | I.I.S. Gae Aulenti | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91032760067 | Ascanio Sobrero | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91037460010 | Istituto di Istruzione Superiore Newton-Ubertini | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92013930042 | ISTITUTO COMPRENSIVO - IC BENE VAGIENNA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92017990026 | Istituto Comprensivo di Valdengo | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92028650015 | ISTITUTO COMPRENSIVO - I.C. - BALANGERO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92040320050 | ISTRUZIONE SECONDARIA SUPERIORE - VITTORIO ALFIERI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92040360056 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92066270056 | Centro Provinciale Istruzione Adulti Asti | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 92522690012 | Istituto Comprensivo di Castellamonte | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93005210021 | ISTITUTO COMPRENSIVO - S.IGNAZIO DA SANTHIA'-SANTHIA' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93034210042 | ISTITUTO COMPRENSIVO - 'DOGLIANI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
