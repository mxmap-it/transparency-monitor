# IndicePA arricchito — rilascio 2026-12

Rilascio mensile che unisce ciò che i progetti mxmap.it sanno sugli enti pubblici in più rispetto a IndicePA (issue [mxmap-it/transparency-monitor#4](https://github.com/mxmap-it/transparency-monitor/issues/4)). Nessun progetto scrive negli altri: ognuno pubblica i propri file, questo script li legge, li confronta e li unisce. Ogni valore porta progetto, fonte, data, livello e versione del metodo; quando due progetti danno valori diversi il rilascio non sceglie in silenzio: entrambi stanno in `conflicts.csv`, con la regola.

Metodo `indicepa-enriched-1.0`, schema `1.0.0` (semver), codice `tools/indicepa_enriched/build.py` al commit `1ed6d0a02401`. Pagina pubblica: <https://visibilita.51-158-36-151.sslip.io/public/indicepa-arricchito/> (dominio provvisorio).

## In numeri

- **31.956 enti**: 23.779 in IndicePA, 8.177 fuori (stazioni appaltanti ANAC, uffici con CF proprio, società, enti misurati dai monitor).
- **853.018 valori** in formato lungo: analisi-spesa-ict 211.259, indicepa 165.551, mxmap.it 320.016, transparency-monitor 156.192; livelli R 346.562, V 416.038, candidato 90.418.
- **Ponte CF ↔ codice IPA**: 34.015 righe (entity 23.778, office_of 4.849, office_sfe 2.991, successor 1.736, civic_access_recipient 340, linked_to 235, same_entity 86).
- **Discrepanze con IndicePA**: 1.590 (missing_entity 966, site_domain_nonexistent 300, site_govit_expired 254, site_missing_found_elsewhere 68, pec_missing_found_elsewhere 2).
- **Indicatori** (tema 10): 260.466 righe per 21.356 enti.

Copertura per tema (enti con almeno un valore):

| tema | enti |
|---|---:|
| 0 anagrafica | 31.682 |
| 1 esistenza | 6.932 |
| 2 legami | 5.297 |
| 3 ambito soggettivo | 6.988 |
| 4 sito e dominio | 29.967 |
| 5 sezione AT | 30.729 |
| 6 accesso civico | 3.343 |
| 7 posta | 22.935 |
| 8 geografia | 30.077 |

Conflitti fra progetti (enti con valori diversi, su enti confrontabili):

| campo | enti confrontabili | in conflitto |
|---|---:|---:|
| website | 209 | 153 |
| at_url | 12.641 | 4.807 |
| at_art9_class | 7.817 | 3.259 |
| art2bis_basis | 28 | 15 |
| parent_ipa_code | 241 | 0 |
| region | 28.977 | 0 |

## File

| file | contenuto | dove |
|---|---|---|
| `entities.csv` | una riga per ente: chiavi, un valore scelto per ciascun campo dei temi 0-8, sorgente di sito e sezione AT, numero di conflitti, tipi di discrepanza, anagrafica IndicePA pura (colonne ipa_*) | release GitHub |
| `values.csv.gz` | formato lungo: ogni valore di ogni progetto, con fonte, riferimento puntuale, data, livello e versione del metodo | release GitHub |
| `conflicts.csv` | stesso campo, valori diversi fra progetti: una riga per progetto, con il valore scelto (chosen) | git e release |
| `conflict_rules.csv` | le regole che scelgono il valore in caso di conflitto (proposte, da confermare) | git e release |
| `cf_ipa_bridge.csv` | ponte CF ↔ codice IPA: una riga per coppia, relazione, fonte e livello | git e release |
| `ipa_discrepancies.csv` | differenze con IndicePA, una per riga, con evidenza, raccomandazione ad AgID e metrica | git e release |
| `indicators.csv.gz` | tema 10: indicatori per ente non anagrafici (SIOPE 2022-2025, conteggi PVL) | release GitHub |
| `geo_osm.csv` | coordinate e relazioni OpenStreetMap (licenza ODbL 1.0, file separato) | git e release |
| `CHANGES.csv` | cambiamenti dei valori scelti rispetto al rilascio precedente (vuoto al primo rilascio) | git e release |

Ogni tabella è anche in Parquet (`.parquet`) e JSON Lines (`.jsonl.gz`), allegati alla release [`indicepa-arricchito-2026-12`](https://github.com/mxmap-it/transparency-monitor/releases/tag/indicepa-arricchito-2026-12) insieme ai file grandi e a `inputs.tar.gz` (copie congelate di tutti gli ingressi). `datapackage.json` descrive le tabelle (Frictionless), `schema.json` è lo schema JSON versionato, `manifest.json` ha lo sha256 di ogni ingresso e di ogni file prodotto e il commit del codice. In `inputs/` stanno gli ingressi di transparency-monitor che non erano ancora pubblicati come file (mappa degli uffici, siti .gov.it scaduti).

## Chiave, livelli, scelta

- **Chiave**: codice fiscale dell'ente (`entity_id`); `ipa:<codice>` solo per i codici IPA senza CF. Il codice IPA sta in `ipa_code` (enti in IndicePA) o in `bridged_ipa_code` (enti fuori IndicePA collegati dal ponte a un ente IPA: ufficio di, successore, destinatario dell'accesso civico).
- **Livelli**: `V` verificato su fonte primaria (IndicePA stessa, schede con prove, livello «confirmed» o «A»); `R` dedotto o misurato automaticamente («measured», «B», confidenza alta di mxmap.it); `candidato` da verificare (euristiche, «candidate», «C», arricchimenti da motori di ricerca o LLM). Ogni progetto ha la sua scala: la corrispondenza è in `conf_level()` dello script.
- **Scelta del valore** in `entities.csv`: livello più alto, poi l'ordine dei progetti per campo (transparency-monitor canonico per sito istituzionale e sezione AT; mxmap.it per la posta; analisi-spesa-ict per l'analisi giuridica dell'ambito soggettivo; IndicePA per l'anagrafica). Per il sito vale prima il progetto (legacy-govit corregge i .gov.it scaduti di IndicePA). Le regole dei conflitti sono in `conflict_rules.csv`: sono **proposte**, da confermare da Fabio Pietrosanti.
- **Persone**: i nomi già pubblici all'origine (responsabile in IndicePA, RPCT nella sezione AT dell'ente) si pubblicano per intero, con fonte e data (decisione di Fabio del 2/12/2026). I nomi RPCT sono estratti con un'euristica: livello `candidato`, con URL e sha256 della pagina d'origine in `source_ref`.

## Licenze

- Insieme del rilascio: **CC BY-SA 4.0** (<https://creativecommons.org/licenses/by-sa/4.0/deed.it>), decisione di Fabio del 2/12/2026. Citare «IndicePA arricchito, mxmap.it» e le fonti.
- `geo_osm.csv` (e i suoi `.parquet`/`.jsonl.gz`): **ODbL 1.0**, © contributori OpenStreetMap (geocodifica Nominatim e relazioni OSM via Wikidata, da mxmap.it).
- Fonti: IndicePA (AgID, CC BY 4.0); transparency-monitor (CC BY 4.0); analisi-spesa-ict e mxmap.it (CC BY-SA 4.0; dati ANAC di origine CC BY-SA).

## Fonti (sha256)

| id | progetto | data | sha256 | descrizione |
|---|---|---|---|---|
| [`asi_ambito_enti`](https://github.com/mxmap-it/analisi-spesa-ict/blob/main/dati/ambito-soggettivo/enti.csv) | analisi-spesa-ict | 2026-12-02 | `040ac438c89881b3…` | ambito soggettivo art. 2-bis d.lgs. 33/2013 per ente (tipo, esito, base giuridica, livello) |
| [`asi_ambito_public`](https://analisi-spesa-ict.mxmap.it/dati/ambito-soggettivo/ambito.csv) | analisi-spesa-ict | 2026-12-02 | `0524ffe1f728e653…` | schede dell'ambito soggettivo: categoria art. 2-bis, catena di controllo, titoli, URL della scheda |
| [`asi_ambito_securities`](https://analisi-spesa-ict.mxmap.it/dati/ambito-soggettivo/titoli.csv) | analisi-spesa-ict | 2026-12-02 | `06180752f229596d…` | titoli quotati (ISIN, emissione, scadenza, rimborso) delle società esaminate |
| [`asi_at_declared_wrong`](https://github.com/mxmap-it/analisi-spesa-ict/blob/main/esiti/2026-11-09/acquisizione/l4js-url-at.csv) | analisi-spesa-ict | 2026-11-09 | `13c5a6481369a5d3…` | URL AT dichiarati nei file L.190 e verificati (R82) |
| [`asi_civic_recipients`](https://github.com/mxmap-it/analisi-spesa-ict/blob/main/esiti/2026-11-09/accesso-civico/destinatari.csv.gz) | analisi-spesa-ict | 2026-11-09 | `148cdd9c1ac19fd8…` | destinatari dell'accesso civico per ente: PEC, email dedicata, modulo, registro, RPCT (giro del 9/11) |
| [`asi_inhouse`](https://github.com/mxmap-it/analisi-spesa-ict/blob/main/dati/inhouse/societa-ict-pa.csv) | analisi-spesa-ict | 2026-12-02 | `b7b6417f88207b65…` | società ICT a partecipazione pubblica, con quota pubblica anche a catena |
| [`asi_pec_contacts`](https://github.com/mxmap-it/analisi-spesa-ict/blob/main/config/accesso-civico/recapiti-pec.csv) | analisi-spesa-ict | 2026-12-02 | `7d4831f635291974…` | PEC degli enti che ne sono privi in IndicePA, con pagina archiviata (sha256) e livello |
| [`asi_siope_ict`](https://github.com/mxmap-it/analisi-spesa-ict/blob/main/esiti/2026-11-10/siope/ict-enti.csv) | analisi-spesa-ict | 2026-11-10 | `68b42e802f74fe87…` | SIOPE: spesa ICT e TLC pagata per ente, 2022-2025 |
| [`asi_transparency_census`](https://analisi-spesa-ict.mxmap.it/dati/trasparenza/ultimo/enti.csv.gz) | analisi-spesa-ict | 2026-11-03 | `f3689be313eeb5ba…` | monitor art. 9 di analisi-spesa-ict (giro del 3/11): URL AT, esito, piattaforma |
| [`asi_unavailability`](https://github.com/mxmap-it/analisi-spesa-ict/blob/main/esiti/2026-11-30/indisponibilita/diagnosi.csv) | analisi-spesa-ict | 2026-11-30 | `2be5970e9034acdc…` | diagnosi delle indisponibilità persistenti (D1 dominio inesistente … D7) |
| [`ipa_administrations`](https://indicepa.gov.it/ipa-dati/dataset/502ff370-1b2c-4310-94c7-f39ceb7500e3/resource/3ed63523-ff9c-41f6-a6fe-980f3d9e501f/download/amministrazioni.txt) | indicepa | 2026-12-02 | `112159030856758f…` | IndicePA, «Amministrazioni» (regione, provincia, comune, tipologia ISTAT) |
| [`ipa_entities`](https://indicepa.gov.it/ipa-dati/dataset/5baa3eb8-266e-455a-8de8-b1f434c279b2/resource/d09adf99-dc10-4349-8c53-27b1e5aa97b6/download/enti.xlsx) | indicepa | 2026-12-02 | `cb9f40525fbe95b4…` | IndicePA, dataset «Enti» (anagrafica come scaricata; copia dell'archivio content-addressed di analisi-spesa-ict) |
| [`ipa_ou`](https://indicepa.gov.it/ipa-dati/dataset/7a2db7d8-4123-41b4-a1d6-d7b712a193f1/resource/4740588c-eb09-4ce8-92b0-86626508ad49/download/ou.txt) | indicepa | 2026-12-02 | `f4856ba679d791f4…` | IndicePA, unità organizzative (UO): denominazione dell'unità e domini delle caselle |
| [`ipa_sfe`](https://indicepa.gov.it/ipa-dati/dataset/f8a0b6e0-a7a6-4475-8d9c-5ff49cc4dce2/resource/af0b8c06-7ff0-4779-8e1f-be0e8169795a/download/servizi-fatturazione-elettronica.txt) | indicepa | 2026-12-02 | `0f3dd328e9315d4f…` | IndicePA, servizi di fatturazione elettronica (SFE): codice fiscale dell'unità e amministrazione |
| [`mx_dataset`](https://mxmap.it/dist/mxmap_it_dataset.csv) | mxmap.it | 2026-11-30 | `421434511dc8c3ae…` | mxmap.it: dominio di posta, fornitore, giurisdizione, MX, SPF, DKIM, geografia ISTAT |
| [`mx_geocoding`](https://github.com/mxmap-it/mxmap.it/blob/main/data/it_istruzione_points.json) | mxmap.it | 2026-11-30 | `e34ecaa6812a7944…` | coordinate geocodificate con Nominatim (OpenStreetMap) per 8.451 enti |
| [`mx_osm_crosswalk`](https://github.com/mxmap-it/mxmap.it/blob/main/data/it_istat_osm_crosswalk.json) | mxmap.it | 2026-05-02 | `24a59a1c2688fc53…` | corrispondenza codice IPA / comune ISTAT → relazione OpenStreetMap (da Wikidata) |
| [`tm_at_run`](https://visibilita.51-158-36-151.sslip.io/real/run.json) | transparency-monitor | 2026-12-02 | `f72fdd61a622b439…` | esiti per ente del Transparency Monitor (sezione AT, art. 9, piattaforma, PVL), run 2026-11-review |
| [`tm_expand_extension`](https://github.com/mxmap-it/transparency-monitor/blob/main/data/runs/indicepa-expand-extension-2026-12r2/extension.csv) | transparency-monitor | 2026-12-02 | `88269daf8ef27df2…` | indicepa-expand run 2026-12r2: enti fuori IndicePA che dovrebbero esserci |
| [`tm_expand_not_included`](https://github.com/mxmap-it/transparency-monitor/blob/main/data/runs/indicepa-expand-extension-2026-12r2/not-included.csv) | transparency-monitor | 2026-12-02 | `1f3f1fcc5dc50c56…` | indicepa-expand run 2026-12r2: organizzazioni non incluse, con motivo ed ente di riferimento |
| [`tm_legacy_govit`](https://github.com/mxmap-it/transparency-monitor/blob/main/data/releases/indicepa-arricchito/2026-12/inputs/tm_legacy_govit.csv) | transparency-monitor | 2026-12-01 | `50e38e09f0404b12…` | siti .gov.it dichiarati in IndicePA e scaduti, con il successore (tools/legacy_govit.py); pubblicato per la prima volta in questo rilascio |
| [`tm_office_map`](https://github.com/mxmap-it/transparency-monitor/blob/main/data/releases/indicepa-arricchito/2026-12/inputs/tm_office_map.csv) | transparency-monitor | 2026-12-01 | `6d75adaafa4a8d9e…` | mappa degli uffici verso l'ente padre (SFE ed eccezioni rivedute; tools/build_office_map.py); pubblicata per la prima volta in questo rilascio |

## Riproduzione

Dalla radice di transparency-monitor, con la `.venv` (DuckDB per lo xlsx di IndicePA e per Parquet):

```
tar xzf inputs.tar.gz -C lavoro/inputs-2026-12      # dalla release, oppure i progetti accanto (inputs.json)
nice .venv/bin/python tools/indicepa_enriched/build.py --release 2026-12 --inputs-dir lavoro/inputs-2026-12
nice .venv/bin/python tools/indicepa_enriched/build.py --release 2026-12 --check   # confronta gli sha256
```

I CSV e i JSON sono deterministici (stessi ingressi, stessi byte); i Parquet dipendono dalla versione di DuckDB.

## Limiti

- **Sezione AT**: il Transparency Monitor non ha ancora misurato 13.124 enti; il giro di analisi-spesa-ict è del 3/11. I conflitti su `at_url` e `at_art9_class` mescolano differenze di metodo, di data e cambiamenti reali: sono il punto di partenza del confronto per la convergenza (#4 § 6), non errori accertati.
- **Accesso civico**: destinatari dal giro del 9/11 di analisi-spesa-ict (6.626 enti, 1.015 residui); il pilota di transparency-monitor (200 enti) è sperimentale e non entra; Whistleblowing Monitor escluso (licenza non trovata).
- **mxmap.it**: almeno 9 domini sbagliati e 15 inferenze da PEC noti (mxmap.it#20) non sono ancora corretti alla fonte: i domini trovati con motori di ricerca o LLM hanno livello `candidato`.
- **indicepa-expand**: entrano i CSV del run pubblicato; i fatti con la fonte per valore (`expand.sqlite`) non sono pubblicati.
- **Tema 10**: mancano ancora le piattaforme di e-procurement per stazione appaltante (26.229 SA).
- **Categoria**: `category_reclassified` confronta solo il codice categoria (nessuna differenza in questo rilascio); le riclassificazioni di mxmap.it per cluster non sono discrepanze di IndicePA. Le 154 «L6 che non sono comuni» di mxmap.it non sono errori di IndicePA: la categoria L6 è «Comuni e loro Consorzi e Associazioni», quindi consorzi e associazioni vi stanno correttamente; 6 di quelle 154 sono comuni veri scartati dal filtro di mxmap.it (codici IPA non standard, es. `c_f208A` Comune di Milis).
- Le regole di scelta e la corrispondenza dei livelli sono proposte dell'agente, da confermare.
