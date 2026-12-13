# at-negative-recheck-lombardia-01126730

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lombardia-01126730.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lombardia-01126730.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 95243890167 | COORDINAMENTO VOLONTARIATO PROTEZIONE CIVILE BERGAMO ODV | Gestori di Pubblici Servizi | `not_found_from_home` |
| 95251890166 | Fondazione Istituto Tecnico Superiore per il Made in Italy Leonardo Academy | Gestori di Pubblici Servizi | `not_found_from_home` |
| 97230720159 | Azienda Trasporti Milanesi | Gestori di Pubblici Servizi | `not_found_from_home` |
| 97685270155 | Fondazione ITS "Cantieri dell'Arte" | Gestori di Pubblici Servizi | `home_unreachable` |
| 97685780153 | ISTITUTO TECNOLOGICO SUPERIORE - ITS ACADEMY INNOVAPROFESSIONI PER IL TURISMO E LE ATTIVITA' CULTURALI | Gestori di Pubblici Servizi | `not_found_from_home` |
| 97753810155 | ISTITUTO TECNICO SUPERIORE TECHNOLOGIES TALENT FACTORY | Gestori di Pubblici Servizi | `not_found_from_home` |
| 97913220154 | Comitato Organizzatore "MILANO 2023" | Gestori di Pubblici Servizi | `not_found_from_home` |
| 97938130156 | Fondazione Innovazione e Trasferimento Tecnologico | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80015980123 | ISTITUTO COMPRENSIVO - I.C.SOLBIATE ARNO GALVALIGI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80016940209 | Istituto Tecnico Economico e Tecnologico Andrea Mantegna | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80017320120 | ISTITUTO COMPRENSIVO - I.C. CASTIGLIONE OLONA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80026450165 | LICEO SCIENTIFICO - 'FILIPPO LUSSANA' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80108110158 | ISTRUZIONE SECONDARIA SUPERIORE - NICOLA MORESCHI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 80120810157 | ISTRUZIONE SECONDARIA SUPERIORE - CARLO CATTANEO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80122670153 | ISTITUTO COMPRENSIVO - VIA GIOVANNI XXIII - CESATE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 80124350150 | ISTITUTO COMPRENSIVO - MADRE TERESA DI CALCUTTA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80124710155 | ISTITUTO COMPRENSIVO - IST.TO COMPR.VO LACCHIARELLA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80124730153 | ISTITUTO COMPRENSIVO - ARBE ZARA - MILANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 80125490153 | ISTITUTO COMPRENSIVO - TOMMASO GROSSI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80125710154 | LICEO SCIENTIFICO - L.S. EINSTEIN | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80126910159 | ISTITUTO COMPRENSIVO - CONFALONIERI-MILANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80131170153 | ISTITUTO COMPRENSIVO - PAOLO E LARISSA PINI - MILANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 80132210156 | ISTITUTO TECNICO PER IL TURISMO - PIER PAOLO PASOLINI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80194090157 | ISTITUTO PROFESSIONALE PER I SERVIZI ALBERGHIERI E RISTORAZIONE - CARLO PORTA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 81003990132 | ISTITUTO COMPRENSIVO - I.C. CANTU' 2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
