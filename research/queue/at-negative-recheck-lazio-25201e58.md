# at-negative-recheck-lazio-25201e58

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-25201e58.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-25201e58.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 97723990582 | I.R.ASP - Istituti Riuniti Azienda di Servizi alla Persona | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 97961180581 | COMMISSIONE DI GARANZIA DEGLI STATUTI E PER LA TRASPARENZA E IL CONTROLLO DEI RENDICONTI DEI PARTITI POLITICI | Aziende ed Amministrazioni dello Stato ad Ordinamento Autonomo | `not_found_from_home` |
| 18173831001 | Commissario Straordinario Collegamento Stradale Cisterna Valmontone e Relative Opere Connesse | Commissari Straordinari Governativi | `not_found_from_home` |
| 95083740639 | Commissario Liquidatore della gestione commissariale art. 11, comma 18, Legge n. 887 del 1984 | Commissari Straordinari Governativi | `home_unreachable` |
| 95310680632 | COMMISSARIO STRAORDINARIO DEL GOVERNO PER LA ZES CAMPANIA | Commissari Straordinari Governativi | `no_home_url` |
| 96449650587 | Commissario Straordinario per Il Mose | Commissari Straordinari Governativi | `no_home_url` |
| 96484020589 | Commissario Straordinario per la Sicurezza antisismica e il ripristino della funzionalità della A24 e A25 | Commissari Straordinari Governativi | `not_found_from_home` |
| 96519000580 | COMMISSARIO STRAORDINARIO DI GOVERNO PER LA ZES ABRUZZO | Commissari Straordinari Governativi | `no_home_url` |
| 96527300584 | COMMISSARIO STRAORDINARIO DEL GOVERNO PER LA ZONA SPECIALE SICILIA OCCIDENTALE | Commissari Straordinari Governativi | `home_unreachable` |
| 96533760581 | COMMISSARIO STRAORDINARIO DEL GOVERNO DELLA ZES ADRIATICA INTERR. PUGLIA-MOLISE | Commissari Straordinari Governativi | `no_home_url` |
| 96535070583 | COMMISSARIO STRAORDINARIO DEL GOVERNO PER LA ZES IONICA | Commissari Straordinari Governativi | `no_home_url` |
| 96643510587 | Commissario Straordinario del Governo per l'adozione di interventi urgenti connessi al fenomeno della diffusione e proliferazione della specie granchio blu | Commissari Straordinari Governativi | `home_unreachable` |
| 97974240588 | Commissariato Generale di Sezione per La Partecipazione Italiana Ad Expo 2020 Dubai | Commissari Straordinari Governativi | `not_found_from_home` |
| 00088570569 | Comune di Orte | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00092850577 | Consorzio Bassa Sabina Acqua Peschiera | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00109970574 | Comune di Toffia | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00113150577 | Comune di Nespolo | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00113470579 | Comune di Paganico Sabino | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00122520570 | Comune di Borgorose | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00144970597 | Comune di Roccasecca Dei Volsci | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00187570569 | Comune di Graffignano | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00283780609 | Comune di Falvaterra | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00303550602 | Comune di Guarcino | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00689620573 | Consorzio Dei Comuni per Il Museo Territoriale dell'Agro Foronovano | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 01285520571 | Consorzio Sociale Rieti3 | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
