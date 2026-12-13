# at-negative-recheck-veneto-541a524e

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-veneto-541a524e.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-veneto-541a524e.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 83000930293 | ISTRUZIONE SECONDARIA SUPERIORE - ISTITUTO D'ARTE 'BRUNO MUNARI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 84003840273 | ISTITUTO COMPRENSIVO - ANGELO RONCALLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 85001410241 | ISTITUTO COMPRENSIVO - IC RECOARO TERME 'FLORIANI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 90001050286 | ISTITUTO COMPRENSIVO STATALE TOMBOLO E GALLIERA VENETA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90001990267 | ISTRUZIONE SECONDARIA SUPERIORE - I.S.I.S. FLORENCE NIGHTINGALE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90009240244 | ISTRUZIONE SECONDARIA SUPERIORE - IS 'S. CECCATO' MONTECCHIO M. | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90009730293 | ISTITUTO COMPRENSIVO - LOREO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90014340245 | ISTITUTO COMPRENSIVO - IC 2 ARZIGNANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90108050270 | ISTITUTO COMPRENSIVO - I.C. A. MARTINI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90164460272 | Istituto Comprensivo Luigi Nono Mira | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91007980294 | ISTITUTO COMPRENSIVO - LENDINARA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91020290275 | ISTITUTO COMPRENSIVO -  I.C. CHIOGGIA 1 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 91035310266 | Istituto Comprensivo Statale Conegliano 1 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91044380268 | Istituto Superiore Galilei | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92002080247 | ISTRUZIONE SECONDARIA SUPERIORE - IS 'MARTINI' SCHIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92011600233 | ISTITUTO COMPRENSIVO - IC SAN GIOVANNI ILARIONE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92012580244 | ISTITUTO COMPRENSIVO - IC SANTORSO 'G.B.CIPANI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92016270263 | ISTRUZIONE SECONDARIA SUPERIORE - IS VERDI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92052090260 | ISTITUTO SUPERIORE BARSANTI-GALILEI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92199620284 | ISTITUTO COMPRENSIVO - IV DI PADOVA 'ROSMINI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93002460264 | ISTITUTO D'ARTE - IA BRUNO MUNARI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93019650295 | Istituto Comprensivo Costa di Rovigo-Fratta Polesine | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93028770290 | ISTRUZIONE SECONDARIA SUPERIORE - I.I.S. 'DE AMICIS' - ROVIGO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93136320236 | ISTITUTO COMPRENSIVO - IC SOMMACAMPAGNA ' D.MILANI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93185230237 | ISTITUTO COMPRENSIVO VR 10 - 11 BORGO ROMA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
