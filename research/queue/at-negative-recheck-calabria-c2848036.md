# at-negative-recheck-calabria-c2848036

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-calabria-c2848036.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-calabria-c2848036.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80003940782 | ISTITUTO COMPRENSIVO - IC ROSE L. DOCIMO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80007240783 | ISTITUTO COMPRENSIVO - IC APRIGLIANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 81000370809 | ISTITUTO COMPRENSIVO - I.C. GIOIOSA GROTTERIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 81000650804 | ISTITUTO PROFESSIONALE PER I SERVIZI ALBERGHIERI E RISTORAZIONE - IST.PROF.STAT.SERVIZI ALBERGHIERI E RIST | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 81002430809 | ISTITUTO SUPERIORE - LC 'IVO OLIVETI'/I.A.' PANETTA' LOCRI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82001760808 | ISTRUZIONE SECONDARIA SUPERIORE - 'V. GERACE' CITTANOVA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 82002680807 | Istituto Comprensivo San Giorgio Morgeto-Maropati | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82006450793 | ISTITUTO TECNICO COMMERCIALE - ITC 'V. DE FAZIO' LAMEZIA TERME | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 83002260780 | Circolo Didattico Dd Castrovillari 2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 85000190794 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO DI CHIARAVALLE N. 2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 86000530781 | ISTITUTO PROFESSIONALE PER L'ENOGASTRONOMIA E L'OSPITALITA' ALBERGHIERA SAN FRANCESCO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 86001310787 | LICEO SCIENTIFICO - LS PAOLA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 88001870786 | ISTRUZIONE SECONDARIA SUPERIORE - I.I.S . SPEZZANO A. 'LS - IPA' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 91021330799 | ISTRUZIONE SECONDARIA SUPERIORE - IST.TECN.COMM. POLO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91021440796 | ISTITUTO COMPRENSIVO - I.C. MELISSA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91021610802 | ISTITUTO COMPRENSIVO - 2 S. ALESSIO CONTESTABILE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91069780798 | POLO TECNICO PROFESSIONALE "A.M. BARLACCHI - A. LUCIFERO" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 92002540794 | I.C. GATTI-MANZONI-AUGRUSO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92081440809 | Istituto Comprensivo Vitrioli Principe di Piemonte - Galileo Galilei Pascoli | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92081760800 | Istituto Comprensivo Falcomata Archi | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 92108330801 | Circolo Didattico Pasquale Megali Melito di Porto Salvo | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92128590806 | ISTITUTO SUPERIORE LICEO T. CAMPANELLA - M. PRETI FRANGIPANE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94006030780 | ISTITUTO COMPRENSIVO - IC TERRANOVA DA SIBARI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94006090784 | ISTRUZIONE SECONDARIA SUPERIORE - I.I.S. CASTROVILLARI 'LC-ISA' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94018290786 | ISTITUTO COMPRENSIVO - I.C. CASSANO IONIO 'SIBARI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
