# indicepa-expand — enti che dovrebbero stare in IndicePA (novembre 2026)

Organizzazioni che risultano stazioni appaltanti nel registro ANAC (L. 190/2012) ma non sono in IndicePA, e che secondo il criterio del metodo `indicepa-expand-extension-0.4` dovrebbero esserci, con il motivo. Le organizzazioni non incluse sono in `not-included.csv`, ciascuna con il suo motivo. Le persone fisiche sono escluse. Le articolazioni di enti già in IndicePA (reparti, comandi, questure, uffici giudiziari… con codice fiscale proprio) non sono enti a sé: sono tra le non incluse con il motivo `office_of_ipa_entity` e l'ente di appartenenza.

- **run_id**: `indicepa-expand-extension-2026-11`
- **Metodo**: `indicepa-expand-extension-0.4` (METODO.md del repo del codice, sezione «Estensione di IndicePA»; commit `b4c474c`)
- **Dati aggiornati al**: 2026-11-26T13:49:38Z
- **Licenza**: CC BY 4.0 — citare «Transparency Monitor»
- **Stato giuridico**: classificazione **proposta**, in attesa della validazione giuridica (R2.5); non è un accertamento.

## Conteggi

- codici fiscali in indicepa-expand: 6933; organizzazioni esaminate: 6932 (persone fisiche escluse: 1)
- **incluse: 2768**
  - `public_control_mef`: 770
  - `public_administration_category`: 1912
  - `public_economic_entity_category`: 86
- non incluse: 4164
  - `office_of_ipa_entity`: 1704
  - `office_of_autonomous_entity`: 423
  - `listed_company`: 5
  - `minority_stake`: 85
  - `no_public_control_evidence`: 938
  - `undetermined_category`: 860
  - `ceased`: 146
  - `already_in_ipa`: 3

## File

| file | righe | sha256 |
|---|---:|---|
| `extension.csv` | 2768 | `f8fc5db91d839efbdb37102f635767196f044b01b6bfa05528663da360d2c07d` |
| `not-included.csv` | 4164 | `81ded2c2a1d37f43928fa632efec92aae2169b9c48854071b1efd9ecd2d7dd66` |
| `extension.json` | 6932 | `e2541feae1b92ccc82b7d395bff3f5e8f01fb1367b3297748f3b5f871275726c` |

## Colonne principali

- `included`: `true` se l'ente dovrebbe stare in IndicePA
- `reason`: motivo principale (`public_control_mef`, `public_administration_category`, `public_economic_entity_category`, `office_of_ipa_entity`, `office_of_autonomous_entity`, `listed_company`, `minority_stake`, `no_public_control_evidence`, `undetermined_category`, `ceased`, `already_in_ipa`); `other_reasons`: altri motivi di inclusione
- `confidence`: `confirmed` (confermato) | `measured` (misurato) | `candidate` (candidato) | `unknown` (ignoto)
- `transparency_basis`, `ipa_basis`: riferimenti normativi; «da verificare» dove il metodo non li documenta
- `category_source`: categoria giuridica come nel registro ANAC (ripiego: natura AUSA)
- `website`, `website_confidence`, `website_check`: sito ricostruito e verifica del crawl
- `at_section_url`, `at_section_source`: sezione «Amministrazione trasparente» (`at_map` = trovata dai link PVL; `beta_probe` = candidata della beta)
- `parent_ipa_code`, `parent_cf`, `parent_name`, `office_match`: per le articolazioni, l'ente IPA di appartenenza e la fonte dell'abbinamento (`ipa_sfe` = dataset SFE di IndicePA, livello `measured`; `override` = eccezione rivista a mano, livello `candidate`)
- `autonomy`: `office` (articolazione: motivo `office_of_ipa_entity`) o `autonomous` (ente autonomo collegato all'ente IPA delle colonne `parent_*`: classificato come ogni altro ente); `autonomy_basis`: base dell'autonomia (norma o sezione AT propria)

Etichette italiane dei codici: chiave `labels` di `extension.json`.

## Fonti

| fonte | URL | scaricata o letta | copia locale | sha256 | uso |
|---|---|---|---|---|---|
| ANAC, registro delle comunicazioni art. 1 c.32 L. 190/2012 (anni 2015-2023) | https://dati.anticorruzione.it/rest/legge190/ricerca | 2026-11-03 | `lavoro/beta/enti.csv.gz` | `3e7d04cd6acfdbcb44ce5b2f9f0ac86ff62f0ce5424cce41261819264d038efe` | universo (CF delle stazioni appaltanti), denominazione, categoria, regione, host del file L.190 |
| IndicePA, dataset «enti» | https://indicepa.gov.it/ipa-dati/dataset/enti | 2026-11-11 | `lavoro/ipa/enti-2026-11-11.csv` | `41669c38a9cc02c79b2ee8d69f538257d25bb11631cd3b6b798dc75ff2b0fc19` | riconciliazione (assenti da IPA, già in IPA), enti di appartenenza delle articolazioni |
| IndicePA, dataset «Unità organizzative che ricevono fatture elettroniche» (SFE) | https://indicepa.gov.it/ipa-dati/dataset/unita-organizzative-che-ricevono-fatture-elettroniche | 2026-12-01 | `lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv` | `f4234784a52c3e7a4182fbb2c01d387d66d385fa8d8c08dcb516d1d182a2eb03` | articolazioni di enti IPA (mappa degli uffici) |
| IndicePA, dataset «Unità organizzative» (solo codici e padre, senza responsabili) | https://indicepa.gov.it/ipa-dati/dataset/unita-organizzative | 2026-12-01 | `lavoro/ipa/ou-2026-12-01/ou-ministries.json` | `700fac4b4d5340cfcd5bd575b56e21e3767353207e85b70743b78d3a06766273` | assegnazione dei reparti alle Forze armate (eccezioni riviste a mano) |
| ANAC, Anagrafe unica delle stazioni appaltanti (AUSA), dataset «stazioni appaltanti» | https://dati.anticorruzione.it/opendata/dataset/stazioni-appaltanti | 2026-11-03 | `lavoro/ausa/stazioni-appaltanti_csv.csv` | `e6d95eb19ed7165d5a6770101f5014bf84f065192e906560fad56379ae3a19f2` | codice AUSA, natura giuridica, stato (attivo/cessato), indirizzo (comune, provincia) |
| MEF, Dipartimento del Tesoro, censimento delle partecipazioni pubbliche, anno 2023 | https://www.dt.mef.gov.it/it/attivita_istituzionali/partecipazioni_pubbliche/ (open data; URL del file non annotato al download) | 2026-11-11 | `lavoro/mef/dati_partecipazioni_anno_2023.csv` | `c3c29c9d982879248e5f8dfa49b5cf6b63f6703e8839245ed017afe2dd278d2b` | classe di obbligo (controllo pubblico, minoranza, quotata), quota pubblica, tipo di controllo, stato giuridico |
| Crawl dei siti dal server e controprova da casa (indicepa-expand, ≥5 s per host) | — | 2026-11-11/2026-11-26 | — | `—` | conferma del sito, seconda validazione del controllo pubblico (registrati in expand.sqlite) |
| indicepa-expand, database dei fatti (copia congelata del 1/12/2026) | — | 2026-12-01 | `lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite` | `79156fde17f7e6fe1bbbf697b409a13edc735611d4cc35c5b6ae46387fb76213` | ingresso diretto dell'export: tutti i fatti sopra, con fonte e livello per fatto |
| Mappa AT dai link PVL, run cross-pvl-2026-11 (copia congelata del 1/12/2026) | — | 2026-12-01 | `lavoro/release/2026-11/inputs/cross-pvl-2026-11.snapshot-2026-12-01.sqlite` | `92b79be22118eeb3fdc1f8f40357568bb6e8102edcb3b8a93752e0895b5fb04e` | sezione «Amministrazione trasparente» trovata dai link PVL |
| DPCM 15 marzo 2024, n. 57, art. 24 (istituti MiC dotati di autonomia speciale) | https://www.normattiva.it/uri-res/N2Ls?urn:nir:presidente.consiglio.ministri:decreto:2024-03-15;57 | 2026-12-01 (letto) | — | `—` | enti autonomi del Ministero della cultura (base nelle eccezioni) |
| Eccezioni riviste a mano (articolazioni, enti autonomi, reparti) | https://github.com/mxmap-it/transparency-monitor/blob/main/visibilita_pa/registry/office_overrides.csv | — | `visibilita_pa/registry/office_overrides.csv` | `b8f4e8d60494000b569c5aca1a2ae9e66da8fe18c0b2c282a9f00e7a3e7e98dc` | articolazioni non in SFE, enti autonomi (con base e fonte per riga), reparti di corpi e forze |
| Mappa articolazione → ente (tools/build_office_map.py da ipa_sfe, ipa_enti, office_overrides) | — | 2026-12-01 | `lavoro/ipa/office-map-2026-12-01.csv` | `6d75adaafa4a8d9efce6d95532066bdb5ee538b203bfe039c79e75dbefc8cdf4` | motivi office_of_ipa_entity e office_of_autonomous_entity, colonne parent_*, autonomy |
| MIM, anagrafe delle scuole statali a.s. 2025/26 | https://dati.istruzione.it/opendata/opendata/catalogo/elements1/SCUANAGRAFESTAT20252620250901.csv | 2026-12-01 | `lavoro/mim/SCUANAGRAFESTAT20252620250901.csv` | `15cc3040ecdb004794a1e35e161784c924355d67294c750bd614e9176b92a42d` | non usato da questo export (sostituti dei siti .gov.it scaduti nel Monitor) |
| Siti IPA .gov.it scaduti e loro sostituti (tools/legacy_govit.py) | — | 2026-12-01 | `lavoro/ipa/legacy-govit-2026-12-01.csv` | `50e38e09f0404b12156df9d023ab4a69a2bb65c737bf2d0fce4eadf452dd7f36` | non usato da questo export (Monitor) |

La riga «Eccezioni riviste a mano» è nel repository del codice al commit indicato sopra.

## Provenienza delle colonne

| colonna | fonti | come si ricava |
|---|---|---|
| `cf` | `anac_l190` | codice fiscale della stazione appaltante |
| `name` | `anac_l190`, `ausa` | denominazione ANAC L.190, altrimenti AUSA; tolta se può essere un nome di persona (elenco rivisto a mano; società di persone, imprese di famiglia e condomini fuori dalle categorie pubbliche) |
| `category_source` | `anac_l190`, `ausa` | categoria giuridica del registro ANAC; se vuota, natura AUSA |
| `region` | `anac_l190` | regione del registro ANAC |
| `municipality` | `ausa` | comune dall'indirizzo AUSA |
| `province` | `ausa` | provincia dall'indirizzo AUSA |
| `included` | `expand_db`, `office_map` | esito del criterio (METODO, «Estensione di IndicePA») |
| `reason` | `ipa_enti`, `ausa`, `mef_2023`, `anac_l190`, `office_map` | primo motivo del criterio che vale |
| `other_reasons` | `mef_2023`, `anac_l190` | altri motivi di inclusione |
| `confidence` | `mef_2023`, `site_crawl`, `office_map` | livello della prova del motivo principale |
| `transparency_basis` | — | riferimento normativo del motivo (tabella nel codice, fonte OBLIGATION-CLASS) |
| `ipa_basis` | — | base dell'iscrizione in IPA per il motivo («da verificare» se non documentata) |
| `legal_status` | `mef_2023`, `ausa` | stato MEF, altrimenti stato AUSA |
| `in_liquidation` | `mef_2023` | stato MEF in liquidazione o procedura concorsuale |
| `mef_public_share` | `mef_2023` | quota pubblica diretta |
| `mef_control_type` | `mef_2023` | tipo di controllo dichiarato dalle PA socie |
| `control_check` | `site_crawl` | seconda validazione del controllo pubblico sul sito |
| `website` | `anac_l190`, `site_crawl` | sito al livello più alto disponibile |
| `website_confidence` | `site_crawl` | livello del sito |
| `website_check` | `site_crawl` | esito del crawl di conferma |
| `at_section_url` | `at_map`, `anac_l190` | sezione AT dalla mappa dei link PVL, altrimenti candidata della beta |
| `at_section_source` | `at_map` | at_map o beta_probe |
| `at_section_confidence` | `at_map` | measured per la mappa, livello del fatto per la beta |
| `ausa_code` | `ausa` | codice AUSA |
| `parent_ipa_code` | `office_map`, `ipa_sfe`, `office_overrides` | ente IPA di appartenenza o collegato |
| `parent_cf` | `office_map`, `ipa_sfe`, `office_overrides` | CF dell'ente di appartenenza o collegato |
| `parent_name` | `office_map`, `ipa_enti`, `office_overrides` | denominazione dell'ente di appartenenza |
| `office_match` | `office_map` | ipa_sfe o override |
| `autonomy` | `office_map`, `office_overrides` | office o autonomous |
| `autonomy_basis` | `office_overrides`, `dpcm_57_2024` | base dell'autonomia (norma o sezione AT propria) |

## Versioni del metodo

- `indicepa-expand-extension-0.4` (1/12/2026 sera, decisione di Fabio): un ente autonomo per corpo (Guardia costiera, Vigili del fuoco) ed Esercito, Marina e Aeronautica autonomi dal Ministero della Difesa; le loro unità escono con il motivo `office_of_autonomous_entity`; altri uffici con sito e sezione AT propri diventano enti autonomi.
- `indicepa-expand-extension-0.3` (1/12/2026, decisione di Fabio): l'autonomia prevale su SFE/IPA. Un ufficio con sito e sezione «Amministrazione trasparente» propri, o autonomo per legge (musei e istituti del Ministero della cultura dotati di autonomia speciale, Agenzia Industrie Difesa, Guardia costiera, Vigili del fuoco, commissari straordinari con sito proprio…), è un ente a sé: torna alla classificazione normale, con l'ente collegato e la base (colonne `autonomy`, `autonomy_basis`).
- `indicepa-expand-extension-0.2` (1/12/2026, decisione di Fabio): nuovo motivo di esclusione `office_of_ipa_entity` («articolazione di un ente già in IPA»), prima di ogni altro motivo, con l'ente di appartenenza (colonne `parent_*`, `office_match`). Fonte: dataset IndicePA «Unità organizzative che ricevono fatture elettroniche» (SFE: codice fiscale dell'ufficio e ente IPA di cui fa parte), più poche eccezioni riviste a mano per i CF che SFE non conosce. Gli altri criteri non cambiano.
- `indicepa-expand-extension-0.1` (1/12/2026): prima versione.

## Come rigenerare

Da un checkout pulito del repo del codice (`mxmap-it/transparency-monitor`) al commit indicato sopra, con le copie locali delle fonti (sha256 nella tabella «Fonti»; `DATA` = cartella che contiene `lavoro/`):

```
git checkout b4c474c
.venv/bin/python tools/build_office_map.py --sfe $DATA/lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv --ipa $DATA/lavoro/ipa/enti-2026-11-11.csv --perimeter $DATA/lavoro/at-map/ipa-reconcile-2026-11-11/perimeter.csv --level0-entities $DATA/lavoro/pvl-level0/by_entity.csv --out OUT/office-map-2026-12-01.csv
.venv/bin/python tools/indicepa_expand/export_extension.py --data-root $DATA --db $DATA/lavoro/release/2026-11/inputs/expand-2026-12-01.sqlite --at-db $DATA/lavoro/release/2026-11/inputs/cross-pvl-2026-11.snapshot-2026-12-01.sqlite --office-map OUT/office-map-2026-12-01.csv --out OUT/run
sha256sum OUT/run/*
```

Gli sha256 attesi sono quelli della tabella «File» e di `manifest.json`: i file non contengono la data di esecuzione né percorsi locali, quindi coincidono byte per byte. La prova è registrata in `data/indicepa-expand.md` («Come riprodurre»).
