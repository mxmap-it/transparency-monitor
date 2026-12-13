# at-negative-recheck-abruzzo-7b36f2f7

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-abruzzo-7b36f2f7.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-abruzzo-7b36f2f7.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 92009470672 | Collegio Provinciale Delle Ostetriche della Provincia di Teramo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92013060667 | Collegio Regionale Maestri di Sci Abruzzo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 92052890677 | Collegio Dei Periti Agrari e Dei Periti Agrari Laureati Delle Province di Ascoli Piceno - Pescara e Teramo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 93001340665 | Ordine Degli Architetti, Pianificatori, Paesaggisti e Conservatori della Provincia dell'Aquila | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 93040620663 | Comminissione Regionale Disciplina | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 93041830691 | Ordine dei Tecnologi Alimentari della Regione Abruzzo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 01413270669 | Mercurio Service S.p.A. | Gestori di Pubblici Servizi | `found_not_linked` |
| 01522960671 | Ruzzo Reti S.P.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 01671350682 | Società Intercomunale Gas S.p.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01834320689 | Tribuzio Mobility Srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02143800668 | Mercurio Supporto Riscossioni srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02195410697 | Teateservizi Srl | Gestori di Pubblici Servizi | `home_unreachable` |
| 90012310661 | Aciam S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 91012270681 | Consorzio Intercomunale Depurazione Acque Nere Montesilvano-silvi-citta Sant Angelo in Liquidazione | Gestori di Pubblici Servizi | `home_unreachable` |
| 91013670699 | ISTITUTO TECNICO SUPERIORE PER LA MOBILITA' SOSTENIBILE - MOST ACADEMY | Gestori di Pubblici Servizi | `not_found_from_home` |
| 93029380727 | Consorzio Interuniversitario Nazionale per La Bio-oncologia (cinbo) | Gestori di Pubblici Servizi | `captcha_challenge` |
| 80002240697 | DIREZIONE DIDATTICA - CD M. DELLA PORTA GUARDIAGRELE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80005770682 | LICEO SCIENTIFICO - ' L. DA VINCI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 80006370680 | ISTITUTO COMPRENSIVO - I.C. SPOLTORE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 81001840693 | ISTITUTO PROFESSIONALE PER I SERVIZI ALBERGHIERI E RISTORAZIONE - G. MARCHITELLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81005130661 | Liceo Statale B. Croce | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 83001590690 | ISTITUTO TECNICO COMMERCIALE - 'F.PALIZZI' VASTO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90031370696 | Istituto Comprensivo N.1 Lanciano  | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91019970671 | ISTITUTO COMPRENSIVO - I.C. NERETO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91111430681 | IST TEC COMMERCIALE E PER GEOMETRI - I.T.C.G. ' ATERNO - MANTHONE' ' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
