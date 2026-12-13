# at-negative-recheck-lazio-364db50c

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-364db50c.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-364db50c.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 02373400585 | Comune di Gallicano nel Lazio | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 02672190580 | Comune di Civitella San Paolo | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 02846290589 | Comune di Pisoniano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 02850250586 | Comune di Rocca Canterano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 03908900586 | Consorzio Acquedotto Medio Tirreno in Liquidazione | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 80004390599 | Comune di Roccagorga | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 81002150605 | Comune di Acquafondata | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 82006290603 | Comune di Rocca D'Arce | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 86001830586 | Comune di Percile | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 86005370589 | Comune di Montorio Romano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 90011590578 | Consorzio Acquedotto Intercomunale del Peschiera | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 90075000571 | Consorzio Sociale Ri 1 | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 91008130600 | Associazione Intercomunale Valle del Liri | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 93014780584 | Consorzio Trasporto Pubblico Locale | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 96314210582 | UNCEM DELEGAZIONE REGIONALE DEL LAZIO | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 02125960597 | Comunita' dell'Arcipelago Delle Isole Ponziane | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 80005790573 | Comunita Montana Salto Cicolano Zona Vii | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 80007570577 | Comunita' Montana del Turano 8 zona | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 80015930565 | Comunita' Montana Alta Tuscia Laziale | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 86000680586 | Comunita' Montana Monti Sabini-Tiburtini-Cornicolani-Prenestini | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 90030180591 | XXII Comunita' Montana Degli Aurunci e Ausoni - Lenola | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 91009580589 | Comunita' Montana III zona Lazio Monti della Tolfa | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 91071050594 | XVIII Comunita' Montana Area Romana | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 97092360581 | Consorzio Internazionale di Astrofisica Relativistica I.C.R.A. | Consorzi Interuniversitari di Ricerca | `not_found_from_home` |
| 97578350015 | CINFAI - Consorzio Nazionale Interuniversitario Per la Fisica delle Atmosfere e delle Idrosfere | Consorzi Interuniversitari di Ricerca | `not_found_from_home` |
