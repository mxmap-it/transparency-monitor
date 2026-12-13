# at-negative-recheck-piemonte-0eb8de37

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-piemonte-0eb8de37.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-piemonte-0eb8de37.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 00279250047 | Consorzio Acquedotto Benevello - Montelupo Albese - Rodello | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 00428680045 | Comune di Saliceto | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00443980065 | Comune di Denice | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00460690043 | Comune di San Michele Mondovi' | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00539480046 | Comune di Viola | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 01219550058 | Comune di Scurzolengo | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 01399810017 | Comune di Vallo Torinese | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 01991340017 | Comune di Torre Canavese | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 02254350024 | Consorzio Valmastallone Valsesia | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 80003750058 | Comune di Passerano Marmorito | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 80009810039 | Comune di Borgo Ticino | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 83002970016 | Comune di Ala di Stura | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 84502050010 | Comune di Isolabella | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 85501230016 | Comune di Bosconero | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 02701920049 | Associazione Espaci Occitan | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 10195960017 | Comunita' Montana del Pinerolese | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 10202310016 | Comunita Montana Val Chiusella Valle Sacra e Dora Baltea Canavesana | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 83501530014 | Comunita' Montana Alto Canavese | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 90057410020 | Unione Montana Valle Elvo | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 92017490035 | Comunita' Montana Delle Valli dell'Ossola | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 94021760064 | Comunita' Montana Terre del Giarolo | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 97664220015 | Istituto Nazionale di Neuroscienze | Consorzi Interuniversitari di Ricerca | `not_found_from_home` |
| 85006380019 | Consorzio per Il Bacino Imbrifero Montano del Pellice | Consorzi di Bacino Imbrifero Montano | `home_unreachable` |
| 90008060056 | Consorzio Bacino Imbrifero Montano del Bormida Asti | Consorzi di Bacino Imbrifero Montano | `home_unreachable` |
| 92036000062 | Consorzio del Bacino Imbrifero Montano dello Scrivia | Consorzi di Bacino Imbrifero Montano | `no_home_url` |
