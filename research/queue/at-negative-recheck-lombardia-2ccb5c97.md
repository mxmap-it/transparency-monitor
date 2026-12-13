# at-negative-recheck-lombardia-2ccb5c97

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lombardia-2ccb5c97.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lombardia-2ccb5c97.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 93014390178 | ISTITUTO COMPRENSIVO - I.C. BEDIZZOLE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93020720145 | ISTITUTO COMPRENSIVO - I.C. SONDRIO - 'PAESI RETICI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93020740143 | ISTITUTO COMPRENSIVO - I.C. SONDRIO - 'CENTRO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93034920202 | ISTITUTO COMPRENSIVO - I.C. QUISTELLO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93045780165 | Istituto Comprensivo De Amicis Treviglio | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93068650204 | Centro Provinciale Istruzione Degli Adulti Mantova | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93545200151 | ISTITUTO COMPRENSIVO - DON GNOCCHI - ARESE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93546610150 | Istituto Comprensivo Via IV Novembre Cornaredo | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 94030940152 | ISTITUTO COMPRENSIVO - BELLUSCO E MEZZAGO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94033440135 | Ic Rita Levi - Montalcini | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 94033970180 | Istituto Comprensivo di Via Botto | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94502330155 | ISTITUTO TECNICO INDUSTRIALE - CARTESIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94631900159 | Istituto D'Istruzione Superiore Monza | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 95044920122 | ISTITUTO COMPRENSIVO - I.C. PORTO CERESIO 'E.FERMI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 95118660166 | ISTITUTO COMPRENSIVO - SCANZOROSCIATE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 96049770181 | ISTITUTO COMPRENSIVO - I.C. VIA PAVIA - SIZIANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 96067200186 | ISTITUTO COMPRENSIVO DI LANDRIANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97020800153 | Istituto Tecnico Statale per il Turismo A. Gentileschi | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97068290150 | ISTITUTO TECNICO COMMERCIALE - ERASMO DA ROTTERDAM | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 97629430154 | ISTITUTO COMPRENSIVO - I.C.'BREDA'-SESTO SAN GIOVANNI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97698700156 | Cpia 2 Milano | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 98156940177 | ISTITUTO COMPRENSIVO - IC TITO SPERI CENTRO 2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 00182180190 | EROGASMET SPA | Stazioni Appaltanti | `not_found_from_home` |
| 01578670182 | green market s.r.l. | Stazioni Appaltanti | `no_home_url` |
| 01737550069 | milano serravalle engineering | Stazioni Appaltanti | `not_found_from_home` |
