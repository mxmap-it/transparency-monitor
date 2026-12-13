# at-negative-recheck-piemonte-086284f2

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 12

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-piemonte-086284f2.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-piemonte-086284f2.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 91030330061 | Unione Comuni Basso Monferrato | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 92036210018 | Unione Collinare Canavesana | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 92041520054 | Comunita' Collinare Alto Astigiano | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 92041840056 | Unione di Comuni Comunita Collinare Colline Alfieri | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 92042030053 | Unione della Comunita' Collinare Monferrato Valle Versa | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 92042180056 | Unione Dei Colli Divini nel Cuore del Monferrato | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 92065180058 | Unione Valli Astigiane | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 92067480050 | Unione dalla Piana Alle Colline | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 93054230045 | Unione Montana Delle Valli Monregalesi | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 94016680020 | Unione Coser Bassa Vercellese | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 94039580025 | Unione Dei Comuni Oltre Sesia | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 94070280014 | Unione di Comuni Lago e Collina | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
