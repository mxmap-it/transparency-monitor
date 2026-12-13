# at-negative-recheck-sicilia-fb8ca396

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sicilia-fb8ca396.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sicilia-fb8ca396.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 97346420827 | Ocdpc N 608 del 15102019 | Commissari Straordinari Governativi | `home_unreachable` |
| 97347890820 | Commissario Delegato Ex Ocdpc 619_2019 | Commissari Straordinari Governativi | `home_unreachable` |
| 97354060820 | Ocdpc713_2020 | Commissari Straordinari Governativi | `not_found_from_home` |
| 97356510822 | COMMISSARIO DELEGATO STRAORDINARIO EMERGENZA COVID-19 - REGIONE SICILIANA | Commissari Straordinari Governativi | `found_not_linked` |
| 97361410828 | OCDPC 789_2021 | Commissari Straordinari Governativi | `not_found_from_home` |
| 97365310826 | OCDPC 853/2022 | Commissari Straordinari Governativi | `not_found_from_home` |
| 97366960827 | OCDPC872_2022 | Commissari Straordinari Governativi | `no_home_url` |
| 97374980825 | OCDPC 976/2023 | Commissari Straordinari Governativi | `not_found_from_home` |
| 97378590828 | OCDPC 1034_2023 | Commissari Straordinari Governativi | `home_unreachable` |
| 97381340823 | OCDPC 1078_2024 | Commissari Straordinari Governativi | `no_home_url` |
| 97382390827 | OCDPC 1084_2024 | Commissari Straordinari Governativi | `no_home_url` |
| 97389830825 | OCDPC 1151 2025 | Commissari Straordinari Governativi | `home_unreachable` |
| 97393420829 | Commissario Delegato ex OCDPC 1180/26 Zona Sicilia  | Commissari Straordinari Governativi | `no_home_url` |
| 00106030836 | Comune di Pace del Mela | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 00136780855 | Comune di Serradifalco | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00415010834 | Comune di Venetico | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 00482350873 | Comune di Santa Venerina | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 00627950827 | Comune di Lercara Friddi | Comuni e loro Consorzi e Associazioni | `found_not_linked` |
| 05540510871 | Associazione Temporanea di Scopo Maguli | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 80004000842 | Comune di Santa Elisabetta | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 82007940818 | Comune di Petrosino | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 87000290830 | Comune di Castelmola | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 96026140820 | Consorzio Madonita per La Legalita' e Lo Sviluppo | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 97203810821 | Unione degli Assessorati alle Politiche Socio Sanitare dell'Istruzione e del Lavoro | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 03076160831 | Consorzio Interuniversitario Scienze Fisiche Applicate | Consorzi Interuniversitari di Ricerca | `not_found_from_home` |
