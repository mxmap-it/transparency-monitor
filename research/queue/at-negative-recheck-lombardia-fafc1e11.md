# at-negative-recheck-lombardia-fafc1e11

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lombardia-fafc1e11.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lombardia-fafc1e11.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 97513110151 | C.I.Di.S. Consorzio Pubblico Interuniversitario per Il Diritto allo Studio Universitario | Agenzie, Enti e Consorzi Pubblici per il Diritto allo Studio Universitario | `home_unreachable` |
| 80103550150 | Centro Studi per La Programmazione Intercomunale dell'Area Metropolitana | Altri Enti Locali | `home_unreachable` |
| 04137830966 | Asp Istituti Milanesi Martinitt e Stelline e Pio Albergo Trivulzio di Milano | Aziende Pubbliche di Servizi alla Persona | `found_from_home` |
| 00159450204 | Comune di Ponti sul Mincio | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00269750196 | Comune di Olmeneta | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00310260195 | Comune di Torre De' Picenardi | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 00432770139 | Comune di Esino Lario | Comuni e loro Consorzi e Associazioni | `found_not_linked` |
| 00473260180 | Comune di Breme | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00543130165 | Comune di Parzanica | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00548190131 | Comune di Morterone | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 00598500130 | Comune di Parlasco | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00665280137 | Comune di Cusino | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00747990166 | Comune di Brumano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 01848280168 | Consorzio Ambiente Territorio e Servizi | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 02030870154 | Comune di Boffalora Sopra Ticino | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 02253930156 | Comune di Sesto San Giovanni | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 02554940136 | Consorzio Depurazione Acque Reflue Comprensorio Torrente Livescia | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 03611240155 | Comune di Lazzate | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 04415080987 | CONSORZIO FORESTALE ALTA VALLE TROMPIA | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 80000850182 | Comune di Certosa di Pavia | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 80010620120 | Consorzio della Valbossa | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 80101970152 | Consorzio Intercomunale Milanese per L'Edilizia Popolare | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 80137950152 | Comune di Bubbiano | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 83000390209 | Comune di Sabbioneta | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 83001090188 | Comune di Olevano di Lomellina | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
