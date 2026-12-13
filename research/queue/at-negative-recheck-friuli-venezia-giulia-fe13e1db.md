# at-negative-recheck-friuli-venezia-giulia-fe13e1db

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-friuli-venezia-giulia-fe13e1db.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-friuli-venezia-giulia-fe13e1db.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 91051500311 | PROVINCIA DI GORIZIA | Province e loro Consorzi e Associazioni | `home_unreachable` |
| 94166610306 | PROVINCIA DI UDINE | Province e loro Consorzi e Associazioni | `no_home_url` |
| 01035530318 | A.F.V.G. SECURITY S.R.L. | Stazioni Appaltanti | `not_found_from_home` |
| 02122970300 | UDINE MERCATI S.R.L. | Stazioni Appaltanti | `no_home_url` |
| 90007040315 | Consorzio di Bonifica della Venezia Giulia | Stazioni Appaltanti | `not_found_from_home` |
| 90174530320 | COMITATO ORGANIZZATORE PROGETTO "ART FOR 17 SUSTAINABLE GOALS" | Stazioni Appaltanti | `found_from_home` |
| 80015350327 | Teatro Stabile Sloveno Slovensko Stalno Gledalisce | Teatri Stabili ad Iniziativa Pubblica | `found_not_linked` |
| 90037230316 | Unione Territoriale Intercomunale Carso Isonzo Adriatico | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 94140640304 | Unione Territoriale Intercomunale Collinare | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
