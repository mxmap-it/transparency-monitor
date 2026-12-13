# at-negative-recheck-sardegna-71a89677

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sardegna-71a89677.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sardegna-71a89677.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80009460900 | Consorzio Strada Vicinale Serra Secca Don Lorenzo | Altri Enti Locali | `no_home_url` |
| 90000790916 | CONSORZIO STRADA VICINALE ZIA ANEDDA BINGIA DE PIRA | Altri Enti Locali | `not_found_from_home` |
| 92047320905 | Consorzio Strada Vicinale Li Curuneddi Tronco B e Sue Diramazioni | Altri Enti Locali | `no_home_url` |
| 92091860905 | Commissario Delegato  Emergenza Dissesto Idrogeologico Bonorva | Altri Enti Locali | `home_unreachable` |
| 92151870901 | Consorzio Unico Obbligatorio Strade Vicinali Comune di Ploaghe | Altri Enti Locali | `found_from_home` |
| 92005870909 | Azienda per la tutela della salute - ATS Sardegna | Aziende Sanitarie Locali | `home_unreachable` |
| 92262490920 | COMMISSARIO DELEGATO OCDPC 721/2020 | Commissari Straordinari Governativi | `not_found_from_home` |
| 96540190582 | Commissario Straordinario del Governo per la ZES Sardegna | Commissari Straordinari Governativi | `no_home_url` |
| 82000900900 | Comune di Arzachena | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 80001350927 | B.I.M. Consorzio Comuni Provincia Cagliari | Consorzi di Bacino Imbrifero Montano | `home_unreachable` |
| 01152360911 | Consorzio del Parco Grazia Deledda | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 91007120917 | Consorzio Sviluppo Cultura e Legalita | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 92148690925 | Consorzio Sentieri del Grano | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 90049200950 | Istituzione Comunale Scuola Civica di Musica Oristano | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `not_found_from_home` |
| 90049210959 | Istituzione Comunale Istituto Arborenze per La Ricerca e La Documentazione sul Giudicato e sul Marchesato | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `not_found_from_home` |
| 92136950927 | Istituzione Scuola Civica di Musica di San Sperate | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `no_home_url` |
| 92261790924 | Museo Archeologico Nazionale di Cagliari | Enti autonomi non presenti in IndicePA | `home_unreachable` |
| 02270290907 | Agenzia Regionale per La Ricerca in Agricoltura - Agris | Enti e Istituzioni di Ricerca Pubblici | `not_found_from_home` |
| 00071030910 | CONSORZIO INDUSTRIALE PROVINCIALE DELL'OGLIASTRA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02073090900 | GE.CAS. GESTIONI CASTELSARDO SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02229500901 | AUTOMOBILE CLUB SASSARI SERVIZI S.R.L. IN SIGLA "ACSS S.R.L." | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02629780921 | ENTE FORESTE DELLA SARDEGNA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02780500928 | CISA SERVICE S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03011440926 | AZIENDA SPECIALE CENTRO SERVIZI PROMOZIONALI PER LE IMPRESE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03033680921 | SOCIETA' PULA SERVIZI E AMBIENTE S.R.L. CON DENOMINAZIONE ABBREVIATA S.PULA S.A. S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
