# at-negative-recheck-puglia-b6d34237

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-puglia-b6d34237.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-puglia-b6d34237.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 03972300754 | Raggio di Sole Onlus | Gestori di Pubblici Servizi | `home_unreachable` |
| 05225770725 | Murgia Sviluppo Scarl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 05252210751 | Fondazione Biotech for Life ITS Academy | Gestori di Pubblici Servizi | `not_found_from_home` |
| 05487980723 | Azienda Municipale Igiene Urbana Puglia S.p.a. | Gestori di Pubblici Servizi | `captcha_challenge` |
| 05574180724 | SOAIC SPA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 07105100726 | Istituto Tecnologico Superiore Academy Agroalimentare Puglia (Fondazione ITS Academy AgriPuglia) | Gestori di Pubblici Servizi | `home_unreachable` |
| 07819600722 | Artemedia Srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 08020870724 | IDCERT srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 82001150752 | Consorzio Speciale Bonifica Arneo | Gestori di Pubblici Servizi | `not_found_from_home` |
| 90268660736 | Comitato Organizzatore della XX edizione dei Giochi del Mediterraneo - Taranto 2026 | Gestori di Pubblici Servizi | `not_found_from_home` |
| 90281480732 | NUOVO COMITATO ORGANIZZATORE DELLA XX EDIZIONE DEI GIOCHI DEL MEDITERRANEO TARANTO 2026 | Gestori di Pubblici Servizi | `not_found_from_home` |
| 94099950712 | ITS Apulia Digital Maker | Gestori di Pubblici Servizi | `not_found_from_home` |
| 94115890710 | FONDAZIONE ISTITUTO TECNICO SUPERIORE GREEN ENERGY PUGLIA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80001340746 | ISTRUZIONE SECONDARIA SUPERIORE - IS-V. LILLA - FRANCAVILLA F. | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80002450742 | DIREZIONE DIDATTICA - II CD - GIOV.XXIII - MESAGNE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80003280718 | ISTRUZIONE SECONDARIA SUPERIORE - L.EINAUDI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80006230744 | Istituto Comprensivo Erchie | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80009690738 | Istituto Professionale di Stato F.S. Cabrini | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80010100727 | DIREZIONE DIDATTICA - 1 C.D.'DON PAPPAGALLO' TERLIZZI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80011630730 | Liceo Delle Scienze Umane - Vittorino Da Feltre | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80012300754 | ISTRUZIONE SECONDARIA SUPERIORE - IST.SUP.(LUCIO MODERATO COLUMELLA)-LECCE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80012800753 | ISTITUTO COMPRENSIVO - COPERTINO POLO 4 'G. FALCONE' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80013040730 | DIREZIONE DIDATTICA - XIII CIRCOLO SANDRO PERTINI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 80013640729 | LICEO CLASSICO - FLACCO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80017810757 | ISTITUTO COMPRENSIVO - GALATINA POLO 2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
