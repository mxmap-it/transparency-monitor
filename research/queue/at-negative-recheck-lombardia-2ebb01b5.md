# at-negative-recheck-lombardia-2ebb01b5

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 21

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lombardia-2ebb01b5.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lombardia-2ebb01b5.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 96015340183 | FONDAZIONE COLLEGIO UNIVERSITARIO S.CATERINA DA SIENA | Stazioni Appaltanti | `not_found_from_home` |
| 97016560159 | Federazione Italiana Sport del Ghiaccio | Stazioni Appaltanti | `not_found_from_home` |
| 97726610153 | Associazione Milano & Partners | Stazioni Appaltanti | `no_home_url` |
| 97773550153 | WATER ALLIANCE ACQUE DI LOMBARDIA | Stazioni Appaltanti | `not_found_from_home` |
| 03752430961 | GIGAS RETE S.R.L. | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 07063880962 | Lereti S.p.A. | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 13264390157 | Società Ambiente del Sud-Ovest Milanese | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 80102030154 | FAI- FONDO PER L'AMBIENTE ITALIANO ETS | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 01852940194 | UNIONE DEI COMUNI TERRE DEL LINO | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 02352680181 | Unione Comuni Lombarda Terre Viscontee Basso Pavese | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 03239740982 | Unione Dei Comuni della Bassa Valle Camonica | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 03248690988 | Unione Dei Comuni Lombarda Bassa Bresciana Occidentale | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 90004830197 | Unione Lombarda Dei Comuni di Piadena e Drizzona | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 90012490166 | Unione Insieme sul Serio | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 90035580167 | Unione di Comuni Alto Serio | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 91003900189 | Unione di Comuni Lombarda di Lomello e Galliavola | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 93007900181 | Unione Lombarda Valle del Po | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 93057280195 | Unione di Comuni Lombarda Terrae Nobilis | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 93057370194 | Unione di Comuni Lombarda Terre dell'Oglio | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 95021470182 | Agora Unione di Comuni | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 95035200187 | Unione Dei Comuni Lombarda Oltrepo Lombardo | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
