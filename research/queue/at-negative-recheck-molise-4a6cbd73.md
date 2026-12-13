# at-negative-recheck-molise-4a6cbd73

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-molise-4a6cbd73.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-molise-4a6cbd73.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 01541820708 | Agenzia Regionale per lo Sviluppo Agricolo Rurale e della Pesca - Arsarp | Agenzie ed Enti Regionali di Sviluppo Agricolo | `not_found_from_home` |
| 80001990946 | Ente Provinciale per il Turismo di Isernia | Agenzie ed Enti per il Turismo | `home_unreachable` |
| 80002310706 | Ente Provinciale per Il Turismo di Campobasso | Agenzie ed Enti per il Turismo | `home_unreachable` |
| 92078330708 | Struttura Commissariale Sisma 2018 | Altri Enti Locali | `not_found_from_home` |
| 92079630700 | Regione Molise - Soggetto Attuatore Coordin. Attivita' Emergenza Sanitaria Covid-19 | Altri Enti Locali | `home_unreachable` |
| 00032020943 | Automobile Club Isernia | Automobile Club Federati ACI | `not_found_from_home` |
| 01741020703 | Camera di Commercio del Molise | Camere di Commercio, Industria, Artigianato e Agricoltura e loro Unioni Regionali | `no_home_url` |
| 92079660707 | Regionemolise Commissario Ricostruzione Post Sisma 2018 | Commissari Straordinari Governativi | `no_home_url` |
| 00070170949 | Comune di Carovilli | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00070360706 | Comune di Montelongo | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 80050690942 | Comune di Pietrabbondante | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 90040160948 | Unione Dei Comuni Montani Volturno Matesina | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 92063420704 | Ali Comunimolisani | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00068120948 | Comunita' Montana Centro Pentria | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 00095030706 | Comunita' Montana Molise Centrale | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 00158690701 | Comunita' Montana Trigno medio Biferno | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 00164950701 | Comunita' Montana del Fortore Molisano | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 80001870940 | Comunita' Montana Volturno | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 82004200703 | Comunita' Montana Trigno Monte Mauro | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 01812280707 | CONSORZIO INTERUNIVERSITARIO PER L'INGEGNERIA E LA MEDICINA | Consorzi Interuniversitari di Ricerca | `not_found_from_home` |
| 01536910704 | Consorzio Occhito | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 90030950944 | Consorzio Asso Mab Alto Molise | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 01524260708 | Ufficio del Soggetto Attuatore O.P.C.M. | Enti Pubblici Non Economici | `home_unreachable` |
| 01749180707 | Ente Regionale per L'Edilizia Sociale | Enti Pubblici Non Economici | `captcha_challenge` |
| 90020740941 | Ambito Territoriale di Caccia Numero 3 di Isernia | Enti Pubblici Non Economici | `not_found_from_home` |
