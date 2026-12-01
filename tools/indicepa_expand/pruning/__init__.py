"""indicepa-expand, metodo indicepa-expand-extension-0.5: regole di sfoltimento (richiesta di Fabio del 1/12/2026).

Ogni modulo di famiglia legge solo ingressi congelati (run indicepa-expand-extension-2026-11, copie locali in
`lavoro/`, fonti ufficiali scaricate il 1/12/2026 in `lavoro/release/2026-12/inputs/` con SHA256SUMS) e restituisce
decisioni per CF con regola, motivo, ente di appartenenza o successore, livello ed evidenza. `run.py` le consolida
(precedenza fissa, nessun CF in due regole) e scrive le due tabelle del registro lette dall'export:

- `visibilita_pa/registry/office_rules.csv`  articolazioni (stesso formato di office_overrides.csv + `rule_id`)
- `visibilita_pa/registry/entity_status.csv` motivi diversi dall'articolazione (successore in IPA, cessato, già in
                                             IPA con altro identificativo…) e segnalazioni che non escludono

Le regole e le loro fonti sono in `rules.py` e `sources.py`; la decisione è
`decisions/indicepa-expand-pruning-2026-12-01.md`.
"""
