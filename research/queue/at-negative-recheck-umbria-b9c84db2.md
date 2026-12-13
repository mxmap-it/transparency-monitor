# at-negative-recheck-umbria-b9c84db2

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-umbria-b9c84db2.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-umbria-b9c84db2.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 94086960542 | Agenzia Regionale per la Protezione dell'Ambiente dell'Umbria | Agenzie ed Enti Regionali per la Formazione, la Ricerca e l'Ambiente | `found_from_home` |
| 03786930549 | FONDAZIONE UMBRIA FILM COMMISSION | Altri Enti Locali | `home_unreachable` |
| 93019260541 | Laboratorio di Diagnostica per I Beni Culturali | Altri Enti Locali | `not_found_from_home` |
| 94033720544 | Centro per Le Pari Opportunita | Altri Enti Locali | `home_unreachable` |
| 02849880543 | Azienda Pubblica di Servizi alla persona casa di Riposo Mosca | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 02946640543 | Apsp Fusconi Lombrici Renzi | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 00179490552 | Comune di Attigliano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00470080540 | Comune di Costacciaro | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 84002810541 | Comune di Scheggino | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 03049970548 | Comunita' Montana Dei Monti Martani, Serano e Subasio | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 03050000540 | Comunita' Montana Alta Umbria | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 03051620544 | COMUNITA' MONTANA VALNERINA | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 80008210546 | Comunita' Montana Associazione dei Comuni Trasimeno-Medio Tevere | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 94084460545 | Consorzio SIR - Umbria | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 94138200541 | Consenergiagreen | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 02340890546 | Centro per La Documentazione e La Ricerca Antropologica in Valnerina e nella Dorsale Appenninica Umbra | Enti e Istituzioni di Ricerca Pubblici | `captcha_challenge` |
| 00185370541 | S.I.P.A. SOCIETA' IMMOBILIARE PARCHEGGI AUTO SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00713960557 | UMBRIA SERVIZI INNOVATIVI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01421380559 | A.T.I. N.4 | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01860740545 | VALNERINA SERVIZI S.C.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02227380546 | AGENZIA PER L'ENERGIA E L'AMBIENTE S.R.L | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02722750540 | VUS G.P.L. S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02874310549 | AZIENDA FARMACIE COMUNALI S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03074910542 | AMBITO TERRITORIALE INTEGRATO N. 2 | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 03176620544 | UMBRIA T.P.L. E MOBILITA' SOCIETA' PER AZIONI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
