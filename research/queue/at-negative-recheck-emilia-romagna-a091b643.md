# at-negative-recheck-emilia-romagna-a091b643

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 23

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-emilia-romagna-a091b643.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-emilia-romagna-a091b643.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 94186040369 | Istituto Comprensivo 6 I.C. Modena | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 80010010330 | Conservatorio Statale di Musica di Piacenza | Istituzioni per l'Alta Formazione Artistica, Musicale e Coreutica - AFAM | `not_found_from_home` |
| 91171700403 | Conservatorio Statale "G.LEttimi" di Rimini | Istituzioni per l'Alta Formazione Artistica, Musicale e Coreutica - AFAM | `home_unreachable` |
| 02143780399 | AGENZIA MOBILITA' ROMAGNOLA A.M.R. SRL CONSORTILE | Societa' in Conto Economico Consolidato | `not_found_from_home` |
| 00166540344 | STAZIONE SPERIMENTALE PER L'INDUSTRIA DELLE CONSERVE ALIMENTARI - FONDAZIONE DI RICERCA  | Stazioni Appaltanti | `not_found_from_home` |
| 01092090388 | SPIAGGIA E MARE SRL | Stazioni Appaltanti | `not_found_from_home` |
| 01545640409 | GRUPPO RITMO SRL | Stazioni Appaltanti | `no_home_url` |
| 02389280401 | AURORA SRL | Stazioni Appaltanti | `no_home_url` |
| 02586621209 | MERIDIANA S.R.L. | Stazioni Appaltanti | `no_home_url` |
| 02699270399 | RAVENNA CIVITAS CRUISE PORT S.r.l. | Stazioni Appaltanti | `not_found_from_home` |
| 02709990390 | Chilemi s.r.l. | Stazioni Appaltanti | `no_home_url` |
| 02868721206 | consorzio il borgo  | Stazioni Appaltanti | `no_home_url` |
| 03790660405 | AMIR ONORANZE FUNEBRI SRL | Stazioni Appaltanti | `not_found_from_home` |
| 04159281205 | FONDAZIONE BOLOGNA WELCOME | Stazioni Appaltanti | `not_found_from_home` |
| 04384660405 | F.A. S.R.L. | Stazioni Appaltanti | `not_found_from_home` |
| 90003960367 | Diocesi di Carpi | Stazioni Appaltanti | `not_found_from_home` |
| 92209000345 | FONDAZIONE ONFOODS | Stazioni Appaltanti | `not_found_from_home` |
| 00901100347 | Sogeap Aeroporto di Parma Societa' per La Gestione Spa | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 03145140376 | Aeroporto Guglielmo Marconi di Bologna S.p.A. | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 01601580358 | Consorzio dei Comuni Bassa Val d'Enza | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 01671740338 | Unione Dei Comuni Bassa Val D'Arda Fiume Po | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 91050550408 | Unione Valconca | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 91096370332 | Unione Dei Comuni Valle del Tidone | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
