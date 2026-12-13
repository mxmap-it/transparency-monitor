# at-negative-recheck-marche-c128e375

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-marche-c128e375.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-marche-c128e375.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 01462190438 | VALLI VARANENSI SRL | Gestori di Pubblici Servizi | `no_home_url` |
| 01502360447 | Piceno Scarl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01689070447 | Cosif | Gestori di Pubblici Servizi | `no_home_url` |
| 01808760431 | KINAPP S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02046570426 | Namirial S.p.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02293460420 | AGRICOM SRL IN LIQUIDAZIONE | Gestori di Pubblici Servizi | `not_found_from_home` |
| 82002910410 | BONIFICA MARCHE SERVICE S.R.L | Gestori di Pubblici Servizi | `home_unreachable` |
| 90021960415 | Associazione di Volontariato e Solidarieta Sociale Millevoci | Gestori di Pubblici Servizi | `no_home_url` |
| 90045310415 | ISTITUTO TECNICO SUPERIORE PER LE TECNOLOGIE INNOVATIVE PER I BENI E LE ATTIVITA' CULTURALI - TURISMO - MARCHE | Gestori di Pubblici Servizi | `no_home_url` |
| 93061800426 | Associazione Fondo Mole Vanvitelliana | Gestori di Pubblici Servizi | `home_unreachable` |
| 00258760446 | ISTITUTO TECNICO INDUSTRIALE - I.T.I. 'G. E M. MONTANI' FERMO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80006180436 | ISTITUTO COMPRENSIVO - 'ENRICO FERMI' MACERATA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80012230423 | LICEO SCIENTIFICO - G. GALILEI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80032060412 | ISTITUTO COMPRENSIVO - PESARO - VILLA SAN MARTINO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 81001420447 | Liceo Artistico Preziotti - Licini | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82003990429 | ISTITUTO SUPERIORE - GALILEO GALILEI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 82005550411 | ISTITUTO COMPRENSIVO - APECCHIO 'SCIPIONE LAPI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 83004250433 | ISTITUTO COMPRENSIVO - 'VINCENZO TORTORETO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 83012350431 | ISTITUTO ISTRUZIONE OMNICOMPRENSIVO " A. GENTILI - V. TORTORETO" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90008370448 | ISTITUTO COMPRENSIVO - FERMO IC 'DA VINCI/UNGARETTI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90016670425 | Istituto Comprensivo Italo Carloni | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90055090444 | ISTITUTO COMPRENSIVO - ISC 'FRACASSETTI-CAPODARCO DI FERMO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91013660419 | ISTITUTO COMPRENSIVO - PIANDIMELETO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 92000370426 | Polo Tecnico Professionale 'IIS Corinaldesi - Padovano' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92011870414 | ISTITUTO COMPRENSIVO - PESARO 'GIANFRANCO GAUDIANO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
