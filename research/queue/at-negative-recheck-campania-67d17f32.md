# at-negative-recheck-campania-67d17f32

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-campania-67d17f32.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-campania-67d17f32.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 95017470659 | Parrocchia San Nicola di Bari in Prepezzano | Stazioni Appaltanti | `not_found_from_home` |
| 95045210630 | Fondazione Morra Greco ETS | Stazioni Appaltanti | `not_found_from_home` |
| 95092950658 | Fondazione Universitaria dell'Università di Salerno | Stazioni Appaltanti | `found_from_home` |
| 95195090659 | Fondazione Serics Security and Rights in Cyber Space, | Stazioni Appaltanti | `found_from_home` |
| 07645021218 | Prima Vera srl | Stazioni Appaltanti Gestori di Pubblici Servizi | `found_not_linked` |
| 02378620641 | Unione Dei Comuni Antico Clanis | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 02595250644 | Unione Dei Comuni Medio Calore | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 02910310644 | UNIONE DEI COMUNI DEL BAIANESE - ALTO CLANIS  | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 03582810614 | Progetto Laocoonte Scpa | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 04556760652 | Unione Dei Comuni dell'Irno | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 04697910612 | DISTRETTO REGIO DI CASERTA C01 | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 90014500640 | Unione Dei Comune Terre dell'Ufita | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 90017880643 | Unione Dei Comuni Terra di Mezzo | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 93047950618 | Unione Dei Comuni Area Caserta Sud-ovest | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
