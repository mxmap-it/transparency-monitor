# at-negative-recheck-lazio-bfc9d777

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-bfc9d777.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-bfc9d777.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 91094690590 | Ente d'Ambito ATO 4 Lazio Meridionale - Latina | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `home_unreachable` |
| 03524191008 | Istituto Storico Italiano per L'Eta' Moderna e Contemporanea | Enti e Istituzioni di Ricerca Pubblici | `not_found_from_home` |
| 80111170587 | Istituto Nazionale per l'Analisi delle Politiche Pubbliche (INAPP) | Enti e Istituzioni di Ricerca Pubblici | `no_home_url` |
| 95043140581 | CENTRO INTERUNIVERSITARIO DI RICERCA PER LO SVILUPPO SOSTENIBILE | Enti e Istituzioni di Ricerca Pubblici | `not_found_from_home` |
| 96632730584 | FONDAZIONE IMPRESE E COMPETENZE PER IL MADE IN ITALY | Enti e Istituzioni di Ricerca Pubblici | `not_found_from_home` |
| 00242200590 | CONSORZIO PER LO SVILUPPO INDUSTRIALE ROMA-LATINA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00719640591 | CONSORZIO DI BONIFICA SUD PONTINO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01019310570 | RISORSE SABINE SPA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01537530568 | TARQUINIA MULTISERVIZI S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01554210508 | AQUASER | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01696850567 | A.C.I. PROMOTER SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01767040569 | VILLA SERENA S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02124690591 | COMPAGNIA DEI LEPINI SOCIETA' CONSORTILE PER AZIONI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02403190602 | CONSORZIO PER LO SVILUPPO INDUSTRIALE DEL LAZIO MERIDIONALE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02446880599 | MULTISERVIZI MONTICELLI SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03890551009 | CONSORZIO FORCOM | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 04037441005 | ACINSERVICE SOCIETA' A RESPONSABILITA' LIMITATA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 04976231003 | SOCIETA' PER IL POLO TECNOLOGICO INDUSTRIALE ROMANO S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 05518911002 | ALTA ROMA - SOCIETA' CONSORTILE PER AZIONI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 05804521002 | SACE S.P.A. - SERVIZI ASSICURATIVI DEL COMMERCIO ESTERO (IN FORMA ABBREVIATA SACE S.P.A.) | Enti fuori IndicePA (indicepa-expand) | `captcha_challenge` |
| 06143721006 | CAPO D'ANZIO S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 07141681002 | MARCO POLO S.R.L. JOINT VENTURE TRA AMA ACEA EUR IN LIQUIDAZIONE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 07196850585 | ANCITEL S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 09920731008 | AUTOSTRADE DEL LAZIO SPA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 13523051004 | UFFICIO DEL COMMISSARIO STRAORDINARIO PER LE OPERE DI COLLETTAMENTO -FOGNATURA E DEPURAZIONE NELLA REGIONE SICILIA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
