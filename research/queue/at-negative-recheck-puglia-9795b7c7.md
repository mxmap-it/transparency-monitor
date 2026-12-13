# at-negative-recheck-puglia-9795b7c7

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-puglia-9795b7c7.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-puglia-9795b7c7.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 91025660746 | Azienda di Promozione Turistica della Provincia di Brindisi | Agenzie ed Enti per il Turismo | `not_found_from_home` |
| 93049650752 | AZIENDA DI PROMOZIONE TURISTICA PROVINCIA DI LECCE IN LIQUIDAZIONE | Agenzie ed Enti per il Turismo | `no_home_url` |
| 93207540720 | Azienda di Promozione Turistica della Provincia di Bari | Agenzie ed Enti per il Turismo | `not_found_from_home` |
| 93251990722 | Commissario Delegato Emergenza Ambientale nella Regione Puglia Opcm 2450 Del1996 | Altri Enti Locali | `home_unreachable` |
| 93392170721 | Commissario Delegato Ex O.P.C.M. N.3858 del 12.03.2010 | Altri Enti Locali | `not_found_from_home` |
| 90048270731 | AUTORITA' DI SISTEMA PORTUALE DEL MAR IONIO | Autorita' Portuali | `found_from_home` |
| 00565330727 | Ente Ospedaliero Specializzato in Gastroenterologia Istituto Nazionale di Ricovero e Cura a Carattere Scientifico S. de Bellis | Aziende Ospedaliere, Aziende Ospedaliere Universitarie, Policlinici e Istituti di Ricovero e Cura a Carattere Scientifico Pubblici | `not_found_from_home` |
| 00727270720 | Istituto Tumori Giovanni Paolo Ii-irccs-bari | Aziende Ospedaliere, Aziende Ospedaliere Universitarie, Policlinici e Istituti di Ricovero e Cura a Carattere Scientifico Pubblici | `home_unreachable` |
| 02218910715 | Azienda Ospedaliero Universitaria Ospedali Riuniti di Foggia | Aziende Ospedaliere, Aziende Ospedaliere Universitarie, Policlinici e Istituti di Ricovero e Cura a Carattere Scientifico Pubblici | `home_unreachable` |
| 04846410720 | Azienda Ospedaliero Universitaria Consorziale Policlinico di Bari | Aziende Ospedaliere, Aziende Ospedaliere Universitarie, Policlinici e Istituti di Ricovero e Cura a Carattere Scientifico Pubblici | `home_unreachable` |
| 00709690721 | Azienda Pubblica di Servizi alla Persona Opera Pia di Venere | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80001800715 | Ipab Emma e Decio Ripandelli | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 80002630715 | Istituto dell'Addolorata | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 80002890715 | Azienda Pubblica di Servizi alla Persona | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 80005610722 | Azienda Pubblica di Servizi alla Persona Rutigliano | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80006450722 | Asp Romanelli Palmieri | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 80017050727 | Azienda Pubblica di Servizi alla Persona Maria Cristina di Savoia | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 81002190726 | Casa di Riposo Regina Margherita | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 83003050727 | Asp Francesco Testino | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 90248840739 | Azienda Pubblica di Servizi alla Persona di Terra Jonica C.Mondelli A. De Carlo S. Benedetto - Opere Pie Riunite S. Zuccaretti e V. De Cesare | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 91018020718 | Azienda Pubblica di Servizi alla Persona Maria De Peppo Serena e Tito Pellegrino | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 92043170718 | Azienda Pubblica di Servizi alla Persona S.M.A.R. | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 93052290710 | A.S.P. Castriota e Corroppoli | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 94013140713 | Azienda di Servizi alla Persona Maria Cristina di Savoia | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 01647800745 | Azienda Sanitaria Locale di Brindisi | Aziende Sanitarie Locali | `home_unreachable` |
