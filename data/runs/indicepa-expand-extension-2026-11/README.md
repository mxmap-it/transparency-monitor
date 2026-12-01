# indicepa-expand — enti che dovrebbero stare in IndicePA (novembre 2026)

Organizzazioni che risultano stazioni appaltanti nel registro ANAC (L. 190/2012) ma non sono in IndicePA, e che secondo il criterio del metodo `indicepa-expand-extension-0.1` dovrebbero esserci, con il motivo. Le organizzazioni non incluse sono in `not-included.csv`, ciascuna con il suo motivo. Le persone fisiche sono escluse.

- **run_id**: `indicepa-expand-extension-2026-11`
- **Metodo**: `indicepa-expand-extension-0.1` (METODO.md del repo del codice, sezione «Estensione di IndicePA»; commit `2464756`)
- **Dati aggiornati al**: 2026-11-26T13:49:38Z
- **Licenza**: CC BY 4.0 — citare «Transparency Monitor»
- **Stato giuridico**: classificazione **proposta**, in attesa della validazione giuridica (R2.5); non è un accertamento.

## Conteggi

- codici fiscali in indicepa-expand: 6933; organizzazioni esaminate: 6932 (persone fisiche escluse: 1)
- **incluse: 4376**
  - `public_control_mef`: 772
  - `public_administration_category`: 3450
  - `public_economic_entity_category`: 154
- non incluse: 2556
  - `listed_company`: 5
  - `minority_stake`: 85
  - `no_public_control_evidence`: 1261
  - `undetermined_category`: 1046
  - `ceased`: 156
  - `already_in_ipa`: 3

## File

| file | righe | sha256 |
|---|---:|---|
| `extension.csv` | 4376 | `4a7933f306454ef30e231f8c29a63cf2738c3c80ac7211a6db478d72b83d216b` |
| `not-included.csv` | 2556 | `e4794f6124c4a09cc5383e1c81efaddc015b4b7555b17b99e42ff8efbdd7c7f6` |
| `extension.json` | 6932 | `f51bde17a052c637dae30d7a5aee413c05ab2642c52f4f03696ab620a983bda2` |

## Colonne principali

- `included`: `true` se l'ente dovrebbe stare in IndicePA
- `reason`: motivo principale (`public_control_mef`, `public_administration_category`, `public_economic_entity_category`, `listed_company`, `minority_stake`, `no_public_control_evidence`, `undetermined_category`, `ceased`, `already_in_ipa`); `other_reasons`: altri motivi di inclusione
- `confidence`: `confirmed` (confermato) | `measured` (misurato) | `candidate` (candidato) | `unknown` (ignoto)
- `transparency_basis`, `ipa_basis`: riferimenti normativi; «da verificare» dove il metodo non li documenta
- `category_source`: categoria giuridica come nel registro ANAC (ripiego: natura AUSA)
- `website`, `website_confidence`, `website_check`: sito ricostruito e verifica del crawl
- `at_section_url`, `at_section_source`: sezione «Amministrazione trasparente» (`at_map` = trovata dai link PVL; `beta_probe` = candidata della beta)

Etichette italiane dei codici: chiave `labels` di `extension.json`.

## Come rigenerare

Nel repo del codice (`mxmap-it/monitoraggio-pvl-e-amministrazione-trasparente`), al commit indicato sopra, con i due database di ingresso elencati in `manifest.json` (`generation.inputs`, con sha256):

```
.venv/bin/python tools/indicepa_expand/export_extension.py
```

Con gli stessi ingressi gli sha256 dei file sono identici (nessuna data di esecuzione nei dati).
