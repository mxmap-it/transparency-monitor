# at-negative-recheck-sicilia-0f917310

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sicilia-0f917310.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sicilia-0f917310.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 90007960843 | ISTITUTO COMPRENSIVO - IC 'A. RONCALLI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91000280890 | Istituto Istruzione Superiore "Pier Luigi Nervi - Alaimo" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91013600878 | ISTITUTO COMPRENSIVO - IC P. GOBETTI - CALTAGIRONE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91032360819 | ISTITUTO SUPERIORE GIOVANNI XXIII COSENTINO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 92011390835 | Istituto Tecnico L. Da Vinci Economico Tecnologico | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92036100854 | ISTRUZIONE SECONDARIA SUPERIORE - 'VIRGILIO' MUSSOMELI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92036150859 | ISTITUTO COMPRENSIVO - ' NINO DI MARIA ' SOMMATINO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92036260856 | ISTITUTO COMPRENSIVO - 2 'P. E. GIUDICI' MUSSOMELI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92063450859 | Istituto Istruzione Superiore Alessandro Volta | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93002940836 | ISTITUTO COMPRENSIVO - MISTRETTA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 93066530812 | ISTITUTO COMPRENSIVO - I. C. 'D.ALIGHIERI' VALDERICE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93067380878 | DIREZIONE DIDATTICA - CD SAN NICOLO' POLITI ADRANO 3 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93074160842 | Istituto Comprensivo Garibaldi-capuana | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93090480810 | ISTITUTO COMPRENSIVO "G. PASCOLI - A. DE STEFANO" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 93253640879 | ISTITUTO COMPRENSIVO  SANTE GIUFFRIDA - DON LA MELA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94004320829 | DIREZIONE DIDATTICA - D.D. 2 CIRCOLO 'V. LANDOLINA' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 95008780835 | Istituto Tecnico Economico e Tecnologico G. Tomasi di Lampedusa | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 97062030834 | ISTITUTO COMPRENSIVO - N.11'PAINO-GRAV.'ME | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97062170838 | ISTITUTO COMPRENSIVO - N.15 ME 'VITTORINI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97093240832 | I.C. N. 15 ELIO VITTORINI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97093270839 | Istituto Comprensivo Giovanni XXIII - Villaggio Aldisio | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97133380820 | I.P.S.S.E.O.A. Pietro Piazza | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 97163700822 | ISTITUTO COMPRENSIVO - I.C. CINISI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 97168990824 | DIREZIONE DIDATTICA - CD TRAINA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 97171340827 | ISTITUTO SECONDARIO DI I GRADO - MISILMERI-GUASTELLA C. | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
