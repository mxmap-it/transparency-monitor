# at-negative-recheck-piemonte-bfae34a4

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-piemonte-bfae34a4.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-piemonte-bfae34a4.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 01741680068 | Consorzio Servizi Sociali | Consorzi tra Amministrazioni Locali | `found_not_linked` |
| 07289540010 | Consorzio Intercomunale Socio Assistenziale di Rivoli - Rosta - Villarbasse | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 02906870049 | Istituzione Comunale Culturale | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `home_unreachable` |
| 97607280019 | COMMISSARIO PER L ATTUAZIONE DELLE FUNZIONI DI CUI ALLA LEGGE 8 MAGGIO 2012 N. 65 | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `home_unreachable` |
| 08581830018 | Autorita' d'ambito Torinese | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `found_not_linked` |
| 94068150039 | Autorita' D'Ambito N.1 Verbano Cusio Ossola e Pianura Novarese | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `home_unreachable` |
| 00070360052 | AGENZIA TERRITORIALE PER LA CASA DELLA PROVINCIA DI ASTI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00086810058 | AUTOMOBILE CLUB ASTI | Enti fuori IndicePA (indicepa-expand) | `found_not_linked` |
| 00579210063 | S.P.A. S.A.A.M.O. - SOCIETA' AUTOLINEE ALTO MONFERRATO OVADESE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01830440010 | CASA DI RIPOSO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01868740026 | MONTEROSA 2000 SPA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01879780037 | S.I.R.V. S.R.L. SOCIETA' IDROELETTRICA RIO VOVA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01925190066 | UNIONE DEI CASTELLI TRA L'ORBA E LA BORMIDA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01942930064 | UNIONE DEI COMUNI TRA STURA E PO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02053650038 | SOCIETA' STRESA SERVIZI S.R.L. SOCIETA' CON UNICO SOCIO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02064480037 | S.I.F.T. S.R.L. - SOCIETA' IDROELETTRICA FIUME TOCE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03717710010 | SOCIETA' INTERPORTO DI TORINO - S.P.A. SIGLABILE*S.I.TO. - S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 06260320012 | GESTIONE SERVIZI INFRASTRUTTURALI SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 08239700019 | ZONA OVEST DI TORINO S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 80016480024 | ENTE DI GESTIONE DELLE RISERVE PEDEMONTANE E DELLE TERRE D'ACQUA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 80025030042 | ENTE DI GESTIONE DEL PARCO NATURALE DEL MARGUAREIS | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 86008470014 | AZIENDA INTERCOMUNALE DIFESA AMBIENTE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 92000050069 | C.I.T. CONSORZIO INTERCOMUNALE TRASPORTI S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 92520890010 | COMPLESSO MONUMENTALE DEL CASTELLO DUCALE, GIARDINO E PARCO DI AGLI? | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 95025210048 | COMPLESSO MONUMENTALE DEL CASTELLO E DEL PARCO DI RACCONIGI | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
