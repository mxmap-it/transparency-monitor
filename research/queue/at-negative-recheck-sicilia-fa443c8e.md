# at-negative-recheck-sicilia-fa443c8e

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sicilia-fa443c8e.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sicilia-fa443c8e.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 97308560826 | Centro Provinciale per L'Istruzione Degli Adulti Cpia Palermo 1 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97326700826 | Istituto Comprensivo Statale G.Vasi Corleone | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 97367880826 | Istituto Comprensivo De Amicis - Da Vinci - Palermo | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 97382140826 | ISTITUTO COMPRENSIVO STATALE CESAREO-SALGARI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 97382250823 | Istituto Comprensivo Statale "Salvatore Traina" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 86000010834 | Conservatorio S. Rosa-asilo Nobile Ceraolo-g.Sciacca Giardina | Istituzioni per l'Alta Formazione Artistica, Musicale e Coreutica - AFAM | `no_home_url` |
| 06411460824 | Ente Parco Dei Monti Sicani | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `not_found_from_home` |
| 90022080817 | PARCO ARCHEOLOGICO DI SELINUNTE, CAVE DI CUSA E PANTELLERIA. | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `home_unreachable` |
| 90032920853 | Parco Archeologico di Gela | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `no_home_url` |
| 91039170815 | Parco Archeologico di Lilibeo-Marsala | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `not_found_from_home` |
| 97219970825 | Ocdpc 37-2013 | Regioni, Province Autonome e loro Consorzi e Associazioni | `no_home_url` |
| 97282640826 | Ocdpc 71-2013 | Regioni, Province Autonome e loro Consorzi e Associazioni | `home_unreachable` |
| 01816320897 | Societa' per La Regolamentazione del Servizio di Gestione Rifiuti S.R.R. A.T.O. Siracusa Provincia | Societa' in Conto Economico Consolidato | `home_unreachable` |
| 02298890845 | Dedalo Ambiente Ag3 Spa in Liquidazione | Societa' in Conto Economico Consolidato | `not_found_from_home` |
| 02490010812 | ASSOCIAZIONE GAC GOLFI DI CASTELLAMMARE E CARINI | Stazioni Appaltanti | `captcha_challenge` |
| 02995940844 | PLATANI MAGAZZOLO AMBIENTE SRL | Stazioni Appaltanti | `home_unreachable` |
| 03101150849 | FONDAZIONE DI PARTECIPAZIONE AGRIGENTO 2025 | Stazioni Appaltanti | `home_unreachable` |
| 03873130839 | EQUITA' URBANA S.P.A. | Stazioni Appaltanti | `not_found_from_home` |
| 06187580821 | Gac Golfo di Termini Imerese Scarl | Stazioni Appaltanti | `not_found_from_home` |
| 80001430877 | ARCIDIOCESI DI CATANIA | Stazioni Appaltanti | `not_found_from_home` |
| 80001770876 | FONDAZIONE CASA DEI BAMBINI SANGIORGIO GUALTIERI | Stazioni Appaltanti | `no_home_url` |
| 90004840873 | DIOCESI DI ACIREALE | Stazioni Appaltanti | `not_found_from_home` |
| 93006850817 | Parrocchia Madonna del Riposo | Stazioni Appaltanti | `home_unreachable` |
| 93007980894 | Arcidiocesi di Siracusa | Stazioni Appaltanti | `not_found_from_home` |
| 97134370820 | consorzio regionale per l'innovazione tecnologica della serricoltura | Stazioni Appaltanti | `home_unreachable` |
