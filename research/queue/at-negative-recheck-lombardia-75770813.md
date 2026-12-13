# at-negative-recheck-lombardia-75770813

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lombardia-75770813.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lombardia-75770813.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 81009250127 | ISTRUZIONE SECONDARIA SUPERIORE - C. FACCHINETTI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 82001950144 | ISTITUTO COMPRENSIVO - I. C. DI DELEBIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 82003370176 | ISTITUTO COMPRENSIVO - IC CASTELCOVATI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 83002250161 | ISTITUTO COMPRENSIVO - MOZZANICA 'L. DA VINCI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 83003010176 | Istituto Compresivo Statale Polo Est | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 83007780139 | ISTITUTO COMPRENSIVO - DI COLICO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 83012990152 | ISTITUTO COMPRENSIVO - VIA SAURO-VERANO BRIANZA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 83051260152 | ISTITUTO COMPRENSIVO - VIA TOLSTOJ 1 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 83504190154 | ISTITUTO TECNICO INDUSTRIALE - ITI G. MARCONI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 83509350159 | Istituto Comprensivo Statale Giuseppe Ungaretti - Melzo | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 83510450154 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO VIA TRENTO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 84003710153 | ISTITUTO COMPRENSIVO - IC VIA DEI SALICI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 84504980156 | ISTITUTO TECNICO COMMERCIALE - AGOSTINO BASSI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 85001640128 | ISTITUTO PROFESSIONALE INDUSTRIA E ARTIGIANATO - I.P.S.I.A. 'ANTONIO PARMA' - SARONNO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 85002000132 | ISTRUZIONE SECONDARIA SUPERIORE - FRANCESCO VIGANO MERATE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 86504440156 | Istituo Tecnico Commerciale Enrico Mattei | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90009550170 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO F.ROSSELLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90017450165 | ISTITUTO COMPRENSIVO - VERTOVA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90518630158 | ISTITUTO COMPRENSIVO DI CODOGNO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91007450140 | ISTITUTO COMPRENSIVO - I.C. GAVAZZENI  DI TALAMONA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91010700200 | ISTITUTO COMPRENSIVO - I.C. VIADANA 'PARAZZI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91011920179 | ISTRUZIONE SECONDARIA SUPERIORE - IIS 'MARZOLI' - PALAZZOLO S/O | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91132080150 | Istituto Comprensivo Statale F.lli Cervi | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91546490151 | Istituto Comprensivo Margherita Hack | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 92559840159 | Istituto Comprensivo Ic Riccardo Morzenti | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
