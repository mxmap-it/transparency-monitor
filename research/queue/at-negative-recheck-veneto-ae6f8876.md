# at-negative-recheck-veneto-ae6f8876

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 24

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-veneto-ae6f8876.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-veneto-ae6f8876.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 93185250235 | ISTITUTO COMPRENSIVO - IC VR 14 SAN MASSIMO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93185270233 | ISTITUTO COMPRENSIVO - IC VR 10 BORGO ROMA EST | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93185380230 | ISTITUTO COMPRENSIVO - IC VR 13 CADIDAVID 'PRIMO LEVI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93237040238 | ISTITUTO COMPRENSIVO - IC 01 SAN GIOVANNI LUPATOTO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93237990234 | ISTITUTO COMPRENSIVO - IC 02 SAN GIOVANNI LUPATOTO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93252120238 | Istituto Istruzione Superiore Statale Copernico-Pasoli | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 94141420268 | ISTITUTO COMPRENSIVO - IC GORGO AL MONTICANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92130380287 | Upi Veneto | Province e loro Consorzi e Associazioni | `home_unreachable` |
| 01178460257 | FONDAZIONE DMO DOLOMITI BELLUNESI | Stazioni Appaltanti | `not_found_from_home` |
| 03110530262 | SEVEN ESTATE s.r.l. | Stazioni Appaltanti | `no_home_url` |
| 03558680272 | CONSORZIO URBANISTICO COMPARTO 11 | Stazioni Appaltanti | `no_home_url` |
| 04159050287 | ALI IMMOBILIARE S.R.L. | Stazioni Appaltanti | `no_home_url` |
| 04551120274 | Progetto Tiburtina S.r.l. | Stazioni Appaltanti | `no_home_url` |
| 05094890232 | FONDAZIONE DI PARTECIPAZIONE CER VALDALPONE  | Stazioni Appaltanti | `found_from_home` |
| 80004610236 | AZIENDA TRASPORTI FUNICOLARI MALCESINE MONTE BALDO | Stazioni Appaltanti | `not_found_from_home` |
| 00064780281 | Acquevenete SpA | Stazioni Appaltanti Gestori di Pubblici Servizi | `home_unreachable` |
| 01187840291 | Unione dei Comuni dell'Eridano | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 03055590230 | Unione dei Comuni di Roverè, Velo e San Mauro | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 03774680288 | Unione dei Comuni dei Colli Euganei | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 03980860245 | Unione di Comuni Terre del Retrone | Unioni di Comuni e loro Consorzi e Associazioni | `found_not_linked` |
| 04107300289 | Unione dei Comuni del Medio Brenta | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 84002480261 | U.N.C.E.M. Delegazione Regionale Veneto | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 91010730231 | Unione di Comuni dell'Adige al Fratta | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 93110320236 | Unione Veronese Tartaro Tione | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
