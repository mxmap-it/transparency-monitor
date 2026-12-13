# at-negative-recheck-lombardia-dd816fbb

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lombardia-dd816fbb.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lombardia-dd816fbb.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 92529380153 | AZIENDA LOMBARDA PER L'EDILIZIA RESIDENZIALE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 94613920159 | TECNOMED - FONDAZIONE DELL'UNIVERSITA' DEGLI STUDI DI MILANO - BICOCCA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 96017060177 | CONSORZIO POLIZIA MUNICIPALE VALLE SABBIA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 98002670176 | TUTELA AMBIENTALE DEL SEBINO S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 98096890177 | CONSORZIO FORESTALE DEL SEBINO BRESCIANO - SEBINFO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80005740180 | Albo Consulenti del Lavoro di Pavia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80011300136 | Ordine Consulenti del Lavoro Como | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80016300123 | Ordine degli Ingegneri della Provincia di Varese | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80016900203 | Collegio Delle Ostetriche della Provincia di Mantova | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80028610204 | Ordine Dei Dottori Agronomi e Dei Dottori Forestali della Provincia di Mantova | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80029970201 | Collegio Dei Periti Industriali e Dei Periti Industriali Laureati della Provincia di Mantova | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92017950137 | Ordine Consulenti del Lavoro Consiglio Provinciale di Lecco | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92525600158 | Collegio Provinciale Geometri e Geometri Laureati di Lodi | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92531080155 | Ordine Degli Architetti Pianificatori Paesaggisti e Conservatori della Provincia di Lodi | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 93001030142 | ORDINE DEI PERITI INDUSTRIALI E DEI PERITI INDUSTRIALI LAUREATI DELLA PROVINCIA DI SONDRIO | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 93001930200 | Ordine Dei Chimici della Provincia di Mantova | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 93008980208 | Collegio Degli Agrotecnici e Degli Agrotecnici Laureati della Provincia di Mantova | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 94609570158 | Ordine dei Dottori Commercialisti e degli Esperti Contabili di Monza e della Brianza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 95001140177 | Collegio Interprovinciale Degli Agrotecnici e Degli Agrotecnici Laureati di Brescia Bergamo Como Lecco e Sondrio | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 95119870137 | ORDINE DELLA PROFESSIONE DI OSTETRICA INTERPROVINCIALE DI COMO LECCO E SONDRIO | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 96055880189 | Ordine dei Dottori Commercialisti e degli Esperti Contabili di Pavia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 97083160156 | Collegio Interprovinciale Agrotecnici e Agrotecnici Laureati di Milano, Lodi, Monza e Brianza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 97134770151 | Ordine degli Psicologi della Regione Lombardia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `captcha_challenge` |
| 97165140159 | Collegio Regionale Guide Alpine Lombardia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `found_from_home` |
| 97576100016 | Collegio Nazionale Guide Alpine Italiane | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `captcha_challenge` |
