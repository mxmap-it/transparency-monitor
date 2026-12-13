# at-negative-recheck-basilicata-822eb846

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-basilicata-822eb846.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-basilicata-822eb846.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80004720761 | Ordine Dei Dottori Agronomi e Dei Dottori Forestali della Provincia di Potenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80005930765 | Ordine Dei Medici Veterinari della Provincia di Potenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80006090775 | Collegio dei Periti Industriali e dei Periti Industriali Laureati della Provincia di Matera | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 96009340769 | Ordine dei Dottori Commercialisti e degli Esperti Contabili di Potenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 96080960766 | Federazione Degli Ordini Dei Dottori Agronomi e Dei Dottori Forestali della Basilicata | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 00085330769 | I.L.V.C. (IMPIANTI ELETTRICI) S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 00451920771 | I.B.S. Informatica Basilicata Sistemi s.r.l. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01598550760 | NERULUM SERVICE SRL  | Gestori di Pubblici Servizi | `no_home_url` |
| 02130120765 | Appconsulting srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 90004740776 | AMBITO TERRITORIALE DI CACCIA "B" PROVINCIA DI MATERA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 93007360766 | Ambito Territoriale di Caccia n.1 - Potenza | Gestori di Pubblici Servizi | `home_unreachable` |
| 93021920777 | COMITATO DI GESTIONE AMBITO TERRITORIALE DI CACCIA "A" MATERA | Gestori di Pubblici Servizi | `home_unreachable` |
| 96025930767 | COMITATO DI GESTIONE AMBITO TERRITORIALE DI CACCIA N.2 POTENZA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 96090170760 | ISTITUTO TECNOLOGICO SUPERIORE PER L'EFFICIENZA ENERGETICA/ENERGIA (ITS ACADEMY) | Gestori di Pubblici Servizi | `home_unreachable` |
| 80004870764 | ISTITUTO D'ARTE - ISTITUTO STATALE D'ARTE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80004970762 | ISTITUTO COMPRENSIVO - 'L.DA VINCI' TRAMUTOLA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81002070779 | Istituto Istruzione Superiore - 'E. Fermi' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82001110764 | ISTITUTO COMPRENSIVO - CASTRONUOVO S. ARCANGELO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82002360772 | ISTITUTO COMPRENSIVO - IC ALBINO PIERRO TURSI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 83000090775 | ISTRUZIONE SECONDARIA SUPERIORE - 'FELICE ALDERISIO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 83000510764 | ISTRUZIONE SECONDARIA SUPERIORE - ISTITUTO D'ISTRUZIONE SUP.'F. DE SARLO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 83001390760 | ISTITUTO COMPRENSIVO - 'B. CROCE' LATRONICO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 91002140761 | ISTRUZIONE SECONDARIA SUPERIORE - RUGGERO DI LAURIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 93026620760 | ISTITUTO DI ISTRUZIONE GASPARRINI RIGHETTI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93029010779 | Istituto Comprensivo Statale - Irsina (MT) | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
