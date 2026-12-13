# at-negative-recheck-molise-441c20fb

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-molise-441c20fb.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-molise-441c20fb.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 00090190703 | CONS.PER LO SVIL.IND.(COSIB) | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 82000710705 | CONS DI BONIFICA DESTRA TRIGNO E BASSO BIFERNO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 80007760707 | Ordine Dei Veterinari Provincia di Campobasso | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_not_linked` |
| 80050880949 | Collegio Dei Geometri e Dei Geometri Laureati della Provincia di Isernia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 90008140940 | Ordine Dei Medici chirurghi e degli Odontoiatri della provincia di Isernia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 90013920948 | Ordine Degli Architetti Paesaggisti Pianificatori e Conservatori  della Provincia di Isernia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 91038340708 | Ordine dei Dottori Commercialisti e degli Esperti Contabili di Larino | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92001190708 | Ordine Architetti,Pianificatori, Paesaggisti e Conservatori di Campobasso | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92026640703 | Ordine Dei Dottori Agronomi e Dei Dottori Forestali della Provincia di Campobasso Ed Isernia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92026860707 | Collegio Interprovinciale Degli Agrotecnici e Degli Agrotecnici Laureati di Campobasso e Isernia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 92043090700 | Ordine dei Tecnologi Alimentari della Regione Molise | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92051000708 | Ordine dei Tecnici Sanitari di Radiologia Medica e delle Professioni Sanitarie Tecniche, della Riabilitazione e della Prevenzione di Campobasso-Isernia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 00938610706 | Consorzio di Bonifica Integrale Larinese | Gestori di Pubblici Servizi | `home_unreachable` |
| 06234641006 | DAP ORGANISMO DI ATTESTAZIONE S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 90051570944 | UNINEUROMED - NEUROMED MEDITERRANEAN UNIVERSITY OF SCIENCES AND TECHNOLOGIES | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80001240706 | ISTITUTO COMPRENSIVO - BARANELLO 'G. BARONE' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80001820705 | ISTITUTO COMPRENSIVO "ALIGHIERI-JOVINE" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80003030949 | Istituto Omnicomprensivo G.N. D'Agnillo - Molise Altissimo | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80003730704 | Istituto D'Istruzione Secondaria Superiore Pilla | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91055140700 | Istituto Comprensivo Schweitzer | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 93000190707 | ISTRUZIONE SECONDARIA SUPERIORE - BOIANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 00875480709 | Molise Verso Il 2000 Scrl | Stazioni Appaltanti | `not_found_from_home` |
| 00824640940 | Unione Dei Comuni dell'Alto Volturno | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 90026200940 | Unione Dei Comuni Pentri | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 91051640703 | Unione Dei Comuni Montani Castello di Gerione | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
