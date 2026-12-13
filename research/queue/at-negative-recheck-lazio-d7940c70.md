# at-negative-recheck-lazio-d7940c70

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-d7940c70.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-d7940c70.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 17579021001 | CD-Servizi S.p.a. | Stazioni Appaltanti | `not_found_from_home` |
| 80034880411 | Gestione Commissariale Fondo Buonuscita per i lavoratori di Poste Italiane | Stazioni Appaltanti | `not_found_from_home` |
| 80063130159 | Federazione Italiana di Tiro con l'Arco | Stazioni Appaltanti | `not_found_from_home` |
| 82004680581 | Consorzio di Lavinio S. Olivo S. Anastasio | Stazioni Appaltanti | `home_unreachable` |
| 91094750592 | FONDAZIONE TORRECCHIA VECCHIA | Stazioni Appaltanti | `not_found_from_home` |
| 91112840599 | BIO CAMPUS | Stazioni Appaltanti | `no_home_url` |
| 96197870585 | FEDERAZIONE ITALIANA BADMINTON | Stazioni Appaltanti | `not_found_from_home` |
| 96534030588 | Fondazione Rome Technopole | Stazioni Appaltanti | `no_home_url` |
| 97141810586 | FONDIRIGENTI GIUSEPPE TALIERCIO | Stazioni Appaltanti | `not_found_from_home` |
| 97216030581 | FORMA.TEMP | Stazioni Appaltanti | `not_found_from_home` |
| 97246820589 | Fon.Coop | Stazioni Appaltanti | `not_found_from_home` |
| 97269410581 | Ente di Mutua Assistenza per i Professionisti Italiani | Stazioni Appaltanti | `not_found_from_home` |
| 97278470584 | Fondimpresa | Stazioni Appaltanti | `not_found_from_home` |
| 97287490581 | FONDIR - FONDO PARITETICO INTERPROFESSIONALE NAZIONALE PER LA FORMAZIONE CONTINUA DEI DIRIGENTI DEL TERZIARIO | Stazioni Appaltanti | `not_found_from_home` |
| 97296280585 | fonter | Stazioni Appaltanti | `home_unreachable` |
| 97480420583 | Ambito Territoriale Caccia Roma 2 | Stazioni Appaltanti | `not_found_from_home` |
| 97516290588 | Fondo Formazione Italia - FondItalia | Stazioni Appaltanti | `home_unreachable` |
| 02267050603 | ACEA ATO5 SPA | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 02620290607 | Consorzio Interuniversitario Nazionale per Energia e Sistemi Elettrici | Stazioni Appaltanti Gestori di Pubblici Servizi | `found_not_linked` |
| 06341981006 | Atac Spa Azienda per La Mobilita' | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 08645111009 | Uirnet Spa | Stazioni Appaltanti Gestori di Pubblici Servizi | `home_unreachable` |
| 91168270592 | CONSORZIO DI BONIFICA LAZIO SUD OVEST | Stazioni Appaltanti Gestori di Pubblici Servizi | `no_home_url` |
| 97275180582 | Fondo For.Te. - Fondo Paritetico Interprofessionale Nazionale per la Formazione Continua del Terziario | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 00924680572 | Unione Comuni della Val D'Aia | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 02203720608 | Unione Dei Comuni della Valle di Comino | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
