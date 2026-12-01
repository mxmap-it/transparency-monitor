# indicepa-expand

Sotto-progetto di «Monitoraggio PVL e Amministrazione trasparente» (decisione
`decisions/perimetro-2026-11-11.md`, punto 1): ricostruire i dati anagrafici degli enti
**fuori IndicePA** (6.93x CF dall'input ANAC L.190) e seguirne le variazioni nel tempo —
in pratica «estendere IndicePA» dove il registro AgID non arriva.

## Cosa ricostruiamo, per ogni CF

nome dell'ente, indirizzo, sito web, sistema di posta elettronica, PEC, email, classe di
obbligo di trasparenza (`obligation_class`, per il punto 2 della decisione: le partecipate
con gli stessi obblighi restano nel perimetro) — più ogni altro campo ricostruibile.

## Componenti

| pezzo | percorso | note |
|---|---|---|
| database | `lavoro/indicepa-expand/expand.sqlite` (server) | tabelle `entities`, `facts` (campo→valore multi-fonte con livello di confidenza e timestamp), `log` (variazioni), `snapshots` (import datati) |
| importer | `tools/indicepa_expand/build_db.py` | idempotente: ogni esecuzione è uno snapshot, le differenze finiscono nel log |
| dashboard interna | `tools/indicepa_expand/build_dashboard.py` → `build/indicepa-expand/index.html` | copertura per campo, grafici, log variazioni, coda discovery |
| estensione di IndicePA | `tools/indicepa_expand/export_extension.py` → `lavoro/release/2026-11/runs/indicepa-expand-extension-2026-11/` | chi dovrebbe stare in IPA e perché (metodo `indicepa-expand-extension-0.1`, METODO.md): CSV, JSON, manifest con sha256 e comando; riproducibile |
| pagina pubblica | `tools/indicepa_expand/build_public_page.py` → `build/public/indicepa-expand/` | obiettivo, metodo, norme, elenco ricercabile, download; rigenerata dall'hub (`tools/build_hub.py`) |
| conferma siti | `tools/indicepa_expand/confirm_sites.py` | crawl veloce dei siti candidati (≥5 s per host, resumabile): cerca CF/denominazione nella pagina |
| discovery LLM+motori | sedute browser loggate (regola «con calma») | ogni sito proposto entra come `candidate` con fonte `llm:<nome>` o `search:<motore>` |

## Fonti (in ordine di uso)

1. input beta `lavoro/beta/enti.csv.gz`: denominazione, categoria, regione, host dell'URL
   L.190 (dove l'ente pubblicava davvero), `at_url`, host PVL;
2. riconciliazione IPA (`lavoro/at-map/ipa-reconcile-*/perimeter.csv`): classe e perimetro;
3. ricerca multi-LLM e multi-motore + crawl di conferma (siti mancanti o irraggiungibili);
4. da pianificare: INI-PEC (PEC di imprese e professionisti), registro ANAC società
   partecipate, MEF partecipazioni, MX lookup DNS per il sistema di posta.

## Livelli di confidenza (confidence-0.1)

`candidate` = proposto da LLM/motore o derivato per inferenza; `measured` = il crawl di
conferma ha trovato riscontro (CF o denominazione nella pagina); `confirmed` = riscontro
riprodotto secondo la regola del tipo. Nei dati verso l'esterno contano solo i `confirmed`.
