# at-negative-recheck-toscana-2a375c54

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 14

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-toscana-2a375c54.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-toscana-2a375c54.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 94003260463 | ISTITUTO COMPRENSIVO - IST.COMP. 'MARTIRI DI S.ANNA' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 94004080514 | ISTITUTO COMPRENSIVO - IC 'B.DOVIZI' BIBBIENA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94052770487 | ISTRUZIONE SECONDARIA SUPERIORE - ERNESTO BALDUCCI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94135780487 | ISTITUTO COMPRENSIVO - BARSANTI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80000410508 | Provincia di Pisa | Province e loro Consorzi e Associazioni | `not_found_from_home` |
| 00403110505 | TOSCANA AEROPORTI S.P.A | Stazioni Appaltanti | `not_found_from_home` |
| 01886510468 | Far.Mas S.r.l. | Stazioni Appaltanti | `not_found_from_home` |
| 01958330498 | LA JOHNSON SRL  | Stazioni Appaltanti | `no_home_url` |
| 04477780482 | PARCHEGGI PERETOLA SRL | Stazioni Appaltanti | `home_unreachable` |
| 06521990488 | TOSCANA AEROPORTI ENGINEERING SRL | Stazioni Appaltanti | `not_found_from_home` |
| 80001190463 | Fondazione Istituto di San Ponziano | Stazioni Appaltanti | `not_found_from_home` |
| 80056380530 | consorzio stradale conce ripolo sodi | Stazioni Appaltanti | `no_home_url` |
| 80058290539 | Consorzio Strade Vicinali di Montegiovi | Stazioni Appaltanti | `no_home_url` |
| 92068720462 | ASD ACADEMY LUCCHESE | Stazioni Appaltanti | `no_home_url` |
