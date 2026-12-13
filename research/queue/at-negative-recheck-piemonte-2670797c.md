# at-negative-recheck-piemonte-2670797c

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-piemonte-2670797c.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-piemonte-2670797c.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 82500010010 | Consorzio Irriguo di Chivasso | Stazioni Appaltanti | `not_found_from_home` |
| 84011410044 | CONSORZIO IRRIGUO BEALEROTTO MUSSI | Stazioni Appaltanti | `not_found_from_home` |
| 84500680024 | Consorzio Irriguo Miglioramento Fondiario Angiono Foglietti | Stazioni Appaltanti | `found_from_home` |
| 91005250047 | Coutenza del Canale Ex Demaniale Pertusata | Stazioni Appaltanti | `no_home_url` |
| 91022500044 | Consorzio Irriguo Naviglio-Pertusata di Cervere | Stazioni Appaltanti | `no_home_url` |
| 91022710049 | CONSORZIO DI IRRIGAZIONE COMPRENSORIALE DI II GRADO FOSSANESE BRAIDESE | Stazioni Appaltanti | `no_home_url` |
| 92002420047 | COUTENZA CANALI EX DEMANIALI DELLA PIANURA CUNEESE CONS IRR | Stazioni Appaltanti | `no_home_url` |
| 92006280041 | CONSORZIO IRRIGUO DI SECONDO GRADO VALLE GESSO | Stazioni Appaltanti | `no_home_url` |
| 92014220047 | CONSORZIO IRRIGUO BEALERA MAESTRA | Stazioni Appaltanti | `no_home_url` |
| 93037960049 | CONSORZIO DEL PESIO | Stazioni Appaltanti | `not_found_from_home` |
| 94007910048 | Diocesi di Saluzzo | Stazioni Appaltanti | `home_unreachable` |
| 97704430012 | Consorzio delle Residenze Reali Sabaude | Stazioni Appaltanti | `captcha_challenge` |
| 97900320017 | COMITATO ORGANIZZATORE DEI GIOCHI MONDIALI INVERNALI SPECIAL OLYMPICS TORINO 2025 | Stazioni Appaltanti | `no_home_url` |
| 00527910046 | EGEA ACQUE S.p.A. | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 02360870063 | VALENZA RETE GAS SPA | Stazioni Appaltanti Gestori di Pubblici Servizi | `home_unreachable` |
| 03387410040 | ACQUI RETE GAS SRL | Stazioni Appaltanti Gestori di Pubblici Servizi | `home_unreachable` |
| 03666520048 | RETI METANO TERRITORIO SRL | Stazioni Appaltanti Gestori di Pubblici Servizi | `home_unreachable` |
| 01273900058 | Comunita' Collinare Val Rilate | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 01584620056 | Unione Colli del Monferrato | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 01595830058 | Unione Comuni Terre Astiane | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 01646930055 | Unione Riviera del Monferrato | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 01874170036 | Unione Comuni del Cusio | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 02087020026 | Comunita' Collinare Intorno al Lago | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 02138030065 | Comunita' Collinare Basso Grue Curone | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 90044930049 | Unione di Comunita' Collinare Roero Tartufo Ed Arneis | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
