# at-negative-recheck-sardegna-5e36f75f

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 9

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sardegna-5e36f75f.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sardegna-5e36f75f.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 01844960904 | Soc. Cons. per La Programmazione Negoziata e Lo Sviluppo dell'Anglona a R.L. | Societa' in Conto Economico Consolidato | `home_unreachable` |
| 02919750907 | ECOSYSTEM OF INNOVATION FOR NEXT GENERATION SARDINIA - SOCIETA' CONSORTILE A RESPONSABILITA' LIMITATA | Societa' in Conto Economico Consolidato | `home_unreachable` |
| 01053230916 | Diocesi di Lanusei | Stazioni Appaltanti | `not_found_from_home` |
| 01222000901 | GESTIONI AEROPORTI SARDI S.p.A. | Stazioni Appaltanti | `not_found_from_home` |
| 02077720924 | VILLASERVICE SPA IN  LIQUIDAZIONE | Stazioni Appaltanti | `not_found_from_home` |
| 92110880900 | DIOCESI DI ALGHERO - BOSA | Stazioni Appaltanti | `not_found_from_home` |
| 93003930919 | Diocesi di Nuoro | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 02299430906 | Unione Dei Comuni Alta Gallura | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 93032910916 | Unione Dei Comuni Barbagia | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
