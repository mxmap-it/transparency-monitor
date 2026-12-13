# at-negative-recheck-puglia-873a80e0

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-puglia-873a80e0.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-puglia-873a80e0.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 92016250752 | C.E.A. Centro di Educazione Ambientale Delle Serre Salentine | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 94012430719 | Comune di Monteleone di Puglia | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 04002250720 | Consorzio C.A.R.S.O. | Consorzi Interuniversitari di Ricerca | `home_unreachable` |
| 04434750727 | Consorzio Interuniversitario di Ricerca in Chimica Dei Metalli Nei Sistemi Biologici | Consorzi Interuniversitari di Ricerca | `home_unreachable` |
| 04763550722 | Consorzio Interuniversitario Regionale Pugliese | Consorzi Interuniversitari di Ricerca | `not_found_from_home` |
| 93101650724 | Consorzio Interuniversitario Nazionale Metodologie e Processi Innovativi di Sintesi | Consorzi Interuniversitari di Ricerca | `home_unreachable` |
| 00380090753 | Consorzio per L'Area di Sviluppo Industriale di Lecce | Consorzi per l'Area di Sviluppo Industriale | `not_found_from_home` |
| 80016780753 | Consorzio Universitario Interprovinciale Salentino | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 90009760746 | Consorzio Volontario Comuni Alto Salento Tra I Comuni di Carovigno San Vito Dei Normanni San Michele Salentino Villa Castelli | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 90022510755 | Consorzio Ato Sud Salento Bacino Le3 | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 92018460755 | Consorzio Ato Le 2 Salento Centrale | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 93118750756 | Ente Cattolico dello Stato Terra di Francesco Giuseppe, Colonia di Santa Maria de Finibus Terrae di Giorgio II, Porta e Mare di Kara | Enti Pubblici Non Economici | `home_unreachable` |
| 93455050729 | Commissario Straordinario per La Realizzazione dell'Intervento Schema Idrico Basento - Bradano Tronco di Acerenza - Distribuzione Iii Lotto | Enti Pubblici Non Economici | `home_unreachable` |
| 90236940731 | Museo Archeologico Nazionale di Taranto | Enti autonomi non presenti in IndicePA | `no_home_url` |
| 90179230736 | Consorzio Ato per La Gestione Dei Rifiuti Bacino Ta1 iin Liquidazione | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `not_found_from_home` |
| 02282380746 | SANITASERVICE ASL BR S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02775310739 | SANITASERVICE ASL TA SRL UNIPERSONALE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03370670758 | COPERTINO MULTISERVIZI S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03923850758 | DHITECH SCARL DISTRETTO TECNOLOGICO HIGH-TECH | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 04356470726 | MULTISERVIZI S.P.A.SOCIO UNICO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 04418110757 | GRUPPO DI AZIONE COSTIERA ADRIATICO-SALENTINO SOCIETA' CONSORTILE A RESPONSABILITA' LIMITATA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 05007270720 | MOLFETTA MULTISERVIZI S.P.A. CON SOCIO UNICO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 81001130756 | CONS. DI BONIFICA UGENTO E LI FO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 93023270726 | AZIENDA SERVIZI VARI S.P.A. IN LIQUIDAZIONE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 93324450720 | AGENZIA REGIONALE PER LA MOBILITA' NELLA REGIONE PUGLIA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
