# at-negative-recheck-lazio-6976930c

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-6976930c.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-6976930c.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 97712840582 | ISTITUTO COMPRENSIVO - I.C. VIA FABIOLA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97712940580 | ISTITUTO COMPRENSIVO "NICOLA CALIPARI" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97712960588 | ISTITUTO COMPRENSIVO - I.C. VIA TRIONFALE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97713220586 | Istituto Comprensivo Paolo Stefanelli | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97713370589 | Istituto Comprensivo Sandro Onofri | Istituti di Istruzione Statale di Ogni Ordine e Grado | `captcha_challenge` |
| 97713560585 | ISTITUTO COMPRENSIVO - PIAZZA DE CUPIS | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97713770580 | ISTITUTO COMPRENSIVO - IC VIA P.A. MICHELI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 97714110588 | ISTITUTO COMPRENSIVO - I.C. VIA S.C.DONATI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97714250582 | ISTITUTO COMPRENSIVO - VIA P.R.PIROTTA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 97846570584 | CPIA 2 - Centro Prov.le di Istruzione Adulti - Roma | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 00543100580 | Segretariato Generale della Presidenza della Repubblica | Organi Costituzionali e di Rilievo Costituzionale | `not_found_from_home` |
| 80154430583 | Consiglio Superiore della Magistratura | Organi Costituzionali e di Rilievo Costituzionale | `home_unreachable` |
| 80183130584 | Corte Costituzionale | Organi Costituzionali e di Rilievo Costituzionale | `not_found_from_home` |
| 80442720589 | Senato della Repubblica | Organi Costituzionali e di Rilievo Costituzionale | `not_found_from_home` |
| 02095960601 | Riserva Naturale Delle Antiche Citta di Fregellae e Fabrateria Nova e del Lago di S.Giovanni Incarico | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `home_unreachable` |
| 06351660581 | Parco Regionale Valle del Treja | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `home_unreachable` |
| 90054130571 | Riserva Naturale Montagne della Duchessa | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `not_found_from_home` |
| 92042830601 | RISERVA NATURALE DEL LAGO DI CANTERNO | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `home_unreachable` |
| 97153420589 | Ente Regionale Romanatura | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `not_found_from_home` |
| 97157310588 | Ente Regionale Parco di Veio | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `not_found_from_home` |
| 96446770586 | MINISTERO DELL'UNIVERSITA' E DELLA RICERCA | Presidenza del Consiglio dei Ministri, Ministeri e Avvocatura dello Stato | `captcha_challenge` |
| 96480590585 | Ministero del turismo | Presidenza del Consiglio dei Ministri, Ministeri e Avvocatura dello Stato | `not_found_from_home` |
| 01633570609 | Provincia di Frosinone | Province e loro Consorzi e Associazioni | `not_found_from_home` |
| 96184870580 | Cisis Centro Interregionale per I Sistemi Informatici Geografici e Statistici | Regioni, Province Autonome e loro Consorzi e Associazioni | `home_unreachable` |
| 02298270600 | Aeroporto di Frosinone Spa - in Liquidazione | Societa' in Conto Economico Consolidato | `no_home_url` |
