# at-negative-recheck-sardegna-9373af42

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sardegna-9373af42.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sardegna-9373af42.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80000810913 | Ordine Interprovinciale Dei Farmacisti di Nuoro e Ogliastra | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80002770909 | Consorzio Ordini e Collegi Professionali | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80004770907 | Ordine dei Medici Veterinari della Provincia di Sassari | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80005390903 | Consiglio Notarile Dei Distretti Riuniti di Sassari, Nuoro e Tempio Pausania | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80007420914 | Consiglio Provinciale Ordine dei Consulenti del Lavoro di Nuoro | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80008960900 | Consiglio dell'Ordine Forense di Sassari | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80009410913 | Collegio Periti Agrari Nuoro | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80009890924 | Consiglio Notarile di Cagliari | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80017200926 | Consiglio Provinciale dell'Ordine Dei Consulenti del Lavoro di Cagliari | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80033680952 | Ordine Consulenti del Lavoro Oristano | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 90008510951 | Collegio Interprovinciale Degli Agrotecnici e Degli Agrotecnici Laureati di Or Ca Ci Vs | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92016180900 | Ordine delle professioni infermieristiche di Sassari | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92019920906 | Collegio Interprovinciale Degli Agrotecnici e Degli Agrotecnici Laureati Sassari Nuoro | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92025960904 | Ordine dei Tecnici Sanitari di Radiologia Medica e delle Professioni Sanitarie Tecniche, della Riabilitazione e della Prevenzione delle Province di Sassari Olbia/Tempio | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92106780908 | Ordine dei Dottori Commercialisti e degli Esperti Contabili di Sassari | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 93008950912 | Collegio Provinciale Tecnici Sanitari di Radiologia Medica di Nuoro | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 00243110921 | Consorzio di Bonifica del Basso Sulics | Gestori di Pubblici Servizi | `home_unreachable` |
| 01418660906 | Centro Culturale Sardo S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02320150903 | ARCHIVIO MARIO CERVO - ASSOCIAZIONE CULTURALE | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02372360905 | LOGUDORO SERVIZI UNIPERSONALE SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80000220923 | SCUOLALAETITIA MARIA DIANA DI DONATELLA E ANNA MARIA DIANA & C SNC | Gestori di Pubblici Servizi | `not_found_from_home` |
| 93040180916 | Fondazione Its Efficienza Energetica Sardegna | Gestori di Pubblici Servizi | `home_unreachable` |
| 01343680912 | ISTITUTO STATALE DI ISTRUZIONE SUPERIORE "G. A. PISCHEDDA" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80003280924 | ISTITUTO SECONDARIO DI I GRADO - CAPOTERRA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80004810919 | LICEO CLASSICO - GIORGIO ASPRONI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
