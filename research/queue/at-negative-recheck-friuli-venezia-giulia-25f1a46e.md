# at-negative-recheck-friuli-venezia-giulia-25f1a46e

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-friuli-venezia-giulia-25f1a46e.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-friuli-venezia-giulia-25f1a46e.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80011400936 | Consiglio Provinciale Ordine Consulenti del Lavoro di Pordenone | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80014420303 | Ordine Dei Medici Veterinari della Provincia di Udine | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80021870326 | Consiglio Dei Consulenti del Lavoro della Provincia di Trieste | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80022340329 | Consiglio Territoriale Degli Spedizionieri Doganali di Trieste | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80025930308 | Collegio dei Periti Agrari e dei Periti Agrari della Regione Autonoma Friuli Venezia Giulia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80033890320 | Ordine Medici Veterinari Trieste | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 81007460314 | Ordine Professionale Consulenti del Lavoro Consiglio Provinciale di Gorizia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 84008750303 | Ordine Degli Avvocati di Tolmezzo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 91048600935 | Ordine dei Tecnologi Alimentari della Regione Friuli Venezia Giulia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_from_home` |
| 94055580305 | Collegio Regionale Guide Alpine Friuli Venezia Giulia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 00930530324 | ACEGASAPSAMGA S.p.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 01228710933 | Montagna Leader S.C. A R.L | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02225450309 | Euroleader Soc.Cons.A R.L. | Gestori di Pubblici Servizi | `home_unreachable` |
| 02501740308 | Tavagnacco Nuoto Societa' Sportiva Dilettantistica a R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80004090314 | ISTRUZIONE SECONDARIA SUPERIORE - GABRIELE D'ANNUNZIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80019440322 | ISTITUTO COMPRENSIVO - IST. COMPR. 'ANTONIO BERGAMAS' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82000500304 | ISTITUTO COMPRENSIVO - BUJA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90022720313 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENS. LIVIO VERNI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91021270318 | Istituto Comprensivo Celso Macor | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91021280317 | ISTITUTO COMPRENSIVO - PERCO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91021300313 | Istituto Comprensivo Giovanni Pascoli | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91021440317 | ISTRUZIONE SECONDARIA SUPERIORE - SIMON GREGORCIC (L.SLOVENA) | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 91050750313 | ISTITUTO STATALE D'ISTRUZIONE SUPERIORE "GALILEI-COSSAR" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94071110301 | ISTITUTO COMPRENSIVO - D. ALIGHIERI - SAN PIETRO AL N. | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90179690327 | PROVINCIA DI TRIESTE | Province e loro Consorzi e Associazioni | `no_home_url` |
