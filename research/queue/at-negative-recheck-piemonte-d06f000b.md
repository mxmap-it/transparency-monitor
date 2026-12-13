# at-negative-recheck-piemonte-d06f000b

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-piemonte-d06f000b.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-piemonte-d06f000b.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 93052770034 | ISTITUTO COMPRENSIVO DOMO 2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93052780033 | ISTITUTO COMPRENSIVO DOMO 1 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 94023330064 | ISTITUTO COMPRENSIVO - TORTONA 'A' ISTITUTO COMPRENSIV | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94023350021 | ISTITUTO COMPRENSIVO - ARBORIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 94023370029 | ISTITUTO COMPRENSIVO di BARAGGIA ARBORIO e GATTINARA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94023410023 | ISTITUTO COMPRENSIVO - 'FERRARIS' VERCELLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94033100044 | ISTITUTO COMPRENSIVO - MORETTA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94033220040 | ISTITUTO COMPRENSIVO - 'REVELLO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94055900040 | ISTITUTO COMPRENSIVO SANFRONT PAESANA REVELLO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 94073500012 | I.C. Nichelino I | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94584370012 | ISTITUTO COMPRENSIVO PINEROLO 3-4 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 95611670019 | ISTITUTO COMPRENSIVO - IC.  BEINASCO - GRAMSCI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 96051800066 | ISTITUTO COMPRENSIVO - ALESSANDRIA - BOVIO/CAVOUR | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 96058550060 | ISTITUTO COMPRENSIVO PAOLO E RITA BORSELLINO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 96060310040 | ISTITUTO COMPRENSIVO - ROBILANTE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97718910017 | ISTITUTO COMPRENSIVO GINO STRADA - TORINO - | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 97733050013 | ISTITUTO COMPRENSIVO STATALE CAROLINA PICCHIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97769720018 | Istituto Comprensivo C. Nigra | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97845920012 | Istituto Comprensivo Matteotti Rignon | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 83004360034 | Ente di Gestione delle Aree Protette dell'Ossola | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `found_from_home` |
| 02102300064 | Comuni Riuniti Belforte Monferrato Srl | Stazioni Appaltanti | `home_unreachable` |
| 06087720014 | RISORSE IDRICHE S.p.A. | Stazioni Appaltanti | `no_home_url` |
| 07319600016 | Beinasco Servizi Srl Con Unico Socio | Stazioni Appaltanti | `home_unreachable` |
| 12394390012 | Salerno Pompei Napoli S.p.A. | Stazioni Appaltanti | `not_found_from_home` |
| 13355830012 | CONSORZIO FORESTALE DELL'UNIONE MONTANA DEL PINEROLESE | Stazioni Appaltanti | `not_found_from_home` |
