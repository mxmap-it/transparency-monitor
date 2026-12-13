# at-negative-recheck-puglia-920c751f

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 8

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-puglia-920c751f.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-puglia-920c751f.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 03379050713 | Unione di Comuni Tavoliere Meridionale | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 03716900752 | Unione dei Comuni Union3 | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 03902170756 | Unione Dei Comuni Terre D'Oriente | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 90020170750 | Unione Dei Comuni Terra di Leuca Bis | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 90029910719 | Unione Dei Cinque Reali Siti | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 90095970720 | Unione di Comuni Aro 2 Barletta Andria Trani | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 90169090736 | Unione Dei Comuni di Crispiano Massafra Statte | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 93067060751 | Unione dei Comuni del Nord Salento | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
