# at-negative-recheck-liguria-236d3509

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 6

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-liguria-236d3509.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-liguria-236d3509.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 90068070102 | Unione Dei Comuni Montani della Valli Graveglia e Sturla - Le Valli dell'Entella | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 90068090100 | Unione di Comuni La Valle del Tempo | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 90088290086 | Unione Dei Comuni Delle Valli Nervia e Roja | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 91084810117 | Unione Dei Comuni della Val di Vara | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 92103830094 | Unione Dei Comuni del Beigua | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 95178870101 | Unione Dei Comuni Montani dell'Alta Val Trebbia | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
