# at-negative-recheck-campania-3430e35b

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-campania-3430e35b.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-campania-3430e35b.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 84001900657 | ISTITUTO COMPRENSIVO - IST.COMPR. PIAGGINE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 84002700650 | ISTITUTO COMPRENSIVO - IST.COMPR. SAPRI 'SANTA CROCE' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 84002910630 | DIREZIONE DIDATTICA - NOLA 1 - T. VITALE CAPOLUOGO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 84003600651 | ISTITUTO COMPRENSIVO - IST. COMPR. GIOI CILENTO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90002560614 | ISTITUTO COMPRENSIVO -  A. DE CURTIS | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90007180640 | Istituto Comprensivo Casalbore | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90009630659 | ISTITUTO COMPRENSIVO - IST.COMPR. OMIGNANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90035570614 | ISTITUTO ISTRUZIONE SUPERIORE "LEONARDO DA VINCI" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90081880636 | Boscotrecase Ic 1 - Sm Prisco | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90081920630 | Istituto Superiore Cesaro-vesevus | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90112580635 | IC PASCOLI 2 SIANI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91003720645 | ISTITUTO COMPRENSIVO - J F.KENNEDY- NUSCO - | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91005050611 | ISTITUTO COMPRENSIVO - I.A.C.'VENTRIGLIA'- PIEDIMONTE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91005990634 | DIREZIONE DIDATTICA - ISCHIA 2 - BUONOCORE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 91006390636 | DIREZIONE DIDATTICA - BARANO D'ISCHIA - C.D. | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 91010410644 | ISTITUTO COMPRENSIVO - I.C. CRISCUOLI - S.ANGELO DEI L. | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91011600615 | Istituto Comprensivo Ailano Centro | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 91027470656 | ISTITUTO COMPRENSIVO - IST.COMPR. CONTURSI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91050610657 | ISTITUTO COMPRENSIVO - IST. C. BATTIPAGLIA 'SALVEMINI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92003550644 | LICEO SCIENTIFICO - V. DE CAPRARIIS | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92006880659 | ISTITUTO COMPRENSIVO - IST.COMPR. SANT'ARSENIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92012900657 | ISTITUTO COMPRENSIVO - IST.COMPR. SALA CONSILINA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92014420654 | ISTITUTO COMPRENSIVO - IC MONTESANO SULLA MARCELLANA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92014780644 | Direzione Didattica Statale di Solofra - Via Fratta - Solofra | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92018420635 | ISTITUTO TECNICO COMMERCIALE - ITC-ITCG MASULLO-THETI - NOLA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
