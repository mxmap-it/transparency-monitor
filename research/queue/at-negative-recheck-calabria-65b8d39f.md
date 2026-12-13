# at-negative-recheck-calabria-65b8d39f

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 4

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-calabria-65b8d39f.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-calabria-65b8d39f.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 94040370788 | UNIONE DEI COMUNI MONTANI AREE INTERNE ALTO JONIO | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 97087610792 | Unione Dei Comuni dell'Istmo | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 98044810780 | Unione Dei Comuni Pandosia in Liquidazione | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 98053540781 | Unione Dei Casali | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
