# at-negative-recheck-lazio-bc3d0a64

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-bc3d0a64.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-bc3d0a64.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 94032770581 | I.I.S.  BRASCHI - QUARENGHI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94065560586 | ISTITUTO COMPRENSIVO - IC SUBIACO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94065590583 | I.I.S "PUBLIO ELIO ADRIANO" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 95037040581 | ISTITUTO COMPRENSIVO ALFREDO VINCIGUERRA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 96660570589 | ISTITUTO ISTRUZIONE SUPERIORE EMILIO SERENI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 97020830580 | ISTITUTO TECNICO COMMERCIALE - LUCIO LOMBARDO RADICE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97021290586 | Istituto Comprensivo Giovanni Palombini | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97040830586 | LICEO SCIENTIFICO - ARISTOTELE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 97048910588 | ISTITUTO COMPRENSIVO - I.C. FALCONE E BORSELLINO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97110170582 | ISTITUTO PROFESSIONALE PER I SERVIZI ALBERGHIERI E RISTORAZIONE - PELLEGRINO ARTUSI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97191280581 | ISTITUTO D'ARTE - IA ROMA 3 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97197230580 | ISTITUTO COMPRENSIVO - FANELLI - F.MARINI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97197560580 | ISTITUTO COMPRENSIVO - I.C.INDRO MONTANELLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97197660588 | ISTITUTO COMPRENSIVO - CAMPAGNANO VIA B. LESEN,2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97197750587 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO'PADRE PIO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97197970581 | ISTITUTO COMPRENSIVO - MARTIN LUTHER KING | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97198040582 | ISTITUTO COMPRENSIVO - CARLO LEVI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97200050587 | ISTITUTO COMPRENSIVO - 'MARIA MONTESSORI ' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97204170589 | ISTITUTO COMPRENSIVO - VIA GUICCIARDINI, 8 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97567560582 | I.I.S. Enzo Ferrari | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97615670581 | ISTITUTO COMPRENSIVO - IC 'VIA F. LAPARELLI 60' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 97616750580 | ISTITUTO COMPRENSIVO EMMA CASTELNUOVO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97712300587 | IC Poggiali Spizzichino | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97712510581 | ISTITUTO COMPRENSIVO - IC VIA P. STABILINI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97712750583 | ISTITUTO COMPRENSIVO - IC P.LE HEGEL | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
