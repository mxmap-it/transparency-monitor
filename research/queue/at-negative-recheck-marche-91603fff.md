# at-negative-recheck-marche-91603fff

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-marche-91603fff.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-marche-91603fff.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 02836900411 | AZIENDA SPECIALE MONTE GREEN MANO | Altri Enti Locali | `not_found_from_home` |
| 92000230448 | Comunanza Agraria di Isola San Biagio | Altri Enti Locali | `no_home_url` |
| 92010010442 | Comunanza Agraria di Rocca | Altri Enti Locali | `no_home_url` |
| 92027870440 | Comunanza Agraria di Vallegrascia | Altri Enti Locali | `no_home_url` |
| 92042790441 | Comunanza Agraria di Foce | Altri Enti Locali | `no_home_url` |
| 93151650426 | Ufficio Speciale per la Ricostruzione post sisma 2016 per la Regione Marche | Altri Enti Locali | `not_found_from_home` |
| 82000130441 | Fondazione Istituzione Povera Costante Maria | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 83001430434 | Apsp Lazzarelli | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 02175860424 | Azienda Sanitaria Unica Regionale Marche - Gestione Liquidatoria | Aziende Sanitarie Locali | `no_home_url` |
| 80003630425 | Unione Regionale Delle Camere di Commercio Delle Marche | Camere di Commercio, Industria, Artigianato e Agricoltura e loro Unioni Regionali | `home_unreachable` |
| 97655350581 | COMMISSARIO DI GOVERNO PER IL CONTRASTO DEL DISSESTO IDROGEOLOGICO NELLA REGIONE MARCHE | Commissari Straordinari Governativi | `not_found_from_home` |
| 02498190442 | ASSOCIAZIONE SIBILLINI MOUNTAIN EXPERIENCE | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 81003370418 | Comune di Serra Sant'Abbondio | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 82007330416 | Consorzio Intercomunale del Montefeltro | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 91045800447 | Istituzione Antonio Vivaldi del Comune di San Benedetto del Tronto | Enti Pubblici Non Economici | `not_found_from_home` |
| 92027570412 | Assemblea di Ambito Territoriale Ottimale n.1 Marche Nord Pesaro e Urbino | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `home_unreachable` |
| 93135970429 | Assemblea Territoriale D'Ambito Ato 2 Ancona | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `not_found_from_home` |
| 00307880435 | CONTRAM S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00862980422 | CIS S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00948030440 | SERVIZI INTEGRATI MEDIA VALLE DEL TENNA S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01078820436 | EX. IT.AZIENDA SPECIALE CCIAA MACERATA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01453180422 | CASTEL COLON.AMB.SRL IN LIQUIDAZ | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01491550438 | CONTRAM RETI SPA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01495070433 | UNIDRA UNIONE AZIENDE IDRICHE SOCIETA CONSORTILE A RESPONSABILITA LIMITATA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01746570447 | PICENO GAS VENDITA S.U.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
