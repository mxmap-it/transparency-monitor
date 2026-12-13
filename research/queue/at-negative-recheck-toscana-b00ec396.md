# at-negative-recheck-toscana-b00ec396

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-toscana-b00ec396.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-toscana-b00ec396.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 01753010469 | Opera Delle Mura di Lucca | Altri Enti Locali | `not_found_from_home` |
| 03428480481 | Consorzio Strada Vicinale Tassinaia e Villa | Altri Enti Locali | `no_home_url` |
| 80002310532 | Amministrazione Separata Beni di Uso Civico Civitella Marittima | Altri Enti Locali | `home_unreachable` |
| 82004370480 | Consorzio Strada Vicinale Dei Rimorti | Altri Enti Locali | `no_home_url` |
| 90076180505 | Consorzio della via vicinale di Podernovo | Altri Enti Locali | `no_home_url` |
| 91003950481 | Consorzio Strada Vicinale di Cespugnano | Altri Enti Locali | `no_home_url` |
| 91004070487 | Consorzio Strada Vicinale del Tiro a Segno-vallefruscoli | Altri Enti Locali | `no_home_url` |
| 91019190486 | Consorzio Strada Vicinale Magliano | Altri Enti Locali | `no_home_url` |
| 91020840483 | Consorzio Strade Vicinali del Camin Bianco Mentana e Quercecchio | Altri Enti Locali | `no_home_url` |
| 91022450489 | Consorzio Stradale di Vallese e Provvidenza | Altri Enti Locali | `no_home_url` |
| 91025360487 | Consorzio Strada Vicinale del Rio Morto di Sotto | Altri Enti Locali | `no_home_url` |
| 91028640489 | Consorzio per La Strada Vicinale di Meleto | Altri Enti Locali | `no_home_url` |
| 92049120535 | Consorzio strade vicinali Montenero | Altri Enti Locali | `no_home_url` |
| 00712800499 | Casa di Riposo Dr. Carlo Fattori | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 92141790490 | COMMISSARIO STRAORDINARIO PER LA REALIZZAZIONE DELLA PIATTAFORMA EUROPA NEL POR TO DI LIVORNO | Commissari Straordinari Governativi | `home_unreachable` |
| 94114230488 | Consorzio Interuniversitario per L'Alta Formazione in Matematica | Consorzi Interuniversitari di Ricerca | `not_found_from_home` |
| 90035880500 | SOCIETA' DELLA SALUTE ALTA VAL DI CECINA-VALDERA | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 91013680508 | Consorzio tra comuni per la gestione delle attivita' e servizi relativi alla realizzazione di strutture e servizi avanzati per l'impresa | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 91039770465 | Societa' della Salute dell'Area Socio Sanitaria Versilia | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 93069690506 | Consorzio Societa della Salute Pisana | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 80011570480 | Collegio Provinciale Dei Geometri e Dei Geometri Laureati di Firenze | Enti Pubblici Non Economici | `not_found_from_home` |
| 92103220536 | Parchi archeologici della Maremma | Enti autonomi non presenti in IndicePA | `home_unreachable` |
| 94253320488 | Museo Archeologico Nazionale di Firenze | Enti autonomi non presenti in IndicePA | `no_home_url` |
| 00140570466 | SOCIETA' AUTOSTRADA LIGURE TOSCANA -P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00429420490 | ATM S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
