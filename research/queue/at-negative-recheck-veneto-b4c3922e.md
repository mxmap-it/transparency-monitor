# at-negative-recheck-veneto-b4c3922e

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-veneto-b4c3922e.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-veneto-b4c3922e.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 04787880261 | Camera di Commercio Industria Artigianato Agricoltura di Treviso Belluno | Camere di Commercio, Industria, Artigianato e Agricoltura e loro Unioni Regionali | `home_unreachable` |
| 94097820271 | Commissario Delegato Ex Ocdpc N. 616/2019 | Commissari Straordinari Governativi | `not_found_from_home` |
| 00197180250 | Comune di San Nicolo' di Comelico | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00292150240 | Consorzio per La Gestione del Demanio Civico Ed Esercizio Degli Usi Civici di Rotzo - San Pietro e Pedescala | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00529770240 | Comune di Villaga | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00625620273 | Comune di Santa Maria di Sala | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00650140239 | Comune di Costermano sul Garda | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 01220800260 | Consorzio Intercomunale Fognatura Sinistra Piave | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 05210190236 | ASPECO OVEST V.SE - AZIENDA SPECIALE CONSORTILE PER I SERVIZI ALLA PERSONA | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 80012110245 | Anci Veneto | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 82000690253 | Consorzio per La Industrializzazione della Vallata del Cismon | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 82002490264 | Comune di Conegliano | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 91061400247 | fondazione asiago 7 comuni | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 81001470244 | Consorzio Comuni del Bacino Imbrifero Montano dell'Adige della Provincia di Vicenza | Consorzi di Bacino Imbrifero Montano | `home_unreachable` |
| 84001930266 | Consorzio Tra I Comuni Della Provincia Di Treviso Compresi Nel Bacino Imbrifero Montano Del Livenza | Consorzi di Bacino Imbrifero Montano | `home_unreachable` |
| 90000870254 | BACINO IMBRIFERO MONTANO DELL'ADIGE CONSORZIO DEI COMUNI DELLA PROVINCIA DI BELLUNO | Consorzi di Bacino Imbrifero Montano | `no_home_url` |
| 90017140238 | Consorzio Bacino Imbrifero Montano del Sarca Mincio Garda | Consorzi di Bacino Imbrifero Montano | `home_unreachable` |
| 92000390267 | Consorzio Obbligatorio Fra I Comuni della Provincia di Treviso Facenti Parte del Bacino Imbrifero del Brenta | Consorzi di Bacino Imbrifero Montano | `home_unreachable` |
| 00359750239 | Consorzio Val D'Illasi Servizi | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 03225240286 | Consorzio Obbligatorio per Lo Smaltimento Dei Rifiuti Solidi Urbani- Bacino Padova Tre | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 80007460233 | Consorzio Sviluppo Basso Veronese di Nogara | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 94054640266 | Consorzio Volontario Tra Comuni per La Realizzazione di Una Struttura Polifunzionale per Non Autosufficienti | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 94065700273 | Commissione Amministrativa Regionale di Disciplina del Trentino Alto Adige Friuli Venezia Giulia e Veneto | Enti Pubblici Non Economici | `not_found_from_home` |
| 00171760242 | PEDEMONTANA PATRIMONIO E SERVIZI SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00205840283 | PADOVA HALL S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
