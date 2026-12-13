# at-negative-recheck-puglia-8b37e462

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-puglia-8b37e462.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-puglia-8b37e462.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 90287460738 | DON MILANI PERTINI - E. MORANTE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91001300754 | ISTITUTO SUPERIORE - IST.TECNICO INDUSTRIALE-GALATONE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91001450724 | ISTRUZIONE SECONDARIA SUPERIORE - 'LEONARDO DA VINCI'(LS - LC) | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91010660719 | Istituto Scolastico Comprensivo Monti Dauni | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91010790714 | Istituto Comprensivo Manzoni - Radice | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 91025810754 | ISTITUTO COMPRENSIVO - NARDO' POLO 3 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 91058040741 | ISTITUTO COMPRENSIVO - I.C. 'MAZZINI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 91071330749 | ISTITUTO COMPRENSIVO - I.C. 'PARADISO - TUTURANO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 91121600729 | Istituto Comprensivo Caporizzi-lucarelli | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91127720729 | Istituto Tecnico Tecnologico Nervi - Galilei | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92012580756 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO POGGIARDO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 92042380722 | DIREZIONE DIDATTICA - 4 C.D. 'DON P.UVA' BISCEGLIE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 92055010711 | ISTITUTO COMPRENSIVO - CROCE - MOZZILLO MANFREDONIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92058830727 | LICEO CLASSICO - LICEO CLASSICO E DELLE SCIENZE UMANE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92069490727 | SCUOLA MEDIA CESARE BATTISTI  FERRARIS | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92072510719 | CIRCOLO DIDATTICO "SAN GIOVANNI BOSCO" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92073170729 | S.M.S. Rocca-bovio-palumbo | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93024290715 | ISTRUZIONE SECONDARIA SUPERIORE - FEDERICO II | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93025100756 | ISTITUTO COMPRENSIVO - VERNOLE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93061340712 | Circolo Didattico San Benedetto San Severo | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93061350711 | C.D. SAN FRANCESCO - S. SEVERO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93061390717 | ISTITUTO SECONDARIO DI I GRADO PETRARCA - PADRE PIO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93062330720 | I.I.S.S.  R. Gorjux - N. Tridente - C. Vivante | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93081310711 | ISTITUTO OMNICOMPRENSIVO MAURO DEL GIUDICE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93126450753 | Liceo Artistico Ciardo-pellegrino | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
