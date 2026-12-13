# at-negative-recheck-liguria-1f2bee47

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-liguria-1f2bee47.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-liguria-1f2bee47.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 03861610107 | AR.A.L. - ARENZANO AMBIENTE E LAVORO SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 80005370095 | CASA NOSTRA SIGNORA DI MISERICORDIA A.S.P. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 90014570080 | SE.COM. SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 95058950106 | AGENZIA LIGURIA LAVORO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80002860098 | Ordine Dei Veterinari della Provincia di Savona | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 80003460096 | Ordine degli Ingegneri della Provincia di Savona | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80014590113 | Consiglio Notarile Dei Distretti Riuniti di La Spezia e Massa | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80018690117 | Ordine delle Professioni Infermieristiche della Spezia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80039870102 | Consiglio Territoriale Spedizionieri Doganali della Liguria | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 81001430081 | Ordine Dei Dottori Commercialisti e Degli Esperti Contabili di Sanremo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 81004990081 | Consiglio Notarile Dei Distretti Riuniti di Imperia e Sanremo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 90059100090 | Collegio Regionale Guide Alpine Liguria | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 91017660118 | Collegio dei Periti Industriali e dei Periti Industriali Laureati della Provincia di La Spezia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 91068240117 | Ordine Dei Dottori Commercialisti e Degli Esperti Contabili della Spezia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92011200091 | Consiglio Notarile Distrettuale di Savona | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 92101960091 | Collegio Unico Regionale Dei Periti Agrari e Dei Periti Agrari Laureati della Liguria | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 95027410109 | Ordine dei Geologi della Liguria | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 95204340103 | Ordine Dei Dottori Agronomi e Dottori Forestali della Liguria | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 01240080117 | Ge.Fi.L. S.p.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01783570094 | Acque Pubbliche Savonesi S.c.p.A. | Gestori di Pubblici Servizi | `captcha_challenge` |
| 01965360991 | Iren Acqua S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 81000430116 | FONDAZIONE MANLIO CANEPA ONLUS | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80009470115 | LICEO SCIENTIFICO - L. S. 'ANTONIO PACINOTTI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80011000116 | ISTRUZIONE SECONDARIA SUPERIORE - 'V. CARDARELLI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80016700116 | ISTITUTO COMPRENSIVO - ISA 23 - I.C. LEVANTO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
