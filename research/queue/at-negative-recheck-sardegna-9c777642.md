# at-negative-recheck-sardegna-9c777642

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sardegna-9c777642.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sardegna-9c777642.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80005990926 | ISTITUTO PROFESSIONALE INDUSTRIA E ARTIGIANATO - A.MEUCCI (CAGLIARI) | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80007140926 | ISTITUTO COMPRENSIVO - MURAVERA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80009480924 | DIREZIONE DIDATTICA - ASSEMINI 1 CIRCOLO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80013820909 | ISTITUTO SUPERIORE - I.I.S  PIAZZA SULIS - ALGHERO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81001990910 | ISTITUTO COMPRENSIVO - DESULO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90012520921 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO DON MILANI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90016440928 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO STATALE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90016530926 | ISTITUTO PROFESSIONALE INDUSTRIA E ARTIGIANATO - I.P.I.ARTIGIANATO - CARBONIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 91003910915 | ISTITUTO COMPRENSIVO - VILLAGRANDE STRISAILI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 91008370909 | ISTITUTO COMPRENSIVO - LOIRI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91009410902 | LICEO ARTISTICO - LICEO ARTISTICO - 'FABRIZIO DE ANDRE' ' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 91013580922 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO STATALE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91019730927 | Istituto  Comprensivo Statale Serramanna | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91040290909 | ISTITUTO COMPRENSIVO - VIA CARDUCCI - LA MADDALENA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92003580914 | ISTITUTO COMPRENSIVO - BOLOTANA - 'B. R. MOTZO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92008550920 | ISTITUTO TECNICO COMMERCIALE - 'ENRICO MATTEI' DECIMOMANNU | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92071390907 | ISTITUTO COMPRENSIVO - OSILO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92168610928 | Direzione Didattica Statale Giovanni Lilliu | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92259020920 | Istituto Comprensivo Selargius N. 2 | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93013310912 | Istituto Comprensivo di Orotelli | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93013410910 | ISTITUTO COMPRENSIVO - SAN TEODORO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 93014170919 | ISTITUTO COMPRENSIVO - BITTI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93043370910 | ISTITUTO COMPRENSIVO - NUORO 4 - MONTE GURTEI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93050040919 | Centro Provinciale per l'Istruzione degli Adulti N. 3 Nuoro | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 01087220289 | IGEA SPA | Societa' in Conto Economico Consolidato | `home_unreachable` |
