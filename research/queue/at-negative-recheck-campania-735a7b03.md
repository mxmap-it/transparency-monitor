# at-negative-recheck-campania-735a7b03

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-campania-735a7b03.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-campania-735a7b03.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80021790656 | Azienda Autonoma Soggiorno e Turismo di Positano | Agenzie ed Enti per il Turismo | `not_found_from_home` |
| 80049880638 | Azienda Autonoma Soggiorno Cura e Turismo di Napoli | Agenzie ed Enti per il Turismo | `not_found_from_home` |
| 03853810657 | Azienda Speciale Angri Eco Servizi | Altri Enti Locali | `not_found_from_home` |
| 90003650638 | Centro Meridionale di Educazione Ambientale | Altri Enti Locali | `not_found_from_home` |
| 92043820627 | Cst Consorzio Sannio.It | Altri Enti Locali | `home_unreachable` |
| 95045450632 | Commissario di Governo Delegato OCDPC 425/2016  | Altri Enti Locali | `not_found_from_home` |
| 95109910638 | Agenzia Regionale Campana Difesa Suolo | Altri Enti Locali | `home_unreachable` |
| 95121100630 | Commissario Straordinario per La Realizzazione dell'Acquedotto Molisano Centrale | Altri Enti Locali | `no_home_url` |
| 95223600636 | Commissario Delegato Ocdpc 298_2015 | Altri Enti Locali | `home_unreachable` |
| 95226520633 | Commissario Straordinario per La Progettazione Affidamento e La Realizzazione Dei Lavori Relativi al Nuovo Depuratore Nell Agglomerato di Mondragone | Altri Enti Locali | `home_unreachable` |
| 95226530632 | Commissario Straordinario per La Progettazione L Affidamento e La Realizzazione Dei Lavori di Adeguamento del Depuratori di Napoli Est | Altri Enti Locali | `home_unreachable` |
| 95258170638 | Universiadi di Napoli 2019 - Struttura Commissariale | Altri Enti Locali | `no_home_url` |
| 94085990631 | Autorita' di Bacino dei Fiumi Liri Garigliano e Volturno | Autorita' di Bacino | `home_unreachable` |
| 10598261211 | SOL.A.R.I.S. (SOLIDARIETA'-ASSISTENZA-RECUPERO-INCLUSIONE-SOCIOSANITA') | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 10856701213 | AZIENDA CONSORTILE WELFARE VESUVIANO | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 82000830636 | Conservatorio Santa Maria della Pieta | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 82011850631 | Fondazione Asilo Infantile Salvatore Ruggiero Ex Ipab | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 00043810621 | Consorzio per L'Amministrazione del Complesso Idrotermale di Telese Terme e di San Salvatore Telesino | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 00254570625 | Comune di Montefalcone di Val Fortore | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00547700658 | Comune di Ottati | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 01034910628 | Consorzio Smaltimento Rifiuti Solidi Urbani Bn1 | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 01971830649 | Consorzio Smaltimento Rifiuti Avellino 1 | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 01974810648 | Consorzio Smaltimento Rifiuti Av2 | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 80011970615 | Comune di Macerata Campania | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 80025630650 | Comune di Positano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
