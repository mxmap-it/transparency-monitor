# indicepa-expand — enti che dovrebbero stare in IndicePA (novembre 2026)

Organizzazioni che risultano stazioni appaltanti nel registro ANAC (L. 190/2012) ma non sono in IndicePA, e che secondo il criterio del metodo `indicepa-expand-extension-0.2` dovrebbero esserci, con il motivo. Le organizzazioni non incluse sono in `not-included.csv`, ciascuna con il suo motivo. Le persone fisiche sono escluse. Le articolazioni di enti già in IndicePA (reparti, comandi, questure, uffici giudiziari… con codice fiscale proprio) non sono enti a sé: sono tra le non incluse con il motivo `office_of_ipa_entity` e l'ente di appartenenza.

- **run_id**: `indicepa-expand-extension-2026-11`
- **Metodo**: `indicepa-expand-extension-0.2` (METODO.md del repo del codice, sezione «Estensione di IndicePA»; commit `038353c`)
- **Dati aggiornati al**: 2026-11-26T13:49:38Z
- **Licenza**: CC BY 4.0 — citare «Transparency Monitor»
- **Stato giuridico**: classificazione **proposta**, in attesa della validazione giuridica (R2.5); non è un accertamento.

## Conteggi

- codici fiscali in indicepa-expand: 6933; organizzazioni esaminate: 6932 (persone fisiche escluse: 1)
- **incluse: 2677**
  - `public_control_mef`: 769
  - `public_administration_category`: 1823
  - `public_economic_entity_category`: 85
- non incluse: 4255
  - `office_of_ipa_entity`: 2231
  - `listed_company`: 5
  - `minority_stake`: 85
  - `no_public_control_evidence`: 932
  - `undetermined_category`: 853
  - `ceased`: 146
  - `already_in_ipa`: 3

## File

| file | righe | sha256 |
|---|---:|---|
| `extension.csv` | 2677 | `a385c832772f23f4f0d34f5a3949b5fa3fb1c846441d2be23ef03676189ca566` |
| `not-included.csv` | 4255 | `30650ff04708c36f7d9858e567d41e5fbdcc2313efb2ae4cbe05ecd46b8c789e` |
| `extension.json` | 6932 | `509d9c9bbcded9c06d1883ed7443c37b8557245c7620563a97355d2c48222be1` |

## Colonne principali

- `included`: `true` se l'ente dovrebbe stare in IndicePA
- `reason`: motivo principale (`public_control_mef`, `public_administration_category`, `public_economic_entity_category`, `office_of_ipa_entity`, `listed_company`, `minority_stake`, `no_public_control_evidence`, `undetermined_category`, `ceased`, `already_in_ipa`); `other_reasons`: altri motivi di inclusione
- `confidence`: `confirmed` (confermato) | `measured` (misurato) | `candidate` (candidato) | `unknown` (ignoto)
- `transparency_basis`, `ipa_basis`: riferimenti normativi; «da verificare» dove il metodo non li documenta
- `category_source`: categoria giuridica come nel registro ANAC (ripiego: natura AUSA)
- `website`, `website_confidence`, `website_check`: sito ricostruito e verifica del crawl
- `at_section_url`, `at_section_source`: sezione «Amministrazione trasparente» (`at_map` = trovata dai link PVL; `beta_probe` = candidata della beta)
- `parent_ipa_code`, `parent_cf`, `parent_name`, `office_match`: per le articolazioni, l'ente IPA di appartenenza e la fonte dell'abbinamento (`ipa_sfe` = dataset SFE di IndicePA, livello `measured`; `override` = eccezione rivista a mano, livello `candidate`)

Etichette italiane dei codici: chiave `labels` di `extension.json`.

## Versioni del metodo

- `indicepa-expand-extension-0.2` (1/12/2026, decisione di Fabio): nuovo motivo di esclusione `office_of_ipa_entity` («articolazione di un ente già in IPA»), prima di ogni altro motivo, con l'ente di appartenenza (colonne `parent_*`, `office_match`). Fonte: dataset IndicePA «Unità organizzative che ricevono fatture elettroniche» (SFE: codice fiscale dell'ufficio e ente IPA di cui fa parte), più poche eccezioni riviste a mano per i CF che SFE non conosce. Gli altri criteri non cambiano.
- `indicepa-expand-extension-0.1` (1/12/2026): prima versione.

## Come rigenerare

Nel repo del codice (`mxmap-it/transparency-monitor`), al commit indicato sopra, con i due database di ingresso elencati in `manifest.json` (`generation.inputs`, con sha256):

```
.venv/bin/python tools/indicepa_expand/export_extension.py
```

Con gli stessi ingressi gli sha256 dei file sono identici (nessuna data di esecuzione nei dati).
