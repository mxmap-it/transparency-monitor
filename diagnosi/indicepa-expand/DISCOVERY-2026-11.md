# indicepa-expand — rendiconto della site discovery (novembre 2026)

Decisione `perimetro-2026-11-11` p.5: trovare i siti mancanti con ricerca tra più LLM e
più motori, poi crawling veloce di conferma. Questo file è il rendiconto; la dashboard è
`build/indicepa-expand/index.html` (generata da `tools/indicepa_expand/build_dashboard.py`).

## Fasi

1. **Seed dai dati esistenti (11/11, fatto)**: 6.933 enti importati; per tutti un sito
   *candidato* dall'host dell'URL L.190 (dove l'ente pubblicava davvero). Snapshot
   `2026-11-11T09:37:45Z`, 38.847 fatti.
2. **Crawl di conferma (in corso dall'11/11)**: `confirm_sites.py`, ≥5 s per richiesta,
   resumabile; riscontro = CF in pagina (forte) o primi 2 token distintivi della
   denominazione. Batch di validazione (20): 9 match (7 `match_cf`, 2 `match_name`),
   4 no_match, 7 error. Esecuzione completa in background sul server
   (`log/indicepa-expand-confirm.log`), stima ~12 h.
3. **Ricerca multi-LLM e multi-motore (da avviare)**: per gli enti senza riscontro
   (no_match + error) e per gli 842 `ipa_site_missing` dentro il perimetro. Sedute
   browser con le sessioni LLM loggate (regola «con calma»: sedute brevi, costanti) e
   motori diversi (Google, Bing, DuckDuckGo). Ogni proposta entra come fatto `website`
   con fonte `llm:<nome>` o `search:<motore>`, livello `candidate`; poi di nuovo il
   crawl di conferma. Due fonti indipendenti concordi + riscontro nel crawl → regola di
   conferma per il livello `confirmed` (proposta, da validare con confidence-0.1).
4. **Campi successivi**: PEC/email (INI-PEC, pagine contatti dei siti confermati),
   indirizzo (pagine contatti, registri), `mail_system` (lookup MX dal dominio
   confermato), `obligation_class` (registro ANAC partecipate / MEF).

## Registro delle esecuzioni

| data | azione | esito |
|---|---|---|
| 11/11 | seed beta+reconcile | 6.933 enti, 38.847 fatti |
| 11/11 | validazione crawl (20) | 9 match / 4 no_match / 7 error |
| 11/11 | crawl completo avviato | in background, log dedicato |
