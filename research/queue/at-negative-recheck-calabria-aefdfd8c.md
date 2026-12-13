# at-negative-recheck-calabria-aefdfd8c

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-calabria-aefdfd8c.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-calabria-aefdfd8c.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 94023260782 | ISTITUTO COMPRENSIVO - IC CASSANO JONIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 96012450795 | ISTITUTO COMPRENSIVO - IST COMPRENSIVO DI CESSANITI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 96012630792 | ISTITUTO COMPRENSIVO - I.C.MURMURA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 96012720791 | ISTITUTO COMPRENSIVO - IST. COMPRENSIVO S. COSTANTINO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 96014050791 | ISTITUTO COMPRENSIVO - I.C. I.LARUSSA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 96027580792 | ISTITUTO COMPRENSIVO - I.C. MILETO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 96034270791 | ISTITUTO COMPRENSIVO - I.C. 'PAGANO' NICOTERA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97061260796 | ISTRUZIONE SECONDARIA SUPERIORE - IS 'GIOVANNA DE NOBILI' CATANZARO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97061300790 | ISTITUTO COMPRENSIVO - IC CATANZARO 'M. PRETI' S.MARIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 98008780789 | ISTRUZIONE SECONDARIA SUPERIORE - I.I.S. CASTROLIBERO 'LS-ITCG' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 98094030784 | ISTITUTO COMPRENSIVO - IC SAN MARCO ARGENTANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 98094140781 | ISTITUTO COMPRENSIVO - IC COSENZA I 'ZUMBINI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 98104060789 | IIS ITC-IPA TODARO RENDE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 00179160783 | A.M.A.CO. S.P.A. | Stazioni Appaltanti | `home_unreachable` |
| 00221620784 | PROVINCIA SAN FRANCESCO DI PAOLA DELL'ORDINE DEI MINIMI | Stazioni Appaltanti | `not_found_from_home` |
| 02645260809 | GRUPPO DI AZIONE LOCALE BASSO TIRRENO REGGINO A R.L. | Stazioni Appaltanti | `not_found_from_home` |
| 82000110781 | Consorzio di bonifica integrale dei bacini del tirreno cosentino | Stazioni Appaltanti | `home_unreachable` |
| 91019280808 | FONDAZIONE I.T.S. PEGASUS | Stazioni Appaltanti | `not_found_from_home` |
| 92005730806 | ARCIDIOCESI REGGIO CALABRIA - BOVA | Stazioni Appaltanti | `not_found_from_home` |
| 97006260794 | Arcidiocesi Metropolitana Catanzaro-Squillace | Stazioni Appaltanti | `not_found_from_home` |
| 98010960783 | Diocesi San Marco Argentano-Scalea | Stazioni Appaltanti | `not_found_from_home` |
| 98088910785 | ITS FONDAZIONE MONACO COSENZA | Stazioni Appaltanti | `not_found_from_home` |
| 80002070805 | Azienda Trasporti per l'Area Metropolitana SpA | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 02684350784 | Unione Arberia | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 90033130809 | Unione Dei Comuni della Valle del Torbido | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
