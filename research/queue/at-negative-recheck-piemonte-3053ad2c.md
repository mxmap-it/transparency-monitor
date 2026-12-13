# at-negative-recheck-piemonte-3053ad2c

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-piemonte-3053ad2c.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-piemonte-3053ad2c.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 95610250011 | UNIONE VALSANGONE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80003240027 | Ordine Professionale Interprovinciale TSRM PSTRP delle Province di Vercelli Biella | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80003340025 | Collegio Dei Periti Agrari e Dei Periti Agrari Laureati Delle Province di Vercelli e di Biella | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80003760065 | Ordine Architetti P.P.C. della Provincia di Alessandria | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80005870052 | Ordine Consulenti del Lavoro della Provincia di Asti | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80009160054 | Ordine Dottori Agronomi e Forestali della Provincia di Asti | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80010300038 | Ordine Degli Ingegneri della Provincia di Novara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80015610035 | Ordine Dei Dottori Agronomi e Dei Dottori Forestali Delle Province di Novara e Vco | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80015870035 | Ordine Dei Consulenti del Lavoro Consiglio Provinciale di Novara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80027070038 | Ordine Dei Periti Industriali e Dei Periti Industriali Laureati della Provincia di Novara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80052860063 | Consiglio Notarile di Alessandria | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80092690017 | Consiglio Provinciale Ordine dei Consulenti del Lavoro di Torino | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 84009560032 | Consiglio Notarile di Verbania | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 84011510041 | Ordine Avvocati di Mondovi' | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 85004760014 | Consiglio dell'Ordine Degli Avvocati di Pinerolo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 90031470025 | Ordine Degli Architetti della Provincia di Biella | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92007980029 | Consiglio Provinciale Ordine Consulenti del Lavoro di Biella | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92015790055 | Collegio Provinciale degli Agrotecnici e degli Agrotecnici Laureati di Asti | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92053220056 | Ordine dei Dottori Commercialisti e degli Esperti Contabili di Asti | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 94008890033 | Collegio Provinciale Dei Periti Agrari e Dei Periti Agrari Laureati di Novara | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 96008930065 | Collegio Provinciale Agrotecnici e Agrotecnici laureati di Alessandria | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 97923240010 | Ordine Interprovinciale dei Dottori Agronomi e dei Dottori Forestali del Piemonte | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 00127030039 | SOCIETA' SUBALPINA DI IMPRESE FERROVIARIE S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01150930053 | G.A.L. Basso Monferrato Astigiano | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01629110030 | Società Trasporti Novaresi srl | Gestori di Pubblici Servizi | `not_found_from_home` |
