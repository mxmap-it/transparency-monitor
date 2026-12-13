# at-negative-recheck-campania-9d6d9e32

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-campania-9d6d9e32.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-campania-9d6d9e32.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80001160623 | ISTITUTO COMPRENSIVO - I.C. 'G.B.LUCARELLI' BENEVENTO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80003920628 | Istituto Comprensivo Settembrini | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80007670641 | ISTITUTO COMPRENSIVO - IC 'N. PECORELLI'-PAGO V.LAURO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80008470645 | ISTITUTO COMPRENSIVO - G.TENTINDO- CHIUSANO S.D. | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80010130617 | ISTITUTO COMPRENSIVO PIETRAMELARA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80018330656 | ISTITUTO SUPERIORE - IPSAR MAIORI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80018480634 | ISTITUTO COMPRENSIVO - M. DI PROCIDA - I.C. VESPUCCI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80024060636 | ISTITUTO COMPRENSIVO - NA - I.C. MAROTTA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80024200638 | ISTITUTO COMPRENSIVO - NA - I.C. RISTORI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80024920631 | ISTITUTO COMPRENSIVO - NA IC 71 AGANOOR - MARCONI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80025220635 | DIREZIONE DIDATTICA - NA 54 - SCHERILLO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80025560634 | DIREZIONE DIDATTICA - NA 55 - PISCICELLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80027100637 | ISTITUTO COMPRENSIVO - NA - I.C. CAMPO DEL MORICINO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `captcha_challenge` |
| 80029800630 | DIREZIONE DIDATTICA - QUARTO 1 - CAPOLUOGO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 80033420631 | ISTITUTO SECONDARIO DI I GRADO - LIVIO T.-NAPOLI- | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80035700634 | ISTITUTO COMPRENSIVO - T.GRECO I.C. GIAMPIETRO-ROMANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80038740637 | ISTITUTO COMPRENSIVO - NA - I.C. FIORELLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 80039460631 | ISTITUTO COMPRENSIVO - NA - I.C. MAIURI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 80039900636 | ISTITUTO SECONDARIO DI I GRADO - IACCARINO - ERCOLANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80051540633 | ISTITUTO COMPRENSIVO - NA - I.C. BONGHI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80058820632 | ISTITUTO COMPRENSIVO - NA - I.C. CONFALONIERI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80060990639 | DIREZIONE DIDATTICA - NA 3 - DE AMICIS | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80063340634 | I.S. MARIO PAGANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80097760633 | ISTITUTO COMPRENSIVO - NA - I.C. NAZARETH | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 80101700633 | DIREZIONE DIDATTICA - MARANO 3 - GIANCARLO SIANI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
