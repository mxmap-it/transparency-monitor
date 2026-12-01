# indicepa-expand — enti che dovrebbero stare in IndicePA (novembre 2026)

Organizzazioni che risultano stazioni appaltanti nel registro ANAC (L. 190/2012) ma non sono in IndicePA, e che secondo il criterio del metodo `indicepa-expand-extension-0.4` dovrebbero esserci, con il motivo. Le organizzazioni non incluse sono in `not-included.csv`, ciascuna con il suo motivo. Le persone fisiche sono escluse. Le articolazioni di enti già in IndicePA (reparti, comandi, questure, uffici giudiziari… con codice fiscale proprio) non sono enti a sé: sono tra le non incluse con il motivo `office_of_ipa_entity` e l'ente di appartenenza.

- **run_id**: `indicepa-expand-extension-2026-11`
- **Metodo**: `indicepa-expand-extension-0.4` (METODO.md del repo del codice, sezione «Estensione di IndicePA»; commit `480910d`)
- **Dati aggiornati al**: 2026-11-26T13:49:38Z
- **Licenza**: CC BY 4.0 — citare «Transparency Monitor»
- **Stato giuridico**: classificazione **proposta**, in attesa della validazione giuridica (R2.5); non è un accertamento.

## Conteggi

- codici fiscali in indicepa-expand: 6933; organizzazioni esaminate: 6932 (persone fisiche escluse: 1)
- **incluse: 2747**
  - `public_control_mef`: 770
  - `public_administration_category`: 1892
  - `public_economic_entity_category`: 85
- non incluse: 4185
  - `office_of_ipa_entity`: 1729
  - `office_of_autonomous_entity`: 421
  - `listed_company`: 5
  - `minority_stake`: 85
  - `no_public_control_evidence`: 936
  - `undetermined_category`: 860
  - `ceased`: 146
  - `already_in_ipa`: 3

## File

| file | righe | sha256 |
|---|---:|---|
| `extension.csv` | 2747 | `5c11a22235d01e9c0c2cc6f5a316f021639b9b25defbb9c2d154c9d288dc71f4` |
| `not-included.csv` | 4185 | `c2b263c16ca42984fa240fbc8b31ac90891bc6df07038a37c01b34190d2d6c52` |
| `extension.json` | 6932 | `cf40d578e4ffc608c098599846eed48d68496b3a3b71c8f2e01711ed6c94937b` |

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

## Versioni del metodo

- `indicepa-expand-extension-0.4` (1/12/2026 sera, decisione di Fabio): un ente autonomo per corpo (Guardia costiera, Vigili del fuoco) ed Esercito, Marina e Aeronautica autonomi dal Ministero della Difesa; le loro unità escono con il motivo `office_of_autonomous_entity`; altri uffici con sito e sezione AT propri diventano enti autonomi.
- `indicepa-expand-extension-0.3` (1/12/2026, decisione di Fabio): l'autonomia prevale su SFE/IPA. Un ufficio con sito e sezione «Amministrazione trasparente» propri, o autonomo per legge (musei e istituti del Ministero della cultura dotati di autonomia speciale, Agenzia Industrie Difesa, Guardia costiera, Vigili del fuoco, commissari straordinari con sito proprio…), è un ente a sé: torna alla classificazione normale, con l'ente collegato e la base (colonne `autonomy`, `autonomy_basis`).
- `indicepa-expand-extension-0.2` (1/12/2026, decisione di Fabio): nuovo motivo di esclusione `office_of_ipa_entity` («articolazione di un ente già in IPA»), prima di ogni altro motivo, con l'ente di appartenenza (colonne `parent_*`, `office_match`). Fonte: dataset IndicePA «Unità organizzative che ricevono fatture elettroniche» (SFE: codice fiscale dell'ufficio e ente IPA di cui fa parte), più poche eccezioni riviste a mano per i CF che SFE non conosce. Gli altri criteri non cambiano.
- `indicepa-expand-extension-0.1` (1/12/2026): prima versione.

## Come rigenerare

Nel repo del codice (`mxmap-it/transparency-monitor`), al commit indicato sopra, con i due database di ingresso elencati in `manifest.json` (`generation.inputs`, con sha256):

```
.venv/bin/python tools/indicepa_expand/export_extension.py
```

Con gli stessi ingressi gli sha256 dei file sono identici (nessuna data di esecuzione nei dati).
