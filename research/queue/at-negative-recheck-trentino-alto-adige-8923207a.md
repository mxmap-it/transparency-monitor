# at-negative-recheck-trentino-alto-adige-8923207a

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-trentino-alto-adige-8923207a.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-trentino-alto-adige-8923207a.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 85006480223 | FONDAZIONE GIANNINO E MARIA GALVAGNI | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 98002410227 | CONSORZIO PER IL SERVIZIO DI CUSTODIA FORESTALE BASSA ANAUNIA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02371260221 | Federazione Dottori Agronomi e Dottori Forestali del Trentino Alto Adige | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80012730216 | Ordine Dei Consulenti del Lavoro di Bolzano | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80016920227 | Collegio dei Periti Agrari e dei Periti Agrari Laureati della Provincia di Trento | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80022270211 | Ordine Dei Medici Veterinari della Provincia di Bolzano | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 94042370216 | Ordine Degli Psicologi della Provincia di Bolzano | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `captcha_challenge` |
| 94050130213 | Collegio Provinciale Delle Guide Alpine | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 96032670224 | Collegio Maestri di Sci del Trentino | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 96080940222 | Collegio Degli Agrotecnici Ed Agrotecnici Laureati di Trento e Bolzano | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 00107210221 | CONSORZIO ELETTRICO DI STORO SOC. COOP. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 00124060229 | Consorzio Elettrico Industriale di Stenico S.C | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01081300210 | Suedpla S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01263450213 | Vereinshaus Soc.R.L. | Gestori di Pubblici Servizi | `no_home_url` |
| 01904880224 | Trentino Network S.R.L. | Gestori di Pubblici Servizi | `home_unreachable` |
| 02307490223 | Centro Servizi Condivisi | Gestori di Pubblici Servizi | `home_unreachable` |
| 02430390217 | SAIM - SUDTIROL ALTO ADIGE INFORMATICA MEDICA SRL | Gestori di Pubblici Servizi | `home_unreachable` |
| 02566220212 | Notizario Comunale Appiano Caldaro Srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02689370217 | EDYNA S.r.l. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 08284030155 | Suedtirolgas Spa | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80004830222 | Scuola Materna di Cembra | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80013850211 | Liceo Scientifico ed Istituto Tecnico per le Costruzioni  | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80013870219 | Sozialwissenschaftliches Gymnasium Und Fachoberschule Fuer Tourismus | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80018510224 | Liceo Classico G.Prati | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 80021090214 | Grundschulsprengel Klausen II Circolo di Scuola Elementare Chiusa II | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
