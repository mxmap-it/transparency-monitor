# at-negative-recheck-piemonte-b37f4760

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-piemonte-b37f4760.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-piemonte-b37f4760.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 02727750040 | Scuola Comunale Professionale a . Lattes - Istituzione del Comune di Cuneo | Altri Enti Locali | `home_unreachable` |
| 80008110027 | Consorzio Utenti Strade Vicinali Villata | Altri Enti Locali | `no_home_url` |
| 83000550034 | Ammistrazione Separata Beni Civici di Druogno Gagnone Orcesco Sagrogno Sasseglio | Altri Enti Locali | `no_home_url` |
| 83000850038 | Amministrazione Separata Beni Civici di Buttogno | Altri Enti Locali | `no_home_url` |
| 94029040014 | Consorzio Strada Rebaude | Altri Enti Locali | `no_home_url` |
| 97584980011 | Fondazione Contrada Torino Onlus | Altri Enti Locali | `home_unreachable` |
| 97834740017 | Commissario di Governo Contro Il Dissesto Idrogeologico Regione Piemonte | Altri Enti Locali | `not_found_from_home` |
| 00428650048 | Ospedale Civile Santo Spirito | Aziende Ospedaliere, Aziende Ospedaliere Universitarie, Policlinici e Istituti di Ricovero e Cura a Carattere Scientifico Pubblici | `no_home_url` |
| 00142440056 | Casa di Soggiorno per Anziani San Giuseppe | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 00466170024 | Asilo Infantile Maria | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 05104240014 | Casa di Riposo Orfanelle | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80003680057 | Asilo Infantile San Damiano D'Asti | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 80003970060 | I.P.A.B. SOGGIORNO BORSALINO CENTRO SERVIZI POLIFUNZIONALE PER LA PERSONA | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80004890051 | Casa di Riposo Citta' di Asti | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80005450053 | Ospedale Ricovero Francesco Arnaldi di Montechiaro D'asti | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80006910048 | Casa di Riposo Ss. Annunziata | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80007180062 | Opera Pia Sticca | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80020120046 | Asilo Infantile Castelletto Busca | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 83008240026 | Casa di Riposo Borsetti Sella Facenda | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 84000360036 | Ipab Casa di Riposo Maurizio Muller | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 84001730062 | Centro Servizi Socio Assistenziali Sanitari Ipab Lercaro | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 92000220019 | Asilo Infantile G. Destefanis | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 09736160012 | Azienda Sanitaria Locale TO4 | Aziende Sanitarie Locali | `home_unreachable` |
| 97901440012 | COMMISSARIO STRAORDINARIO PER LA REALIZZAZIONE DELL'INTERVENTO "LINEA 2 DELLA METROPOLITANA DELLA CITTA' DI TORINO"  | Commissari Straordinari Governativi | `no_home_url` |
| 00192230050 | Comune di Cassinasco | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
