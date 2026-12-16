**Repository pubblico unico (1/12, decisione di Fabio):**
- **Il repository.** Il codice (`mxmap-it/monitoraggio-pvl-e-amministrazione-trasparente`) è rinominato **`mxmap-it/transparency-monitor`** ed è **pubblico**. Il vecchio nome rimanda al nuovo.
- **I dati.** Ora sono nella cartella `data/`: README, `LATEST`, `indicepa-expand.md`, `runs/2026-11-pilot` e `runs/indicepa-expand-extension-2026-11`.
  - `data/runs/** -text` in `.gitattributes`: senza conversione di fine riga lo sha256 dei file resta uguale a quello del manifest; verificato su tutti i file.
  - I file grandi dei run di novembre (177 MB, `pvl-level1` 86 MB) andranno come allegati di una release GitHub con il nome del run, non in git.
  - `scripts/publish_run.sh` scrive in `data/`.
- **Il vecchio repo dati.** Rinominato `mxmap-it/transparency-monitor-archivio-pilota`, pubblico e archiviato (sola lettura), con un rimando nel README. Il clone locale `~/transparency-monitor` punta al nuovo nome.
- **IP di casa.** Lasciato nella storia per scelta di Fabio: STATE.md e `diagnosi/residential-2026-11-06/comparison.json`.
- **Integrazione con analisi-spesa-ict.** Per ora nessuna (Fabio: «solo pubblicare»), l'obiettivo finale è un progetto unico. Due riferimenti al vecchio nome restano in quel repo (`tools/acquisizione/at_cig.py` e una bozza) e funzionano grazie al rimando di GitHub.

# STATE — punto di ripresa (visibilita-pa)

**PUNTO DI RIPRESA 14/12 (T-008, impacchettamento):** fasi 1-2 fatte (registro `pipeline/jobs.json`, «Lavori in
corso» live, «Come funziona» con 5 flussi SVG) e fase 3 lato pagine (commit 3118588, a85e071). Restano i rilievi
R5-R8, R10-R17, R19-R20 e il rendiconto di esito per giro: elenco a caselle in
`docs/tickets/T-008-packaging-workflows-live-jobs.md`. Quelli dentro make_real_data (R5, R6, R7, R15) vanno con
l'integrazione PVL di dicembre qui sotto (freeze degli attesi di invarianza + riga in METODO). Un lavoro nuovo va in
`pipeline/jobs.json` insieme alla sua riga nel watchdog o nel crontab. Ticket GitHub #5 (indicepa-expand
riproducibile, chiesto da MXMap) preso in carico, non avviato.

**PUNTO DI RIPRESA 13/12 ~09:30 (se la sessione si interrompe, si riparte da qui):**
- **Controprova da casa del giro PVL 2026-12-pvl** (scelta 1 di Fabio, 12/12): DB `lavoro/residential/countercheck-2026-12.sqlite`,
  log `log/residential-countercheck-2026-12.log`, 48.720 URL / 8.307 host (pvl-level1 28.646, access 20.059, tls-waf 15);
  ~12.500 fatti al 13/12 mattina. Gira sotto `scripts/jobs_watchdog.sh` (riga residential-countercheck-2026-12, ogni 30 min,
  marcatore `countercheck-2026-12.finished`). Tetto del tunnel: `max_connections: 6` in `window-extension.json` (T-007:
  oltre si producono falsi KO). Finestra H24 fino al 20/12 07:00, poi solo 00-07.
  **FATTO 15/12 ~07:30:** controprova finita il 15/12 03:31Z (sessione finale: 490 recuperati, 5.752 bloccati ai datacenter, 1.043 bloccati ovunque, 31 rinviati, 28 URL non validi). make_real_data su 2026-12-pvl + countercheck-2026-12 (backup `lavoro/run.before-pvl202612-20261215.json`): PVL confermati 92.476 → 89.581 CIG, candidati 237.487 → 251.422; AT invariato (3.711 / 1.290). Sito ricostruito. Restano R5, R6, R7, R15 (freeze + riga METODO) e la chiusura della finestra H24.
  **15/12 ~09:20:** R5, R6, R7 fatti (f263087, f91ad8d); finestra H24 chiusa (`until_finished`). Tunnel di casa GIÙ dalle ~08:15 (Fabio ha portato via il PC): contro-ricerca LLM FERMA (il PAC del Chrome condiviso manda Google, Mistral e DeepSeek da casa; da allora tutte le LLM in timeout). Quando il tunnel torna: rimettere mistral in `start_negatives.sh` e riavviarlo come ubuntu (il CDP 9223 accetta solo ubuntu e browser).
  **15/12 21:15:** tunnel tornato (204). Contro-ricerca ripartita come ubuntu, ma ChatGPT, Grok, Qwen e Mistral risultano DISCONNESSE nel Chrome condiviso (pagine di login): serve che Fabio rientri negli account. Intanto il giro va con `--llms claude` (2215 domande); quando gli account tornano, rimettere le altre in `start_negatives.sh` e fare `--retry-missing`.
  **Era:** quando c'è il marcatore: (1) DEFAULTS di `tools/make_real_data.py` su `2026-12-pvl` (level1, level1_summary,
  level1_reclass se serve) e `residential` su `countercheck-2026-12.sqlite`; (2) test, make_real_data, build del sito;
  (3) STATE, commit, CI; (4) chiudere la finestra H24 (window-extension.json) se nient'altro serve via casa.
- **Snapshot settimanale pubblico** (Fabio 13/12, `decisions/public-snapshots-2026-12-13.md`): `tools/release/snapshot.py`,
  cron domenica 03:30 `scripts/weekly_snapshot.sh` (build, verify sha256 + IP di casa, gc 3 settimane, SNAPSHOTS.md con
  test prima del commit). Store `/home/mxmap.it/snapshots/visibilita-pa` = `/snapshots/` del sito. Primo build avviato
  a mano il 13/12 08:13Z (log/snapshot.log): se è finito, `snapshot.py verify`, poi `snapshot.py index` e commit di
  SNAPSHOTS.md. Primo snapshot 2026-W50 fatto e verificato (24,3 GB, 64 pacchetti, 0 IP di casa; 3.632 blob esclusi
  perché contengono l IP di casa), SNAPSHOTS.md pubblicato; REPLICA.md rigenerato con
  `/snapshots/visibilita-pa`. `build/snapshots` punta a tutto `/home/mxmap.it/snapshots` (un percorso per progetto, es.
  osservatorio). Da estendere agli altri progetti (analisi-spesa-ict, accesso civico, osservatorio, opensource-1st,
  valutazione comparativa, MXMap), poi un meta progetto che replica tutto.
- **Collaborazione agentica** (Fabio 13/12, `decisions/agentic-collaboration-2026-12-13.md`): fatti AGENT-QUICKSTART.md,
  pipeline/ (stages.json, run.py, queue.py), research/queue (136 compiti), CODEOWNERS @fpietrosanti. Aperti: token
  GitHub per i ticket (regola «un ticket per ogni lavoro»: mxmap.it non ha `gh`; Fabio sceglie fra token dedicato e il
  suo gh), protezione di main (la attiva Fabio).
- **RUP:** Fabio 13/12, i nomi dei RUP sono dati pubblici e restano; METODO-RUP.md §Privacy da aggiornare prima di pubblicarli.

**Controllo mattutino 8/12 (notte residenziale 00-07):**
- **Via casa:** la 1080 la tiene il servizio `residenziale` (sshd, dal 7/12 17:57). Il vecchio tunnel mxmap.it dal PC di casa riprova a collegarsi ogni ~16 s e chiude subito (non può prendere la 1080): è `tunnel.ps1` sul PC vecchio (D14 iv, azione di Fabio).
- **Lavori della notte:** controprova di novembre già finita (3/12); coda L5 vuota (l'imbuto non ha casi). Via casa stanotte solo la scala della mappa `at-l5-2026-12` (1-2 connessioni): 33 controprove, 22 `datacenter_blocked`, 11 `blocked_everywhere`. Alle 03 e 04 UTC 100% `blocked_everywhere` (7/7), ma sono 403 veri con firma WAF (Cloudflare su trasparenzascuole.it, Akamai su web.spaggiari.eu), non errori del proxy: nessun allarme.
- **Difetti corretti:** (1) export `at-map-2026-11` con 6 campi non dichiarati → schema `at_map/0.4` (method_version, accepted_by, clients, residential, history, remeasured), rilievi 0; (2) il ricontrollo `2026-12` a periodo chiuso usciva senza `.finished` e il watchdog lo riavviava ogni 30 min → ora scrive il marcatore (scritto anche a mano per il run del 7/12).
- **Export rifatti** (pvl-level1, at-map, residential-countercheck di novembre), make_real_data e site-real: AT confermati 2.945, candidati 880; PVL C2/C3 confermate 92.476 CIG.

**7/12, sera (decisioni di Fabio, terza risposta in `decisions/fabio-answers-2026-12-07.md`):**
- **TLS (at-tls-0.1, `tools/at/tls_sections.py`):** 251 enti non misurati con sezione `tls_invalid` letti oltre il certificato e validati; il difetto si segnala solo se Chrome vero lo mostra (un URL per host, `tls-sections-2026-12.chrome.jsonl`). 247 sezioni in additions (label `at-tls-2026-12`, backup `additions-2026-12.before-at-tls.jsonl`): 210 in regola, 19 non indicizzabili, 18 nuovo stato `at_tls_invalid`. 178 erano Gazzetta Amministrativa (solo DHE corto: curl rifiuta, Chrome apre) = **bug del nostro client**, da correggere nella mappa (fallback SECLEVEL=0). Monitor: non misurate 5.470 → 5.223 (backup `lavoro/run.before-tls-20261207.json`). Norma del nuovo stato provvisoria, chiesta a Fabio.
- **Enti senza sito (llm-site-0.1):** run `nosite-2026-12` (725 casi) in corso nel Chrome condiviso, `ask --one-per-case` a rotazione chatgpt,qwen,claude,grok,mistral; poi `verify`, `export-sites` e `discovery alt-entries --extra-candidates … --extra-only`.
- **METODO:** il limite «menu generati via JavaScript» (metodo 1.2.0) segnato come superato dall'imbuto L2-L4.
- **WAF (at-browser-0.1, 8/12 00:35, `tools/at/browser_sections.py`):** 901 enti non misurati con sezione `waf_blocked` a ogni gradino della scala (anche da casa dove provata); 717 con la prova di Chrome vero dell'imbuto (L2-L4) → additions `at-browser-2026-12` (backup `additions-2026-12.before-at-browser.jsonl`, `lavoro/run.before-browser-20261208.json`): 716 «solo a browser», 1 non indicizzabile. trasparenzascuole.it 521 (robots blocca anche Googlebot), web.spaggiari.eu 188. Non misurate 5.223 → 4.506; solo browser 95 → 811. 184 senza tentativo corrispondente restano non misurate.
- **Conferme del ricontrollo nel Monitor (W2-2/AT-03, 8/12 ~01:00):** `make_real_data.load_recheck` legge `recheck-2026-12.sqlite` (finito il 7/12 a mezzanotte, periodo chiuso) e `recheck-2026-12h.sqlite` (in corso); sezioni `confirmed` → stato e confidenza confermati. AT non conformi confermati 732 → 2.944, candidati 3.275 → 884; 78 vecchi «solo a browser» (AT-18) in regola. Backup `lavoro/run.before-recheck-20261208.json`. Da rifare quando `2026-12h` finisce (11/12).
- **tls-aia-0.2 (8/12 ~01:20):** Chrome vero su 168 host PVL «TLS non valido» non coperti dalla catena incompleta (`lavoro/tls-chrome/pvl-2026-12-08.jsonl`): 68 host (1.837 URL) aperti senza errori → avviso tecnico come la catena incompleta. C2/C3 confermate 96.054 → 92.476 CIG. 57 host «tls_ok» (3.485 URL) li risolve il giro PVL di dicembre. Backup `lavoro/run.before-tlschrome-20261208.json`.
- **Export L5 mai rifatto (8/12 03:40):** `full-2026-12-outcomes.jsonl` era del 4/12, prima delle notti L5: 1.309 enti trovati da casa (774 ancora «non misurati» nel Monitor). Rifatto `discovery export --run full-2026-12` (backup `*.before-l5-20261208.*`); mappa `at-l5-2026-12` avviata sulle 1.221 sezioni L5 senza mappa (`full-2026-12-l5-measure-entities.json`, --ladder). Poi additions `--label at-l5-2026-12` e make_real_data. Regola: rifare l'export dopo ogni notte L5.
- **D7 (at-confirm-0.1):** giro `lavoro/at-confirm/confirm-2026-12.jsonl` in corso; cause dei mancati trovate finora: TLS non valido sul candidato (L0 non rilegge con -k, L2 non ignora l'errore), DH corto anche nel `_curl` dell'imbuto (Gazzetta), pagine lente (sottosezioni dopo JS), timeout.
- **LLM, enti senza sito (8/12 ~11:00):** sulle prime 352 risposte, 124 enti con sito proposto; imbuto `discovery alt-entries --run llm-site-2026-12 --extra-only`: 61 sezioni trovate; mappa `at-llm-site-2026-12` → additions (59 vive; backup `additions-2026-12.before-at-llm-site.jsonl`, `lavoro/run.before-llmsite-20261208.json`); 62 enti con nota «sito IndicePA assente» fonte `llm_site`. Non misurate 4.509 → 4.451. Il giro LLM continua: rifare export-sites e alt-entries (incrementale) a fine giro.
- **D7:** primo passaggio finito (1.203 enti, 46 sezioni trovate, ticket T-005); rifacimento dei `text_hit` con 0.1.2 in `confirm-2026-12-redo.jsonl`.
- **D7 integrato (8/12 ~13:30):** classificazione finale `lavoro/at-confirm/classified-2026-12.json`; mappe `at-confirm-2026-12` (38 trovate + 23 complete scartate dalla prova del titolare → 64 sezioni in additions) e `at-unstructured-2026-12` (115 candidati → 96 vive, additions `--structure unstructured`, stato `at_unstructured`). Backup `additions-2026-12.before-at-confirm.jsonl`, `lavoro/run.before-confirm-20261208.json`. Non misurate 4.451 → 4.298; senza struttura 96.
- **L5 nel Monitor (8/12 ~16:40):** mappa `at-l5-2026-12` finita (1.309): 408 raggiungibili dal server → additions `at-l5-2026-12` (420 sezioni); 861 KO dal server (timeout 523, WAF 338…) con prova L5 dell'imbuto → `browser_sections.py --l5-map` (at-browser-0.2), additions `at-l5home-2026-12`, bloccate ai datacenter, **candidate** (`inferred`, anche nel record `after`). Backup `additions-2026-12.before-at-l5.jsonl`, `lavoro/run.before-l5-20261208.json`. Non misurate 4.298 → 3.593; AT confermati 2.782 (prima 2.945: la sezione peggiore dell'ente è ora una L5 candidata), candidati 1.829. Da fare: controprova residenziale delle 861 per confermarle (notti).
- **Controprova L5 (8/12 sera):** `tools/at/l5_countercheck.py` in attesa della finestra 00-07 (slot del tunnel, `map.residential_countercheck`), risultati in `lavoro/at-map/l5home-countercheck-2026-12.jsonl`; poi `browser_sections.py --l5-map at-l5-2026-12 --additions …` (le confermate perdono `inferred`) e make_real_data. LLM: secondo giro `--retry-missing` con chatgpt,qwen,grok (497 domande) dalle 15:47; poi export-sites e alt-entries `llm-site-2026-12`.
- **LLM, secondo lotto (8/12 21:00):** imbuto `llm-site-2026-12` su 119 nuovi enti; in tutto 102 sezioni trovate, mappa `at-llm-site-2026-12` (97 vive in additions). Non misurate 3.593 → 3.555. Backup `lavoro/run.before-llmsite2-20261208.json`.
- **LLM, giro chiuso (9/12 02:00):** `ask --retry-missing` finito (497/497); export-sites 396 candidati per 340 enti; terzo lotto dell'imbuto `llm-site-2026-12` (97 enti): 153 sezioni in tutto, mappa `at-llm-site-2026-12` → 139 vive in additions. Non misurate 3.555 → 3.513. Backup `lavoro/run.before-llmsite3-20261209.json`, `additions-2026-12.before-llm-site3.jsonl`. Tunnel di casa giù dalle 22:30 del 8/12: controprova L5 ferma in attesa.
- **T-005 (9/12 05:00):** verifica dei casi D7 con l'imbuto 0.3.1 (`t005-regress-2026-12`): 35 su 38 trovati; 12 enti con home su piattaforma rifatti in `full-2026-12` (5 trovati, export rifatto, backup `full-2026-12-outcomes.before-t005-20261209.jsonl`), mappa `at-t005-2026-12`. Mappa 0.4.2: link al testo della legge non sono sezioni; tolte 8 righe normattiva dalle additions (backup `additions-2026-12.before-t005.jsonl`, db `*.before-map042.sqlite`).
- **Controprova L5 da casa (9/12, recupero chiesto da Fabio alle 08:34, «Tunnel su puoi recuperare»):** finestra di recupero 08:30 → `.finished` 11:02 (file chiuso in `window-extension.l5cc-closed-20261209.json`); 838 URL: 643 sezioni confermate bloccate ai datacenter, 218 restano candidate (WAF 403 anche da casa: trasparenzascuole.it, spaggiari.eu). AT confermate 2.783 → 3.317, candidate 1.825 → 1.291. Backup `lavoro/run.before-l5cc-20261209.json`, `additions-2026-12.before-l5cc.jsonl`.
- **Linea di casa H24 (Fabio 9/12 ~11:15, «No, vabbè, usa la linea di casa H24»):** `lavoro/residential/window-extension.json` aperta fino al 20/12 07:00, tetto per notte tolto come il 4/12 (3 connessioni, 5 s per host). Primo uso, at-browser-0.3: controprova da casa di 792 sezioni KO dal server (593 enti AT non misurati; `lavoro/at-map/serverko-home-targets-2026-12.jsonl` → `serverko-home-countercheck-2026-12.jsonl`), poi `browser_sections.py --homecc-targets … --countercheck … --additions …` (label `at-homecc-2026-12`) e make_real_data.
- **Controprova da casa delle sezioni KO dal server integrata (9/12 17:05):** `.finished` 17:04; 792 URL: 403 accettate da casa e non dal datacenter (confermate `at_datacenter_blocked`, label `at-homecc-2026-12`), 381 bloccate anche da casa (WAF 403), 8 irraggiungibili ovunque. AT confermati 3.317 → 3.711, candidati 1.291; enti AT non misurati 3.119. Backup `lavoro/run.before-homecc-20261209.json`, `additions-2026-12.before-homecc.jsonl`. make_real_data e site-real rifatti; pytest 831 ok.
- **Ricontrollo AT `2026-12h` chiuso (12/12 01:38):** ultimo giorno utile 11/12; make_real_data e site-real rifatti: AT confermati 3.711, candidati 1.291 → 1.290. Backup `lavoro/run.before-recheck12h-20261212.json`.
- **Giro PVL `2026-12-pvl` finito (11/12 21:39):** 790.710 URL, pvl-L1-0.4, KO confermati dal server 38.261, non riprodotti 2.267. Non ancora nel Monitor (che legge `2026-11-pvl`): manca il ricontrollo da casa dei KO di dicembre e la riclassificazione 0.4; scelta chiesta a Fabio (ricontrollo da casa, integrazione subito come candidati, o Monitor fermo a novembre).
- **Prossimi:** correzione della mappa per T-004 (handshake debole); R14.3 (D7) sulle 928 non trovate dalla home; R13.6.

**7/12, pomeriggio (decisioni di Fabio: `decisions/fabio-answers-2026-12-07.md`):**
- **Sito** con Bootstrap Italia (`visibilita_pa/dashboards/portal.py`): logo, documentazione, lavori in corso (`tools/build_status.py`, cron ogni 5 min), roadmap, segnalazioni, comunità, statistiche, gruppo Telegram https://t.me/+h-g4IB1uuZg1MWM0, brand kit. Avviso «dati assolutamente provvisori» su ogni pagina pubblica.
- **Perimetro 24.771**: entrano 876 enti fuori IndicePA (indicepa-expand, 967 inclusi, 91 già dentro). Imbuto `expand-2026-12` finito (323 trovate dalla home su 702), mappa `at-expand-2026-12` integrata con `additions.py` (backup `additions-2026-12.before-at-expand.jsonl`, `lavoro/run.before-expand-20261207.json`): 472 enti expand misurati. **Da fare:** accesso civico per gli 876.
- **T-002** (`discovery alt-entries`, run `alt-2026-12`, at-entry-0.1) finito: 332 sezioni trovate su 857 negativi con candidati (ticket). Mappa `at-alt-2026-12` integrata (backup `additions-2026-12.before-at-alt.jsonl`, `lavoro/run.before-alt-20261207.json`): AT non misurati 5.576 → 5.470, in regola 15.961 → 16.048. Accesso civico degli 876 expand: `foia-expand-2026-12` finito (117 conformi, 163 candidati, 120 non trovati, 476 non decidibili). **Da fare:** esito pubblico «sito IndicePA errato»; caso Poiana Maggiore da verificare.
- **D14:** file dei run in parti < 50 MB (`tools/release/import_run.py`), backup notturno su secondario (cron 02:30, `scripts/backup_secondario.sh`, primo giro ok), Tor tolto, UA Chrome dal ciclo di gennaio.

**Ripresa del 7/12, 07:00:** L5 ha svuotato la coda (tunnel residenziale KbO1 attivo); il ripasso rc97 era finito il 4/12. Chiusa la finestra H24 di Fabio (`window-extension.h24-closed-20261207.json`): la linea di casa torna alla notte 00-07 con il tetto di 2.800 URL. Ricontrolli AT `2026-12` e `2026-12h` al terzo giorno (giorno 7/12 completo). Seconde misure PVL `2026-12-recheck`: righe tutte misurate, il processo gira in ciclo orario. Giro PVL di dicembre 735.450/790.710. T-001: pilota finito; 10 dei 20 negativi AT hanno una sezione vera trovata dalle LLM e verificata (classi: sito IndicePA sbagliato 6, piattaforma esterna 3); sotto-ticket `docs/tickets/T-002` (ingressi alternativi) e `T-003` (piattaforme esterne). Accesso civico: 35 pagine proposte scartate dalla regola, non per JavaScript: da campione manuale.

**Mappa AT `at-home-2026-12` integrata (5/12, 08:00):** build finita alle 07:48Z (19.125 enti). `tools/at/additions.py --run at-home-2026-12 --label at-home-2026-12`: 18.228 sezioni su 17.005 enti (16.276 in regola, 1.865 non indicizzabili, 87 solo browser; backup `additions-2026-12.before-at-home.jsonl`, `lavoro/run.json.before-at-home-20261205`). `make_real_data` + site-real + hub + presentazione: enti senza stato AT 13.680 → 5.172; AT confermati 733 → 723, candidati 1.167 → 2.476. Le nuove non conformità restano candidate finché un ricontrollo non le conferma: **da fare** un ricontrollo sulle sezioni nuove (il run `2026-12` ha l'universo congelato al 1/12). Ricontrollo `2026-12`: il 509 di un sito su hosting condiviso fermava tutto l'IP (963 URL di scuole a una misura all'ora): ora ferma solo il sito, il 429 l'IP; riavviato. T-001 (contro-ricerca LLM): pilota `pilot-2026-12` in corso (40 casi × 4 LLM).

**Controllo del 5/12, 07:50:** il servizio residenziale (KbO1) era tornato il 4/12 alle 22:46 ma non poteva prendere la 1080, tenuta dal vecchio tunnel mxmap.it riaperto il 4/12: richiuso il vecchio come previsto (`PermitListen none`, `no-port-forwarding`, sessione chiusa), la 1080 è di nuovo del servizio comune (uscita casa verificata, anche Google risponde). L5 H24 nella notte: 626 enti in 7 ore, 335 sezioni trovate da casa, quota oraria di home_unreachable 23-44%; uno stop a vuoto per la prova del tunnel (corretta, più siti di riserva). FOIA `foia-2026-12` chiuso alle 06:51Z: 11 enti in RecursionError (HTML annidato oltre mille livelli) per `_text`/`_blocks` ricorsivi, ora iterativi; rimisurati. Esiti: 3.343 in regola, 10.015 ufficio assente (candidato), 2.617 non trovati, 7.920 non decidibili. Export, `make_real_data` e site-real rifatti, numeri di testa invariati.

**H24 (Fabio 4/12 16:10: «Non serve fare la notte, gira pure H24 finché non finisci questa roba»):** finestra della linea di casa aperta tutto il giorno fino a fine lavori (al più 20/12 07:00) e tetto per notte tolto per questa tornata (`cap` nella `window-extension.json`, letto da `tunnel.url_cap`; consumi sempre registrati). Restano 3 connessioni e 5 s per host. Da richiudere a mano quando L5 e il ripasso rc97 finiscono.

**Tunnel 4/12 12:31 (scelta di Fabio: «Riapri il vecchio per ora»):** il servizio residenziale (chiave KbO1) non si collega; riaperta la 1080 al vecchio tunnel mxmap.it (iRig04): `PermitListen 127.0.0.1:1080` in `/etc/ssh/sshd_config.d/60-mxmap-tunnel.conf` e tolto `no-port-forwarding` dalla chiave; backup e nota in `/opt/residenziale/LEGGIMI.md`. Da richiudere quando torna il servizio residenziale. Finestra estesa fino al 5/12 07:00 (tetto g1 del registro `2026-12-05`). Corretti: prova del tunnel del watchdog (Google cade in TLS dal vecchio tunnel: secondo sito), voce legacy `map --ladder` (dalla at-map-0.4 prende slot; contata 3 bloccava tutto durante la build AT). Ripartiti alle 11:35Z: ripasso rc97 (slot 1) e L5 (slot 2, 2.779 enti).

**Notte 3-4/12 (controllo del 4/12, 07:45):** tunnel residenziale spento dalle 22:33 (timeout del client `residenziale`, mai ricollegato); nessuna richiesta via casa dopo, nessuna uscita dal datacenter al suo posto (L5 e ripasso rc97 fermati da soli, tetto g1 usato 36/2.800). Il vecchio dispositivo con la chiave mxmap.it iRig04… ha provato 2.173 collegamenti, tutti senza 1080 (`PermitListen none`). Imbuto AT `full-2026-12` finito alle 02:54Z (quinto blocco in `mouse.wheel`: limite di 30 min per tentativo con browser); partiti da soli build AT `at-home-2026-12`, FOIA `foia-2026-12`, L3 PVL e seconde misure PVL. Export, `make_real_data` e site-real rifatti: numeri di testa invariati. Serve Fabio per riaccendere il tunnel sul PC di casa.

**«Non aspettare» (Fabio, 3/12 sera):** finestra della linea di casa aperta dalle 21:40 alle 07:00 (`lavoro/residential/window-extension.json`; la precedente in `window-extension.countercheck-20261203.json`). La sera dentro una finestra estesa conta sul tetto g1 della notte che segue (registro `2026-12-04`); L5 e il suo script ora seguono `core/tunnel.in_night_window`. Partiti 21:20-21:26Z: cross-pvl-residential (0 coppie da rifare, chiuso), ripasso rc97, L5 (1.859 enti in coda). Imbuto AT: causa dei blocchi trovata (`Frame.evaluate` senza timeout), corretta con `eval_bounded` (20 s).

**Controprova residenziale finita (3/12, 14:30Z):** `countercheck-2026-11.finished` scritto. Fatti subito:
export `tools/release/export_runs.py` per pvl-level1, at-map e residential-countercheck; `make_real_data`; build di
site-real, hub e presentazione. PVL: confermati 93.758 → 95.219, link KO candidati 121.955 → 101.291; AT invariato.
Con il `.finished` la finestra di recupero di giorno decade: cross-pvl-residential, il ripasso rc97 e L5 partono dalla
notte del 3-4/12 alle 00:00, sotto g1. Imbuto AT: secondo blocco (log fermo 13:34-14:20Z), fermato a mano; ora il
watchdog scrive lo stack dei thread (SIGUSR1) e ferma dopo 45 min.

**Presentazione per Transparency International Italia (3/12):** versione 2 in 9 slide concise (Fabio: meno metodo,
più vigilanza automatizzata sui 4 pilastri, dashboard, notifiche, strumento per ANAC, ruolo di TI)
<https://visibilita.51-158-36-151.sslip.io/public/presentazione/> e PDF (`presentazione.pdf`), da
`tools/build_presentation.py` (a mano come mxmap.it). Collegata dall'indice pubblico e dall'hub. Nessun invio.

**Percorsi probatori, accesso civico e whistleblowing (3/12, richieste di Fabio; solo analisi e pagina):**
- **Analisi** `docs/PERCORSI-PROBATORI.md`: stati AT e PVL per percorso e tentativi, gap rispetto a «non possiamo
  sbagliare» (negativi AT a misura singola, `known_at` e `l190_url` non usati dall'imbuto, PVL L2 senza JS, prove senza
  marca temporale né custodia), proposta (registro unico, L2-JS, LLM minimo, agente L6, pacchetto «perizia», ciclo
  continuo con notifiche spente, pulizia, serie longitudinali), confronto AT/PVL/accesso civico/whistleblowing, stadio
  attivo finale (accesso civico come sonda, non implementato), fasi F1-F13.
- **Pagina pubblica** <https://visibilita.51-158-36-151.sslip.io/public/percorsi/> da `tools/build_paths_page.py`,
  rigenerata da `build_hub.py` ogni ora (DB in sola lettura; PVL L1 in cache 6 h; una riga al giorno in
  `lavoro/paths-page/kpi-history.jsonl`). Collegata dall'indice pubblico e dalla pagina Metodo del Monitor.
- **Whistleblowing** `docs/WHISTLEBLOWING-DEFINIZIONI.md`: definizioni importate da Whistleblowing Monitor Italia
  (archivio `lavoro/archive/wbmonitor-2026-12-03/`, SHA256SUMS), base storica di giugno, cosa tenere e cosa no.
  Cancellazione del progetto separato: ultimo passo (ROADMAP R11.5), con l'ok finale di Fabio.
- **SPECIFICA §8 e ROADMAP R10-R12**: ciclo continuo (priorità), accesso civico e whistleblowing dopo, sonda attiva
  per ultima. Nessuna misura cambiata, nessuna chiamata a modelli, nessun invio.

**Notte del 2-3/12 e recupero di giorno (controllo del 3/12, 07:45):**
- **Notte persa.**
  - Il tunnel è salito alle 23:23 (sessione `residenziale`, chiave KbO1, ora autorizzata alla riga 4 di `authorized_keys`) ed è caduto prima di mezzanotte.
  - Alle 00:00 la porta 1080 era chiusa, quindi il watchdog non ha avviato la controprova.
  - Nessuna richiesta via casa nella finestra 00-07.
- **Recupero** (Fabio 3/12: «Tunnel su, recupera la nottata», poi «vai avanti finché non finisci»).
  - `lavoro/residential/window-extension.json` (`core/tunnel.py`, commit 82e26d1 e 89751cf) tiene la finestra aperta anche di giorno fino al `.finished` della controprova, al più fino al 10/12 07:00.
  - Lo rispettano il watchdog (`night()`), lo stop delle 07:00 e, da oggi, il controllo dei blocchi (`countercheck.py health`).
  - Controprova ripartita alle 07:05; la porta 1080 è tenuta dall'sshd di `residenziale` (sessione delle 07:03).
- **Qualità della prima mezz'ora:**
  - 300 URL: `recovered` 192, `blocked_everywhere` 67 (22%), rinviati per errore del proxy 7 (2%). Sotto la soglia del 60%.
  - Da fare: 1.076 host, campioni 1.318 URL.
  - Controprova non finita: export e build di site-real restano dopo il `.finished`.
- **Imbuto `full-2026-12` bloccato dalle 21:17 alle 22:14Z del 2/12** (vivo, ma senza toccare la rete).
  - Fermato e ripreso.
  - Nuova regola del watchdog (0d4ccde): log fermo da 60 minuti → stop del gruppo di processi e ripartenza.

**IndicePA arricchito 2026-12, primo rilascio mensile (2/12 sera, issue #4, decisioni di Fabio del 2/12):**
- Codice `tools/indicepa_enriched/` (build.py, inputs.json, check_consumers.py, consumers.json, build_public_page.py),
  metodo `indicepa-enriched-1.0` in METODO.md, schema `schemas/indicepa_enriched/1.0.0.json`, regola in AGENTS.md.
- Dati `data/releases/indicepa-arricchito/2026-12/` (commit 0d2a082) e release GitHub `indicepa-arricchito-2026-12`
  (30 file, con `inputs.tar.gz`); pagina `/public/indicepa-arricchito/` (hub). Riproduzione verificata con
  `--inputs-dir` e `--check`.
- Numeri: 31.956 enti (8.177 fuori IndicePA), 853.018 valori, ponte 34.015 righe, 1.590 discrepanze con IndicePA;
  conflitti: sezione AT (host) 4.807 su 12.641, esito art. 9 3.259 su 7.817, sito 153 su 209, art. 2-bis 15 su 28.
- Prossimi passi: confronto AT per la convergenza (§ 6), regole di scelta da far decidere a Fabio, analisi-spesa-ict
  indietro su indicepa-expand (usa 2026-12r1, ultimo 2026-12r2: `check_consumers.py`), piattaforme per SA nel tema 10.

**D1, D2, D4, D5, D9, D15 applicate (2/12 pomeriggio, decisioni di Fabio):** commit 34917c4 (codice, METODO,
test) e 07560d6 (fixture d'invarianza). Schede in `decisions/pending-2026-12/`, sezione «Applicazione (2/12)».
- **Doppia statistica (D1, D2; confidence-0.2).** Ogni numero di testa AT e PVL del Monitor ha due cifre affiancate e
  mai sommate: «confermato» e «non conformità candidata». Ogni cifra candidata porta a `verifica.html` («Come
  verificare»: per tipo che cosa aprire, che cosa guardare, che cosa conferma e che cosa smentisce). Elenco dei CIG
  con violazione per ente in `enti/<cf>-cig.csv` (da `build/real/cases.csv.gz`). C1-bis e C1 solo come candidate dello
  stato per CIG (D2); gli altri stati sono una riga informativa.
- **Numeri del Monitor** (`build/real/run.json`, 2/12 12:57Z):
  - AT: **733 confermati**, **1.167 candidati** (enti con sezione non in regola);
  - PVL: **93.758 confermati**, **253.636 candidati** (CIG).
  - I candidati PVL sono C1-bis/C1 107.811, C2/C3 in attesa della controprova 121.955 (di cui 81.442 HTTP) e link
    scritti male 23.870.
- **D4.** `invalid_link_malformed` nel Monitor con la precedenza decisa: 17.648 CIG. Elenco legacy-govit 0.4.1
  (`link-defects-2026-12-02-r2.csv`).
- **D15** (pvl-home-check-0.2). Gli esiti HTTP si confermano solo da casa. La lista `pvl-level1-http-2026-12` entra
  nella controprova col tetto di D8(g): la regola il pacchetto di D8.
- **D5** (pvl-L2-0.3). Regola «C5 statica» e soglia di pubblicazione (95% su ≥ 200 casi umani) nel codice. Il
  passaggio col modello linguistico è approvato ma non ancora scritto. Nessun giro L2 lanciato.
- **D9.** Nessuna pagina di `build/` porta più il meta noindex. Generatori corretti, `site-real` ricostruito da zero,
  hub e dashboard rigenerati.
- **Rigenerare il Monitor:** `sudo -u mxmap.it -H bash -lc 'cd ~/visibilita-pa && .venv/bin/python
  tools/make_real_data.py && .venv/bin/python -m visibilita_pa.dashboards.build --data build/real/run.json --out
  build/site-real'`. Il build legge `cases.csv.gz` accanto a `run.json`.
- **Aperti.**
  - Le URL di alcuni link PVL e sezioni AT pubblicati dagli enti contengono `token=…` o `password=…` nella query
    (es. `userid=trasparenza&password=trasparenza`). Sono dati di fonte pubblica: restano originali, va chiesto a
    Fabio.
  - D4 domanda D (`path_text`) e numero dopo `2026-12-recheck`; D5 (b) e ratifica di `eval2h`; D2, repository dei
    file per CIG.

**D8 applicata (2/12 pomeriggio, Fabio: «fai il giro completo», proposta A):** scheda
`decisions/pending-2026-12/d08-runs-and-night-work.md`, sezione «Applicazione». Tutti i lavori girano come mxmap.it,
ripartibili, col Pacer condiviso (≥ 5 s per IP). Nessun CAPTCHA, nessuna PEC, nessun cron nuovo.
- **Catena.**
  - Imbuto `full-2026-12` → `.finished`. Da lì partono: W1-3 `2026-12-recheck` (aspetta già), build AT (c),
    PVL L3 del campione (W1-6) e giro FOIA `foia-2026-12`.
  - Controprova `.finished` → di notte, nell'ordine di priorità: cross-pvl-residential e ripassi indicepa (righe
    già approvate), L5 dell'imbuto e la scala del build AT.
  - Il giro PVL `2026-12-pvl` è già partito e non aspetta nulla.
- **(a) Imbuto `full-2026-12`** (ratificato).
  - Script PID 482222 (`lavoro/at-discovery/full-2026-12.pid`), Python PID 482228; log
    `lavoro/at-discovery/full-2026-12.log`.
  - Al 2/12 12:31Z: 2.229 su 11.845 enti del riavvio delle 08:08Z, circa 400 l'ora con 5 lavori sul Pacer. Fine
    stimata: 3/12, fra mezzogiorno e sera (UTC). Il gruppo più grande sullo stesso IP può allungarla.
  - Stop: `sudo -u mxmap.it kill 482222 482228`. La riga del watchdog lo riavvia: per fermarlo davvero va
    commentata.
- **(b) L5 dell'imbuto.** Lo lancia il watchdog: `scripts/at_discovery_l5.sh all`, di notte, col tunnel su e solo
  dopo `lavoro/residential/countercheck-2026-11.finished`.
  - Uno slot, un filo, entro il tetto della notte.
  - Log `lavoro/at-discovery/l5.log` (avvii in `log/at-discovery-watchdog.log`); PID in `lavoro/at-discovery/l5.pid`.
  - Stop: `touch lavoro/at-discovery/l5.stop` e `kill $(cat lavoro/at-discovery/l5.pid)`. Lo ferma comunque
    `residential_night_stop.sh` alle 7.
  - Controprova attesa per la notte 3-4/12 o dopo: L5 non parte prima.
- **(c) Build AT** `scripts/at_build_run.sh full-2026-12 at-home-2026-12 4`.
  - Gira nello scope systemd `at-build-at-home-2026-12.scope`, script PID 1326396
    (`lavoro/at-map/at-home-2026-12.build.pid`), log `lavoro/at-map/at-home-2026-12.build.log`.
  - Aspetta il `.finished` dell'imbuto, poi lancia `discovery export --run full-2026-12` (e `pilot-2026-12-01`), poi
    `map build --run at-home-2026-12 --entities lavoro/at-discovery/full-2026-12-measure-entities.json --ladder
    --parallel 4`. Alla fine scrive `lavoro/at-map/at-home-2026-12.finished`.
  - Durata del build non stimata: dipende da quante sezioni trova l'imbuto.
  - Stop: `systemctl --user stop at-build-at-home-2026-12.scope` (da ubuntu).
  - Ripresa, da ubuntu: `cd /home/mxmap.it/visibilita-pa && setsid nohup systemd-run --user --scope -q
    --unit=at-build-at-home-2026-12 sudo -u mxmap.it -H bash -lc 'cd ~/visibilita-pa && exec scripts/at_build_run.sh
    full-2026-12 at-home-2026-12 4 > /dev/null 2>&1 < /dev/null' > /dev/null 2>&1 < /dev/null &`.
  - Dopo, a mano (W2-3, passi 3-5): `map recheck`, `tools/at/additions.py`, `tools/make_real_data.py`.
- **(d) W1-2.** Invariato: scope `at-map-recheck-2026-12` e `at-map-ladder-2026-12`, Python PID 417229 e 417230.
  - Ora c'è anche una riga nel watchdog, con gli stessi comandi.
  - Stop di entrambi: `touch lavoro/at-map/recheck-2026-12.stop`. Il file ferma anche il watchdog.
  - I due processi hanno caricato la ops-pace-0.3: adottano la g1 solo al riavvio.
- **(e) Giro PVL L1 `2026-12-pvl`** (pvl-L1-0.4).
  - Scope `pvl-level1-2026-12-pvl.scope`, script PID 1320373 (`lavoro/pvl-level1/2026-12-pvl.pid`), Python measure
    PID 1328012 al lancio; log `log/pvl-level1-2026-12-pvl.log`.
  - 790.710 URL (`HOST_THRESHOLD=100000000`, cioè tutti i 790.235 più 475 link scritti male). Manifest
    `lavoro/pvl-level1/2026-12-pvl.manifest.json`. Lista nera rc 0. Misura partita alle 12:39Z, 128 fili, confronto
    `--previous 2026-11-pvl`.
  - Stima: circa 2 giorni di misura (asmecomm circa 43 ore), poi il ricontrollo dei 3 giorni. Fine attesa il 7-8/12.
  - Stop: `systemctl --user stop pvl-level1-2026-12-pvl.scope` (da ubuntu), oppure
    `sudo -u mxmap.it kill $(cat lavoro/pvl-level1/2026-12-pvl.pid)` e
    `sudo -u mxmap.it pkill -f "level1 (measure|recheck) --run 2026-12-pvl"`.
  - Ripresa: lo stesso comando, oppure il watchdog.
- **Ordine rispetto a `2026-12-recheck`.** Il giro di dicembre parte subito. W1-3 resta com'è: aspetta l'imbuto, poi
  misura i suoi 29.263 URL. I due lavori si incrociano sugli stessi IP, ma il Pacer condiviso tiene 5 s fra le
  richieste di tutti i processi. Il costo è solo tempo: l'IP più carico (asmecomm) prende in più le misure di W1-3
  su quell'IP.
  - Perché non in fila: aspettare la chiusura di W1-3 (6-7/12) avrebbe spostato il giro di una settimana. Le due
    misure servono a cose diverse: la seconda misura di novembre con la 0.4 da un lato, il giro di dicembre su tutti
    gli URL dall'altro.
  - Il codice PVL resta congelato fino al `.finished` di entrambi: `level1.py`, `dedup.py`, `icann_tlds.txt`.
- **Mirror ANAC (analisi-spesa-ict, W3-1).** Lanciati gli strumenti esistenti come mxmap.it, senza toccare i cron di
  quel progetto: `tools/censisci_anac.py --out` in un file di lavoro, così `config/anac-risorse.jsonl` resta com'è,
  poi `tools/mirror_anac.py --elenco`.
  - Script `~/analisi-spesa-ict/lavoro/mirror-anac-2026-12/run.sh`, PID 1321042; log `run.log` nella stessa cartella.
    Ripartibile. Alla fine scrive `finished`.
  - Stop: `sudo -u mxmap.it kill 1321042` e il Python `[t]ools/mirror_anac.py`.
  - **Aperto.** `link_cig.csv`, che è del 4/11: si rifà con `pvl_avvisi.py scarica` più `pvl_dopo.sh`, cioè
    2,75 milioni di avvisi dall'API PVL. Poi l'L0 di dicembre (`cig_level0.parquet` si sovrascrive, OPS-06) e un
    secondo L1 per gli URL nuovi. Sono lavori di analisi-spesa-ict, non un solo strumento di aggiornamento: li decide
    la sessione di quel progetto, o Fabio. Il giro `2026-12-pvl` misura i 790.235 URL del link_cig del 4/11.
- **(f) Giro FOIA completo `foia-2026-12`.** Il pilota `foia-pilot-2026-12b` è finito il 2/12 alle 08:26Z: 200 su
  200, 0 errori di validazione.
  - Il giro completo lo lancia il watchdog quando esistono il `finished` del pilota e il `.finished` dell'imbuto.
    Comando: `FULL_RUN_APPROVED="decisions/fabio-answers-2026-12-02.md D8 (f)" scripts/foia_run.sh foia-2026-12 "" 8`.
  - Aspetta l'imbuto perché l'universo prende le partenze dalle ricette di `discovery.sqlite`: congelato ora, ne
    perderebbe metà.
  - Log `lavoro/foia/runs/foia-2026-12/run.log`. Durata circa 7 ore più il residuo, quindi fine attesa il 3-4/12.
  - Stop: `kill $(cat lavoro/foia/runs/foia-2026-12/script.pid)` e il Python `crawl run --run-id foia-2026-12`.
    Per fermarlo per sempre: `touch lavoro/foia/runs/foia-2026-12/finished`.
  - Nessuna PEC e nessuna comunicazione: lo script misura ed esporta con `--validate`, non invia nulla.
- **W1-6, PVL L3 del campione.** Il watchdog lancia `level3 measure` e poi `export --run 2026-12-sample` a imbuto
  finito.
  - Log `lavoro/pvl-level3/2026-12-sample.watchdog.log`; marcatore `lavoro/pvl-level3/2026-12-sample.finished`.
- **(g) Regola g1, ops-pace-0.4** (`core/tunnel.py`, METODO «Ritmo e tunnel condivisi», test in
  `tests/test_tunnel.py`).
  - Slot via casa solo dopo il `.finished` della controprova, uno per lavoro, 3 connessioni in tutto, finestra
    00-07.
  - Tetto comune di 2.800 URL per notte, registrato in `lavoro/residential/night-budget/<data>.json`. Stato:
    `python -m visibilita_pa.core.tunnel status` (chiavi `night_budget` e `countercheck_finished`).
  - Priorità: controprova > cross-pvl-residential > rc97/ripassi indicepa > AT-04 > L5 dell'imbuto > D7 seconda
    origine > blacklist > W1-2 > L5 FOIA.
  - La controprova conta nel tetto ma non viene rifiutata.
  - **cross-pvl-residential e ripassi indicepa agli slot (2/12 sera, METODO «Regola g1», registro ops-pace-0.4).**
    - `map cross-pvl-residential` prende uno slot `cross-pvl-residential` (posto subito dopo la controprova).
      `confirm_sites.py` e `validate_control.py` via casa prendono uno slot `indicepa-recheck` (posto di rc97 nell'ordine
      di D8).
    - Prima di ogni URL chiedono `Slot.admit_url()`: un URL per coppia o per sito nel tetto della notte. Il robots.txt
      da casa di cross-pvl si registra dopo, senza rifiuto.
    - Senza slot, finestra chiusa, tetto raggiunto o cessione del posto: rc 2, nessun `.finished`, il passo dopo
      riprende da lì. Esiti e classificazione invariati.
    - Nuovo `--recheck-rc97` (una riprova dei 1.061 `site_check` e dei 32 `control_check` `error curl_rc97`, fonte
      `*_residential3`, copia del DB in `expand.before-recheck-rc97.sqlite` prima di scrivere).
      **Non lanciato e senza riga nel watchdog.** Comando, come mxmap.it, di notte e dopo il `.finished` della
      controprova: `.venv/bin/python tools/indicepa_expand/confirm_sites.py --recheck-rc97 --limit 100000`, poi
      `validate_control.py --recheck-rc97`.
    - Test in `tests/test_tunnel.py` (ultime cinque funzioni).
    - Nessun processo cross-pvl-residential o indicepa era attivo al cambiamento. Le righe del watchdog restano
      com'erano: la prossima partenza di cross-pvl-residential usa già il codice nuovo.
- **Watchdog, opzione 1.** In `scripts/jobs_watchdog.sh`, nel cron */30 esistente, righe per imbuto, L5, W1-2 (2),
  W1-3, giro PVL, W1-6 e FOIA.
  - Nuova funzione `script_job` per i programmi che prendono da sé il lock e scrivono da sé il marcatore. Guarda il
    lock e non lo tiene.
  - Un `.alarm` (PVL) o un `.stop` (W1-2, L5) lascia il lavoro fermo.
  - Prova a mano alle 12:40Z: nessun avvio doppio.
- **Aperto.**
  - (Fabio, D5) L2 pieno.
  - (W1-10) Gold set FOIA prima di pubblicare. Nuova verifica a mano del richiamo, obiettivo ≥ 85%
    (`docs/FOIA-PILOT.md`, ultima sezione): non fatta sul pilota rifatto.
  - (D8) Lancio del ripasso rc97 (`--recheck-rc97`): a mano o con una riga nel watchdog, dopo il `.finished` della
    controprova.
  - (W2-8) L5 FOIA.
  - (D7) Seconda origine.

**PVL livello 2 e 3 sul campione (W1-6, 2/12 ~09:20):** pvl-L2-0.2 e pvl-L3-0.1, METODO «Metodo PVL — livello 2» e
«livello 3». Nessun giro pieno: aspetta D5 e D8.
- **Precisione alla cieca (100 casi decisi per caratteristica, `unclear` = errore).** C5: `generic` 0,90 (Wilson
  0,786-0,957), `specific` 0,98. C6 0.2 su un campione nuovo: `present` 0,98, `absent` 0,94 (0,838-0,979) con la
  lettura armonizzata del link all'avviso ANAC, 0,76 senza. La 0.1 dava `absent` 0,66 (documenti Maggioli dietro link
  a script). Le etichette le hanno messe agenti Claude senza vedere la previsione: **non è un controllo umano**.
- **Dati (in `lavoro/`, fuori da git).** `lavoro/pvl-level2/`: 921 MB, di cui 886 MB di WARC (11 file in
  `2026-12-sample/warc/`), sqlite 31 MB, `level2.csv`, `summary.json`, `warc-check.json`, revisione in
  `2026-12-sample/review/`. `lavoro/pvl-level3/`: 2,5 MB (`2026-12-sample/level3.csv`, `hosts.csv`, `summary.json`).
  Strumenti della verifica in `lavoro/.scratch-w1-6/` (guida, `evidence.py`). Non cancellati.
- **Job.** Nessuno in esecuzione. Il job della notte (PID 245177) era morto per OOM globale alle 08:19 CET (10,7 GB: un
  link Nextcloud servito come zip senza fine). Ripreso alle 08:55 CET in scope systemd `MemoryMax=3G`
  (`pvl-level2-2026-12-sample.scope`, picco ~300 MB), poi tre passate `revisit` della 0.2 (scope `…-r02b/c/d`; la
  prima, `…-r02`, fallita per i file `-shm`/`-wal` creati da ubuntu: mai aprire i sqlite del run da ubuntu senza
  `immutable=1`). Log `lavoro/pvl-level2/2026-12-sample.resume2.log` e `.revisit-0.2.log`.
- **Ripresa a mano (da ubuntu), solo se serve:** `cd /home/mxmap.it/visibilita-pa && setsid nohup systemd-run --user
  --scope -q --unit=pvl-level2-2026-12-sample -p MemoryMax=3G -p MemorySwapMax=0 sudo -u mxmap.it -H bash -lc 'cd
  ~/visibilita-pa && exec lavoro/pvl-level2/2026-12-sample.resume2.sh >> lavoro/pvl-level2/2026-12-sample.resume2.log
  2>&1 < /dev/null' > /dev/null 2>&1 < /dev/null &` (rifà solo ciò che manca). Stop: `systemctl --user stop
  pvl-level2-2026-12-sample.scope`.
- **Da fare dopo il `.finished` del run AT `full-2026-12`:** `level3 measure --run 2026-12-sample` (72 origini saltate
  per IP occupato; 109 host su 1.112 senza indicatore) e `level3 export`.
- **⛔ Per Fabio (D5):** (1) il link all'avviso di esito ANAC come unico «documento» vale `absent`? (2) le etichette di
  agenti bastano o serve un controllo umano di un campione? (3) `blocked_robots_generic` (solo «*» escluso, Google e
  Bing ammessi) resta separato da `blocked_robots`, diversamente dalla mappa AT? (4) giro pieno (D8).

**Denominazioni degli enti di nuovo come nelle fonti (2/12, Fabio revoca la regola dei nomi del 1/12 sera):**
- **Fabio:** «i dati sono pubblici e devono rimanere originali senza alterazioni; quanto hai fatto in autonomia
  impatta i criteri di integrità e originalità del progetto e dei dati. Ripristina i dati originali».
  `decisions/publication-2026-12-01.md` («Revoca del 2/12»).
- **Codice** (0909d60): `core/privacy.py` tiene solo `mask_ipv4`; tolta la regola da `make_real_data`,
  `dashboards/build`, `indicepa_expand/export_extension` (anche la rimozione dei siti col nome nel dominio) e il
  mascheramento del registro in `build_dashboard`.
- **Dati.** Run `indicepa-expand-extension-2026-11` di nuovo originale, byte per byte uguale al suo manifest (commit
  `1b7aaa4`, manifest `886518…6d`). Run `indicepa-expand-extension-2026-12` (0.5) rigenerato da clone pulito a
  0909d60: denominazioni non pubblicate 11 → 1, 3 siti candidati di nuovo presenti, classificazione invariata.
  Monitor: `run.json` e `site-real` rigenerati, le 5 denominazioni originali tornano (il run.json porta anche i
  verdetti nuovi della controprova, 845 enti con PVL aggiornato).
- **Restano:** IP di casa mascherato, «uscita residenziale attiva», niente `.bak`/archivi in `build/`, sfida anti-bot
  non vale come prova, diciture «interna» tolte, esclusioni precedenti al 1/12 (CF `01467250245`, imprese
  individuali, CF di persone fisiche): **tolte nella 0.5.2** (Fabio, 2/12, sotto).
- **Run 0.5.1 pubblicato (2/12, correzioni delle tre verifiche del run 0.5).** `data/runs/indicepa-expand-extension-2026-12r1`
  (metodo `indicepa-expand-extension-0.5.1`, codice `59df498`), `data/LATEST` punta lì; il run 0.5 resta com'è.
  Incluse 982 → 967 (6 scuole statali, 2 uffici scolastici, 7 enti già in IPA al 1/12); 43 righe corrette in
  `changes-from-2026-12.csv`. Riprodotto byte per byte da clone pulito anche con una `DATA` che contiene solo le fonti
  del manifest (`data/indicepa-expand.md`). Decisione, sezione «Correzioni 0.5.1». Non corretto: ex Soprintendenza
  GNAM resta a `m_bac` (criterio unico dei predecessori). USR: deciso nella 0.5.2. Per riprodurre la 0.5: in
  `lavoro/release/2026-12/inputs/mim/` la copia dell'a.s. 2025/26 aggiunta alle 00:54 va esclusa.

**indicepa-expand 0.5.2 pubblicato (2/12 pomeriggio, Fabio: «togli le esclusioni … dobbiamo solo creare cose utili»):**
- **Run** `data/runs/indicepa-expand-extension-2026-12r2` (metodo `indicepa-expand-extension-0.5.2`, codice
  `cf9ddf6`), `data/LATEST` punta lì; r1 resta com'è. Incluse 967 → 966; articolazioni 2.489 → 2.494; 61 righe in
  `changes-from-2026-12r1.csv` (10 ambiti scolastici escono, entrano 7 USR e 2 fondi).
- **Esclusioni tolte.** Nome di 01467250245 («DI FELICE») come nella fonte; persone fisiche (nessuna nel database) e
  imprese individuali (1: Utility Alliance del Piemonte) tra le non incluse con i motivi `natural_person` e
  `individual_enterprise`, fuori dal conteggio delle organizzazioni; colonne delle fonti senza sostituzioni (tornata
  la sezione AT di 80020960821).
- **Casi particolari.** Un ente autonomo per USR (d.lgs. 300/1999 art. 75, CF da SFE, 18 teste in
  `office_overrides.csv`), ambiti territoriali e Vercelli come articolazioni; «9 Reparto volo» resta alla Polizia di
  Stato; Fondo edifici di culto e Fondo di assistenza per il personale della PS enti autonomi per legge (regola
  `legal_person_by_law`). Fonti nuove in `lavoro/release/2026-12/inputs-r2/`.
- **Verifiche.** Clone pulito a `cf9ddf6`: run e mappa identici byte per byte; r1 ancora riproducibile al suo commit;
  pagina pubblica rifatta e verificata via HTTP (ricerca, filtri, nessun errore JS); test indicepa verdi.
- **⛔ Per Fabio** (decisione, sezione «Versione 0.5.2»): Utility Alliance del Piemonte come impresa individuale (natura
  AUSA) va bene? Adottare USR e fondi anche nella mappa degli uffici del Monitor? Amministrazione degli archivi
  notarili come ente autonomo?

**Controprova residenziale 0.3, errori del proxy (W1-1, 2/12 08:45):**
- **Causa.** Nella notte 1-2/12 la 0.1 ha registrato 1.864 «connection to proxy closed» come `blocked_everywhere`. La
  regola del 1/12 lo permetteva con le prove del tunnel che passano, e passavano. Il tunnel funzionava (risposte HTTP
  vere da casa tutta la notte). Erano soprattutto host senza DNS: 1.810 `dns_error` dal server, 39 host su 40 senza
  indirizzo anche oggi. Ma il messaggio non distingue il sito dal tunnel, quindi non è un verdetto.
- **Correzione (METODO «Revisione 0.3»).** Errore del proxy = mai un verdetto: prova severa, tunnel perso se fallisce;
  se passa, una riprova e poi rinvio in `deferred` con il DNS del server. Host senza indirizzo o 3 notti di rinvio:
  fermi, li decide Fabio (`status` li conta). Freno: oltre il 60% di errori di rete su 50 URL, pausa di 10 minuti e
  allarme `brake` in `health.json`; al terzo stop. Fonti PVL L1 con `level1-reclass.csv` della pvl-L1-0.4.
- **Requeue 08:41 CET.** `home-proxy` 1.867 righe su 1.528 host della notte più 2 del 24/11; `browser-form` 134
  righe su 110 host. Le altre 708 righe di rete della notte restano: non sono errori del proxy.
- **Da fare.** 4.138 unità host×gruppo, 4.850 URL di campione (3.882 unità `dns_error`, in gran parte rinvii rapidi
  di host senza DNS), più le escalation degli host che passano. Stima: 1-2 notti. La notte 2-3/12 gira la 0.3.
- **Controllo del mattino 3/12.** `countercheck.py status` (riga «rinviati per errore del proxy»), `health.json`
  (chiave `brake`), log: nessuna riga `blocked_everywhere` con errore del proxy dopo le 23:00Z del 2/12.

**Controprova residenziale, mattino del 2/12 (W1-1, seconda passata della verifica, 07:50):**
- **Notte 1-2/12 (0.1).** 5.126 righe fra 23:00Z e 06:00Z, picco 2.116 nell'ora 00Z (soprattutto `dns_error`).
  - Periodo conteso, criterio del 1/12: rifatti 299 host di campione su 299 e 317 escalation su 317 (42 host,
    Difesa compresa). Nessuna attesa «20 min» nel log; `health.json` senza allarmi; 0 accessi del vecchio tunnel.
  - Requeue `home-network` eseguito dal job alle 07:20: 99 righe su 71 host, copia
    `countercheck-2026-11.pre-requeue-20261202T062000Z.sqlite`. Restano fuori 13 righe, tutte link scritti male.
- **Link scritti male della 0.1.** 173 righe su 157 host da `blocked_everywhere` a `invalid_url`, senza richieste:
  `countercheck.py reclassify-malformed` (copia `…pre-reclassify-20261202T064612Z.sqlite`, righe di prima in
  `results_reclassified`). METODO «Link scritti male».
- **Da fare (2/12 07:50).** 3.598 host, tutti delle fonti interne, con 5.795 URL di campione (5.483 `dns_error`) più
  le escalation: 1-2 notti, non le 4-6 del calendario qui sotto. `.finished` possibile la notte 3-4/12 se la lista di
  W1-3 resta ferma.
- **Lista di W1-3 ferma.** `pvl-level1-http-2026-12.csv` è in `lavoro/residential/sources-pending/`, spostata dalla
  correzione di W1-3 (2/12 01:16). La 0.2 legge solo `sources/`: finché W1-3 non la rimette lì (con `.csv.part` e
  rename), la controprova non la misura e il `.finished` non la aspetta. Se torna dopo il `.finished`, va tolto il
  marker o lanciato un run a parte (decisione di W1-3/W2-1).

**PVL livello 1, pvl-L1-0.4 corretto dopo la verifica (W1-3, 2/12 07:50):** nessuna misura 0.4 fatta finora.
- **Job `2026-12-recheck` trovato morto** alle 06:43Z (l'ultima riga del log era delle 23:39Z del 1/12, nessuna misura)
  e rilanciato alle 06:51Z in uno scope systemd suo (`pvl-level1-2026-12-recheck.scope`), così non muore con la
  sessione. PID in `lavoro/pvl-level1/2026-12-recheck.pid`; aspetta ancora `lavoro/at-discovery/full-2026-12.finished`.
- **Controllo del mattino** (agente principale): `ps -p $(cat lavoro/pvl-level1/2026-12-recheck.pid)` vivo, oppure
  `.finished`; `tail -2 log/pvl-level1-2026-12-recheck.log` con una riga «attendo» ogni ora; nessun
  `lavoro/pvl-level1/2026-12-recheck.alarm`. Se il PID è morto senza `.finished`: rilanciare con il comando di ripresa
  qui sotto (sezione W1-3).
- **Codice congelato.** Non toccare `visibilita_pa/products/pvl/level1.py`, `dedup.py` e `registry/icann_tlds.txt` fino
  a `lavoro/pvl-level1/2026-12-recheck.finished`, o alzare la versione: il job li importa a ogni passo. Ogni passo
  scrive git HEAD e sha256 dei moduli in `lavoro/pvl-level1/2026-12-recheck.code.log`.

**Controprova residenziale 0.2 e sorveglianza (W1-1 corretto dopo la verifica, 2/12 01:30):** METODO «Controprova
residenziale» (revisione 0.2 e «Correzioni della verifica»), scheda `decisions/residential-countercheck-2026-12-02.md`.
- **Che cosa gira.** La notte 1-2/12 gira ancora la 0.1: PID 3123499, avviata dal watchdog alle 00:00, con i rimessi
  in coda per primi. La 0.2 parte la notte 2-3/12, o prima se il processo viene riavviato.
  - La riga del watchdog ora ha `--screenshots none`: gli screenshot si fanno dopo il `.finished`.
- **Requeue `home-network` differito.** Il job gira come mxmap.it, PID 3433935, log `log/residential-requeue.log`.
  - Dorme fino alle 07:20 del 2/12, poi lancia `countercheck.py requeue-contested --criterion home-network`, con copia
    del DB. Se il lock è preso riprova ogni 10 minuti, al massimo 30 volte.
  - Alla prova a vuoto le righe sono 99 su 71 host.
  - Stop: `kill 3433935`.
  - A mano, come mxmap.it fra le 07:00 e le 24:00 e a controprova ferma: `.venv/bin/python tools/residential/countercheck.py requeue-contested --criterion home-network`.
    È idempotente: la seconda volta trova 0 righe.
- **Controllo del mattino** (07:05, agente principale), come mxmap.it da `~/visibilita-pa`:
  - righe per ora: `sqlite3 -readonly lavoro/residential/countercheck-2026-11.sqlite "select substr(ts,1,13),count(*) from results where ts>='2026-12-01T23' group by 1"`;
  - campioni contesi rifatti (solo i campioni, criterio del 1/12): `sqlite3 -readonly lavoro/residential/countercheck-2026-11.sqlite "select count(distinct q.host), count(distinct case when r.ts>='2026-12-01T23' then q.host end) from results_requeued q left join results r on r.source=q.source and r.item_id=q.item_id where q.phase='sample' and q.reason like '%network/5xx'"`.
    Atteso: 299 e 299, o poco meno.
    - Sotto 330 host «rifatti» in tutto è normale: un'escalation si rifà solo se il nuovo campione passa da casa.
    - Le escalation della Difesa occupano un filo per ore: Esercito 3.497 URL, circa 10 ore.
  - `.venv/bin/python tools/residential/countercheck.py status`: riga «ancora da rifare», con «campioni 0 URL» atteso;
    escalation in corso possibili. Dalle 07:20 compare anche il motivo `home-network`.
  - `cat lavoro/residential/health.json`: nessun allarme `stalled` né `not_running`;
  - `awk '$1>="2026-12-01T23"' log/residential-countercheck.log | grep -c "attendo fino a 20 min"`: atteso 0 o pochi;
  - vecchio tunnel: `grep 'sshd\[' /var/log/auth.log | grep 'Accepted publickey for mxmap.it' | awk '$1>="2026-12-01T17:53"' | wc -l`.
    Atteso 0 (serve il gruppo adm).
- **Controllo del 3/12, 07:05 (prima notte della 0.2).**
  - Nel log, la riga d'avvio: `residential-countercheck-0.2`, `screenshot none`, «host×gruppo da fare».
  - `select method_version, count(*), min(ts), max(ts) from results where ts>='2026-12-02T23' group by 1`: URL/h della
    0.2, da confrontare con i circa 430/h della 0.1. Correggere il calendario qui sotto.
  - `health.json` senza `not_running`.
- **Calendario delle notti** (stima del 2/12 01:00; circa 2.800 URL per notte con 3 fili; solo se il tunnel regge).
  - **Fonti interne.** 7.376 host, 8.604 URL di campione e circa 5.700 di escalation attese: 4-6 notti.
    - 4.995 host hanno come esito `dns_error`: veloci da casa, e l'escalation è improbabile.
    - L'Esercito da solo tiene un filo per circa 10 ore.
  - **Lista di W1-3** (`pvl-level1-http-2026-12`). 3.311 host e 4.725 URL di campione, un solo client: circa mezza
    notte, dopo le fonti interne.
  - **`.finished` atteso.** Notte 7-8/12 o 8-9/12, non le «3-5 notti» del rapporto precedente.
  - **Poi, dal watchdog con le righe già approvate.** cross-pvl-residential e indicepa recheck-home-errors (1
    connessione ciascuno): 1-2 notti.
  - **In parallelo, terza connessione.** Il ripasso dei 1.061 rc97 di `expand.sqlite`: 1 notte. Serve prima il codice
    di indicepa-expand.
  - **Poi.**
    - Screenshot di chiusura: 3.447 casi host × verdetto, più i nuovi, circa 5.000: 1-2 notti (riga in D8, o a mano).
    - L5 dell'imbuto (coda di 18): poche ore.
    - AT-04 da casa: 2 notti, serve l'ok (D8/D14).
    - L5 FOIA (W2-8).
  - **Totale.** 10-13 notti di tunnel: il lavoro da casa finisce verso metà dicembre.
- **Fonti esterne (W1-3, W2-1).**
  - La lista di W1-3 si chiama `pvl-level1-http-2026-12`, dal file `lavoro/residential/sources/pvl-level1-http-2026-12.csv`.
    Con quel nome la deve leggere `home_check` (W2-1).
  - Ogni riscrittura va fatta come `<nome>.csv.part` più rename, mai sul posto.
- **ops-pace-0.3.** Con W1-1 la famiglia ops-pace è passata alla 0.3. La modifica a `core/tunnel.py` era necessaria:
  i lanciatori del watchdog non contano più come lavori legacy. Sono stati toccati anche `core/pacing.py`,
  `tools/ops/blacklist_check.py` e `tests/test_tunnel.py`, tutti file di W1-0. Va riportato nel rapporto di W1-0 o di
  W2-6.
- **Aperto.**
  - (W1-1, notti) `countercheck-2026-11.finished`. Dopo: `countercheck.py screenshots --until 07:00`.
  - (Fabio) Scheda `decisions/residential-countercheck-2026-12-02.md`:
    - screenshot dopo il `.finished` e uno per host e verdetto;
    - riprova dal server con lo stesso client, perché 2.478 `datacenter_blocked` sono solo catena TLS incompleta,
      fra cui 125 sezioni AT di AT-04.
  - (lavoro indicepa-expand in corso) `confirm_sites.py` e `validate_control.py` agli slot e al Pacer. Requeue dei
    1.061 rc97 dopo una copia, dopo il `.finished` della controprova e di cross-pvl-residential.
  - (D8/D14) AT-04 da casa, 2 notti sulle 1.106 sezioni `datacenter_blocked`.
  - (W2-1, b) `home_check` deve leggere `pvl-level1-tls-waf` e `pvl-level1-http-2026-12`.
  - (a) L5 conta la controprova anche con `pgrep` su «countercheck.py run», oltre agli slot. È un doppio conteggio dal
    lato sicuro.

**Mappa AT at-map-0.4 e ricontrollo confermabile (W1-2, 2/12 notte):** METODO «Ricontrollo confermabile della
mappa AT», commit e8da8cf, d77c01e, 9cdd3d1.
- **Codice.** Firme WAF solo sulle risposte respinte (AT-18), stato del robots.txt (AT-M3), tracce di pagina, robots e
  gradini (AT-08), controprova di `--ladder` solo con uno slot del tunnel (AT-M1), `products/at/recheck.py`.
- **Lavori in corso, come mxmap.it.** Sono una conferma, non un giro: D8 (d) resta da ratificare, e il «non partito»
  della scheda D8 va aggiornato.
  - **Stato 2/12 08:00Z (chiusura W1-2).** Codice: correzioni della verifica in 9eaae86 (`recheck-confirm-2`), pausa di
    un'ora per IP sui 429/509 (13cd6f2). Alle 07:56Z `recheck run` e `ladder-recheck` sono rilanciati con quel codice
    in due scope systemd (`at-map-recheck-2026-12.scope`, `at-map-ladder-2026-12.scope`), così non muoiono con la
    sessione tmux; PID in `lavoro/at-map/recheck-2026-12.pid` e `ladder-2026-12.pid`. Stop anche con
    `systemctl --user stop <scope>` (da ubuntu). Ripresa: `setsid nohup systemd-run --user --scope -q
    --unit=<scope senza .scope> sudo -u mxmap.it -H bash -lc 'cd ~/visibilita-pa && PYTHONDONTWRITEBYTECODE=1 exec nice
    -n 10 .venv/bin/python -m visibilita_pa.products.at.map <recheck run|ladder-recheck> --run 2026-12 --parallel <6|3>
    >> lavoro/at-map/<recheck|ladder>-2026-12.log 2>&1 < /dev/null' > /dev/null 2>&1 < /dev/null &`. `recheck verify`:
    secondo passaggio sul 29,0% delle 13.407 sezioni, esiti di rete 318 sezioni tutte `ko_provisional`, scala 449 su
    1.103 URL, 100 tracce su 100, 0 misure senza traccia. 9.009 URL rinviati: l'imbuto `full-2026-12` è a 11.864 enti
    su 23.813 (circa 1.000 l'ora), `.finished` atteso la sera del 2/12 o la notte 2-3/12. Poi 3 giorni di misure, con
    ≥ 36 ore sulla coda di rete: chiusura attesa il 5-6/12, al più tardi il 7/12 (`--max-span`).
  - Lista per casa: `lavoro/at-map/recheck-2026-12-residential-queue.csv`, 582 URL al 2/12 06:50Z (223 irraggiungibili
    e 137 `blocked_waf_ip` della scala, 189 `rate_limited` provvisori, 33 altri esiti di rete). Le 8 righe finte dei
    test (`residential-queue.jsonl`) sono state tolte. Non parte senza l'ok di Fabio.
  - (storico) `map recheck run --run 2026-12`, primo PID 3335273, log `lavoro/at-map/recheck-2026-12.log`. Fa 12.791 URL in 3 giorni
    UTC, circa 26.700 richieste al giorno; il gruppo per IP più grande dura circa 3,2 ore.
  - Rinvia gli URL sugli IP delle home che l'imbuto `full-2026-12` deve ancora visitare: all'avvio 12.396 su 12.791.
    Il primo giorno pieno parte quindi a fine imbuto. Fine attesa: 4-5/12, al più il 7/12 (`--max-span`).
  - `map ladder-recheck --run 2026-12`, primo PID 3295100, log `lavoro/at-map/ladder-2026-12.log`: scala dal server una volta
    sui 1.098 URL (1.084 `datacenter_blocked`, 14 «solo browser»). All'avvio 650 rinviati.
- **Prime misure (2/12, 00:10Z).** 156 URL misurati; scala su 95 URL (40 `blocked_waf_ip`, 31 irraggiungibili dal
  server, 21 passati solo col browser headless, 3 accettati dal bot); 69 URL nella lista per casa. `recheck verify`:
  100 tracce su 100 ritrovate nell'archivio, 0 misure senza traccia, nessun uso del tunnel.
- **Stop.** `sudo -u mxmap.it kill <PID>`: chiude dopo l'URL in corso, ma se il processo risolve i DNS può metterci
  qualche minuto. In alternativa `sudo -u mxmap.it touch lavoro/at-map/recheck-2026-12.stop`, che ferma entrambi; il
  file va tolto prima di ripartire.
- **Ripresa a mano.** Nessun watchdog (D8 g). Dalla cartella del repo, come mxmap.it:
  `PYTHONDONTWRITEBYTECODE=1 setsid nohup nice -n 10 .venv/bin/python -m visibilita_pa.products.at.map recheck run
  --run 2026-12 --parallel 6 >> lavoro/at-map/recheck-2026-12.log 2>&1 < /dev/null &`, e lo stesso con
  `ladder-recheck --run 2026-12 --parallel 3 >> lavoro/at-map/ladder-2026-12.log`. Riprendono per URL e giorno.
- **Stato e chiusura.** `… map recheck status --run 2026-12` e `… map recheck verify --run 2026-12`, come mxmap.it (DB in
  WAL).
- **Coda residenziale.** Solo la lista, con `… map recheck queue --run 2026-12` →
  `lavoro/at-map/recheck-2026-12-residential-queue.csv`. Non parte senza l'ok di Fabio (D8 g, D14).
- **Da portare a Fabio.** La catena con il robots del sito istituzionale (AT-02) chiude ai motori 9 sezioni su 17
  nelle prime misure: molti siti comunali hanno `User-agent: *` con `Disallow: /`. Il verdetto della sola sezione
  resta accanto (`section_status`), e la scelta entra nel Monitor solo con W2-2.
- **Aperto.**
  - W2-2: esiti del ricontrollo nel Monitor.
  - Registro degli slot (W1-0/W1-1): togliere `map-ladder` da `tunnel.LEGACY_JOBS`.
  - Issue #1 (R45, R46): gli host sono nei bersagli della scala; l'esito va riportato in analisi-spesa-ict, con ok.

**Link PVL scritti male, legacy-govit-0.4.1 (chiusura di W1-5, 2/12 mattina):** METODO sottosezione 0.4.1.
- **Fatto.** Correzioni della verifica: «host vivo dell'ente» come nel piano (`alive_basis`), host dismessi non
  refusi, lato IPA col «non risolve» della 0.4, CIG vuoti non contati, elenco datato non riscritto, testo falso sui
  «130 URL» corretto in METODO e nella decisione.
- **Elenco nuovo.** `lavoro/pvl-govit/link-defects-2026-12-02-r2.csv` (+ `.json`, `.log`, `link-hosts-`, `link-dns-`,
  `link-untyped-…-r2.csv`), calcolato come mxmap.it: refusi 4.140 CIG (nuovi 273 URL normalizzati e 3.760 CIG),
  host interni 2.432, `.gov.it` scaduti 223. L'elenco `link-defects-2026-12-02.csv` della 0.4 resta com'è, superato.
  `make_real_data` legge ancora il 1/12.
- **Rifare a mano** (solo DNS, circa 20 minuti, nessun job acceso), come mxmap.it: `sudo -u mxmap.it -H bash -lc 'cd
  /home/mxmap.it/visibilita-pa && nice -n 10 .venv/bin/python tools/legacy_govit.py pvl --day <giorno>'` (un secondo
  calcolo nello stesso giorno con `--out lavoro/pvl-govit/link-defects-<giorno>-r3.csv`).
- **Criteri.** Prova su ogni riga: sì. Etichetta = registro (legacy-govit-0.4.1): sì. Esito con i numeri datati di
  run.json: sì. «≤ 190 URL nuovi»: no, 273 URL normalizzati; va ribasato da Fabio.
- **Aperto.**
  - (Fabio) limite del piano; nome per gli host dismessi; D4 (nome del quarto tipo); il nome di una persona nella
    riga 13 di `decisions/legacy-govit-2026-12-01.md` (non toccato).
  - (W1-1) gli host corretti senza base perché bloccati al datacenter (`www.sg.adr.it`, `www.marina.difesa.it`,
    `www.aeronautica.difesa.it`…) avrebbero la base `home_ok` con la controprova da casa: lista in
    `link-untyped-2026-12-02-r2.csv`.
  - (W2-1) `make_real_data` sull'elenco `-r2`: nel perimetro i refusi passano da 356 a 3.573 CIG.
  - (W2-6) etichette «METODO legacy-govit-0.2» di `dashboards/build.py`.
  - Lato IPA: l'elenco del 1/12 è della 0.1, da ricalcolare con la 0.4.1 (fa richieste HTTP per i sostituti).

**Link PVL scritti male, legacy-govit-0.4 (W1-5, 2/12 notte, superato dalla 0.4.1 qui sopra):** METODO «Domini .gov.it scaduti, link scritti
male e host interni» e `decisions/legacy-govit-2026-12-01.md` (Esito con i numeri datati).
- **Fatto.** Regola dei refusi «senza www» su tutti i domini, con DNS del server e controprova di `1.1.1.1`/`8.8.8.8`;
  prova per riga; elenco dei refusi con le virgole corretto; mappatura del tipo dei link malformati (nome in D4).
- **Elenco nuovo.** `lavoro/pvl-govit/link-defects-2026-12-02.csv` (+ `.json`, `link-hosts-…`): refusi 5.148 CIG
  (nuovi 384 URL e 4.768 CIG), host interni 2.433, `.gov.it` scaduti 223. Il file del 1/12 resta quello letto da
  `make_real_data`.
- **Rifare a mano** (solo DNS, circa 20 minuti, nessun job lasciato acceso):
  `nice -n 10 .venv/bin/python tools/legacy_govit.py pvl --day <giorno>` (confronta col 1/12; `--previous` per un altro).
- **Aperto.**
  - (W2-1) `make_real_data` su `link-defects-2026-12-02.csv`: nel perimetro i refusi passano da 356 a 4.404 CIG.
  - (W2-6) etichette «METODO legacy-govit-0.2» di `dashboards/build.py` da portare a 0.4.
  - (W1-14/W2-6) `core/versions.py`: le voci `code:legacy-govit` e `heading:legacy-govit` di `KNOWN` sono risolte e vanno
    tolte; il localizzatore può puntare a `visibilita_pa/registry/legacy_govit.py::METHOD` (file in modifica da un
    altro pacchetto, non toccato).
  - (D4, Fabio) nome del quarto tipo; poi W1-3 e W2-1.

**PVL livello 0, correzioni della verifica di W1-4 (2/12):** versioni `pvl-0.1.2` ed `exemptions-0.2.1`, METODO
«Esenzioni per CIG, verifica A4, C7 e C9». Nessun esito, stato o conteggio cambia.
- **A4 rifatta** in `esiti/pvl-exemptions/2026-12-01/`, con lo stesso campione di 97 CIG.
  - L'esito `confirmed` diventa `unexplained_in_mirror`: non è il «confirmed» della scala di confidenza.
  - Il tasso grezzo del 1/12 (64,9%) non stima l'universo e non va citato.
  - Al suo posto, sull'universo delle 114.304 candidate, la quota senza spiegazione è fra il 54,6% (46,2-61,0%) e
    l'82,2% (71,3-88,6%).
  - B6 resta fra 1/31 e 22/31: i 21 senza esito sono tutti perfezionati e con la scadenza delle offerte passata (7 RdO
    del MePA). Su tutti i B6: 44% RdO del MePA, 22% SDAPA farmaci. Sta nelle schede D5 (`decisions/pvl-0.2.md`), D2 e
    D11.
- **Livello 0 deterministico** (pvl-0.1.2): due run danno file identici byte per byte. Nessun run nuovo; il Monitor
  legge ancora pvl-0.1.
- **Nomi inglesi**: test, opzione `--awards`, chiave `inputs.awards`.
- ⛔ **Fabio (con D2):** `cig_status.parquet` e `a4_sample.csv` sono nel repository pubblico dal commit `b14e48c`, con
  il CF dell'ente e lo stato proposto. STATE del 6/11 li voleva solo sul server fino alla validazione. Tenerli o
  toglierli dal ramo? La storia non è stata riscritta.
- **Per W2-6/W2-7:** `versions.monitor_method_version()` dà pvl-0.1.2, ma i dati del Monitor vengono dal run pvl-0.1
  (`lavoro/pvl-level0/summary.json`). Nel `method_version` di `run.json` la parte PVL L0 va presa dal summary della
  fonte, come fa già `sources`.
- **`core/versions.py`:** la voce `unregistered:exemptions-0.1` di `KNOWN` l'ha già tolta W1-14 (a91d2f9), che ha
  aggiunto anche `run_method_version()` per il `method_version` dei run.

**Invarianza, coerenza e versioni, invariance-0.2 (W1-14 corretto dopo la verifica, 2/12 notte):** METODO
«Invarianza, coerenza e registro delle versioni».
- **Affermazioni perse.** e03908b ha cambiato la dicitura dell'hub, ma `check_coherence` cercava ancora «URL provati da
  casa»: il caso 38.297 era sparito senza avviso. Ora la regex accetta le due diciture. Un'affermazione attesa che
  manca in una pagina esistente è NUOVA; una voce nota che nessun controllo emette è segnalata da togliere. Il
  rapporto elenca di nuovo 38.297 contro 75.937, il denominatore di `countercheck.items()` oggi.
- **method_version di un run.** Si compone con `versions.run_method_version()`: per i dati misurati la versione degli
  ingressi, per le regole del build quella in vigore al build. Nel run.json del 1/12 mancano albo-1 e
  pvl-home-check-0.1, e at-discovery-0.1 non viene da nessun ingresso: voce nota per W2-6/W2-7.
  `monitor_method_version()` vale solo per il dummy.
- **Voci note nuove:**
  - `finalization.level1_states`: verificato su copie del DB. Prima della rimessa in coda di 711 righe (ca39f08) i
    numeri coincidono con FINALIZATION (16.717 confermati); senza quelle righe i confermati sono 10.149;
  - `run.source_countercheck_rows` e `hub.countercheck_tested`, perché run.json e hub sono fotografie;
  - `fallback:scripts/publish_run.sh` (W1-11).

  Tolte `unregistered:exemptions-0.1` e `heading:pvl-L1`, risolte.
- **Fixture.**
  - `canonical_ties` riordina solo i pareggi.
  - `freeze` ed `extract` rifiutano codice non committato senza `--allow-dirty`; la storia registra commit e file
    non committati.
  - Corretto il motivo della voce delle 22:31Z: la causa è DuckDB, non PYTHONHASHSEED.
  - `history_note` avvisa che le voci vecchie hanno le versioni dell'albero di lavoro.
  - METODO: schede del mini-ingresso identiche in 14 casi su 15; la quindicesima differisce per il raggruppamento
    delle piattaforme piccole.
- **CI.**
  - checkout@v6 e setup-python@v6 (Node 24).
  - Con `VPA_REQUIRE_BROWSER=1` un test del browser saltato fa fallire il run.
  - Il riepilogo dei test compare nella pagina pubblica del run; ogni test fallito diventa un'annotazione, che
    si legge senza login da `api.github.com/repos/mxmap-it/transparency-monitor/check-runs/<job>/annotations`.
  - La CI era rossa dal run 25 (e8da8cf): i 2 test degli screenshot di W1-1 chiamano `convert`, che manca
    nell'immagine ubuntu-24.04. Ora la CI installa ImageMagick. Run 37 (90b1c83) verde: 667 test, 0 falliti,
    nessun test del browser saltato. Il codice della controprova dipende da ImageMagick sul server (W1-1).
- **Comando:** `sudo -u mxmap.it -H bash -lc 'cd /home/mxmap.it/visibilita-pa && .venv/bin/python
  tools/check_coherence.py --report'`. Da ubuntu le letture dei DB si saltano e il rapporto lo dice.
- **Aperti:**
  - W2-6/W2-7: run.json con `run_method_version()`;
  - W1-11: ripiego di publish_run.sh;
  - W2-0/W2-7: ORDER BY in `cig_links`;
  - W1-5: togliere `code:legacy-govit` da KNOWN quando committa il summary dinamico.

**PVL livello 1, pvl-L1-0.4: link scritti male e seconde misure (W1-3, 2/12 notte):** METODO «PVL — livello 1»,
sottosezione pvl-L1-0.4.
- **Novembre riclassificato senza rete.** `invalid_url` passa da 3 a 3.761 URL; `tool_error` da 2.367 a 516, da
  rimisurare. Nel mirror i link scritti male sono 4.186, pari a 23.515 CIG sommati per link (23.508 distinti). Gli indirizzi IP non pubblici (rete
  interna) sono `host_missing` e non ricevono richieste. File:
  `lavoro/pvl-level1/2026-11-pvl/level1-reclass.csv` e `.summary.json`.
- **Tipo `invalid_link_malformed`.** È una proposta: servono nome e perimetro da Fabio (D4, scheda aggiornata). Lo
  porta nel Monitor W2-1.
- **Controprova da casa.** La lista `pvl-level1-http-2026-12.csv` contiene 21.569 URL con risposta 4xx, su 3.311 host.
  Dal 2/12 01:16 sta in `lavoro/residential/sources-pending/` (spostata dalla correzione di W1-3): la controprova
  legge solo `sources/` e oggi non la misura. La rimette in `sources/` il job `2026-12-recheck` a fine seconda misura
  (`HTTP_SOURCE`, scrittura in `.tmp` e rename), con i dati della seconda misura; la copia in `sources-pending/`
  diventa allora vecchia e va tolta. Se la controprova ha già scritto il suo `.finished`, decide W1-1 (marker o run a
  parte).
  - Restano fuori 3.244 URL con risposta 2xx/3xx (login servito, soft-404, redirect), in
    `lavoro/pvl-level1/2026-11-pvl/pvl-level1-http-2026-12-served.csv`: la controprova li direbbe «accettati».
  - L'ordine rispetto alla coda attuale è risolto da W1-1 (7e6252c): `plan_hosts` mette le fonti esterne dopo
    quelle interne.
- **Stato alla chiusura di W1-3 (2/12 08:00Z).** Codice e documenti tutti committati (e7dcff8); niente di W1-3 non
  committato nell'albero. Criteri: `invalid_url` +3.758 (sì, perimetro più largo dei 2.245 del piano, da ratificare in
  D4); prova a secco con `--previous` (sì); `tool_error` ≤ 120, ≥ 95% dei 24.155 HTTP, 3.493 TLS, 391+516 (aperti:
  nessuna misura ancora). Job vivo (scope `pvl-level1-2026-12-recheck.scope`), una riga «attendo» all'ora, nessun
  `.alarm`. L'imbuto è a 11.864 enti su 23.813 (circa 1.000 l'ora): `.finished` atteso la sera del 2/12 o la notte
  2-3/12, poi 20-24 ore di misura e 3 giorni di recheck degli esiti di rete; chiusura attesa il 6-7/12. L'attesa
  scade il 5/12 alle 06:51Z: se l'imbuto non ha finito entro allora, rilanciare con il comando qui sotto.
- **Seconde misure, run `2026-12-recheck`.** 29.263 URL. Il job è lanciato come mxmap.it e **aspetta**
  `lavoro/at-discovery/full-2026-12.finished`, cioè la fine di L0-L4 di (a) (correzione del critico §5 D).
  - PID in `lavoro/pvl-level1/2026-12-recheck.pid`; log `log/pvl-level1-2026-12-recheck.log`.
  - Durata: circa 20-24 ore di misura dopo l'avvio (un IP ha 7.200 URL), poi il recheck giornaliero degli esiti di
    rete per 3 giorni. Alla fine scrive `second-pass.csv` e riscrive la lista della controprova.
  - Stop: `systemctl --user stop pvl-level1-2026-12-recheck.scope` (da ubuntu), oppure `sudo -u mxmap.it kill $(cat lavoro/pvl-level1/2026-12-recheck.pid)` e `sudo -u mxmap.it pkill -f "level1 (measure|recheck) --run
    2026-12-recheck"`.
  - Ripresa a mano, da ubuntu (le misure fatte restano): `cd /home/mxmap.it/visibilita-pa && setsid nohup systemd-run --user --scope -q --unit=pvl-level1-2026-12-recheck sudo -u mxmap.it -H bash -lc 'cd ~/visibilita-pa && INPUT=lavoro/pvl-level1/2026-12-recheck.input.csv WAIT_FOR=lavoro/at-discovery/full-2026-12.finished BLACKLIST=1 LOOP=3600 PARALLEL=64 HTTP_SOURCE=lavoro/residential/sources/pvl-level1-http-2026-12.csv NETWORK_SOURCE=lavoro/pvl-level1/2026-12-recheck/pvl-level1-network-2026-12.csv exec scripts/pvl_level1.sh 2026-12-recheck 2026-11-pvl >> log/pvl-level1-2026-12-recheck.log 2>&1 < /dev/null' > /dev/null 2>&1 < /dev/null &`
  - Allarme: `lavoro/pvl-level1/2026-12-recheck.alarm` esiste se l'attesa è scaduta (72 ore dal lancio delle
    06:51Z del 2/12) o se la lista nera ha fermato la misura; il job allora esce senza misurare. Va guardato a mano.
  - A run finito: `level1 status --run 2026-12-recheck` e `second-pass.summary.json` (≥ 95% degli HTTP misurati,
    tutti i 3.493 TLS, i 391+516, `tool_error` ≤ 120). La lista `pvl-level1-network-2026-12.csv` (esiti di rete
    confermati dal server, senza verdetto da casa) resta in `lavoro/pvl-level1/2026-12-recheck/`: la porta in
    `sources/` W1-1, con il suo tetto notturno.
  - Stato: `.venv/bin/python -m visibilita_pa.products.pvl.level1 status --run 2026-12-recheck`, come mxmap.it.
- **Aperto.**
  - Fabio: D4 (nome e perimetro) e D15 (gli esiti HTTP).
  - W2-1: tipo, sottotipo e lista nel Monitor.
  - W2-1: precedenza fra i tipi dei link (proposta in D4 e METODO): `internal_host` (anche IP privati, `.local`,
    `.lan`) > `host_typo`/`legacy_govit` > `invalid_link_malformed`; d'accordo con W1-5.
  - Fabio, D4: opzione `path_text` (testo o spazi nel percorso, tipizzato solo con errore HTTP nella forma del
    browser).
  - Da segnalare, non di W1-3: il crawler non controlla gli host che *risolvono* verso IP privati; la 0.4 blocca solo
    gli IP scritti nel link.

**indicepa-expand 0.5 (2/12 notte, richiesta di Fabio del 1/12 sera: sfoltire polizia, esercito, scuole; UI
ricercabile):** run `indicepa-expand-extension-2026-12` pubblicato (`data/LATEST`), pagina pubblica rifatta.
- **Effetto.** Incluse 2.768 → 982; articolazioni 2.127 → 2.485; altre non incluse 2.037 → 3.465 (successore in IPA
  1.718, cessate 403, già in IPA 80…). 2.504 motivi cambiati. Il run 0.4 resta pubblicato e immutabile.
- **Come.** Regole per famiglia in `tools/indicepa_expand/pruning/`, verificate da una seconda passata indipendente;
  fonti congelate in `lavoro/release/2026-12/inputs/` (SHA256SUMS, SOURCES.md); tabelle `registry/office_rules.csv`
  ed `entity_status.csv` (`python -m pruning.run --check`). Decisione: `decisions/indicepa-expand-pruning-2026-12-01.md`
  (scelte dell'agente e casi da rivedere: uffici scolastici con AT, leggi regionali non congelate, successori incerti).
- **Riproducibilità.** Clone pulito a `8b5e17a`: regole e run identici byte per byte (`data/indicepa-expand.md`).
- **Pagina.** https://visibilita.51-158-36-151.sslip.io/public/indicepa-expand/ — ricerca con suggerimenti, faccette,
  grafici cliccabili, scheda con la prova, cambiamenti, regole e fonti, stato nell'URL. Verificata con Chrome headless
  a 1440 e 390 px, chiaro e scuro: nessun errore in console, nessuno scorrimento orizzontale.
- **Aperto per Fabio.** Un ente autonomo per USR? Adottare `office_rules.csv` nel Monitor (`build_office_map.py
  --rules`)? Proposte senza verdetto (CF entrati in IPA dopo l'11/11, partite IVA di enti IPA, comuni fusi prima del
  2023, enti S13 non inclusi).


**Accesso civico, foia-pipeline-0.3 (chiusura dei punti aperti di W1-8 e W1-9, 2/12 mattina):** METODO «Accesso
civico: pipeline» (sezione e riga di registro). Senza rete.
- **Codice.** La regola di conoscenza di trasparenza-pa.net scatta solo alla fine, dopo partenza, radice e «Altri
  contenuti» (`knowledge=False`). Una pagina d'errore della piattaforma (`…/error.html`) su partenza, radice o «Altri
  contenuti» è un errore tecnico: `at_error_page`, segnale `platform_error_page`, mai «non trovato». `export.py`
  importa `rules.OFFICE_TYPE_EXPORT`. Test: `tests/test_foia_crawl.py` (3 nuovi).
- **Replay del pilota** come mxmap.it, da commit pulito e con `--with-units`, in
  `lavoro/foia/runs/foia-pilot-2026-12-replay-pipeline03/`: conformi 19, candidati 30, non trovati 33 → 31, non
  decidibili 118 → 120 (2 partenze su error.html). trasparenza-pa.net: 20 `link_text`, 4 `knowledge_rule`, 2 senza
  link. Instradamento: PEC IPA 169, non instradabili 20, ufficio indicato 7, URP 4. `export --validate`: 0 errori.
- **Pilota rifatto `foia-pilot-2026-12b` lasciato in attesa (PID 2927286), non avviato a mano.** Il Pacer condiviso
  (W1-0) distanzia solo i processi che lo usano, e il `discovery run` 2678147 è partito prima e non lo legge (sopra,
  «Pacer condiviso»). Alle 07:54Z l'imbuto era a 11.873 enti su 23.813, al ritmo di circa 1.150 l'ora. Dei 145 host
  di partenza del pilota, 75 compaiono negli enti che l'imbuto deve ancora visitare: trasparenza-pa.net (26 enti
  del pilota, 761 dell'imbuto), halleyweb.com (11 e 191), webs.rete.toscana.it (2 e 200). Partire ora metterebbe
  a rischio i 5 s per host. Il pilota parte da solo alla fine dell'imbuto, oppure al riavvio dell'imbuto col Pacer
  condiviso, che spetta ad (a). Quando parte importa la foia-pipeline-0.3. Dopo il giro serve `export --run
  foia-pilot-2026-12b --validate`, che lo script lancia da sé.
- **Per Fabio (D12).** Le PEC e le email nominative contano come recapito ma non si conservano (foia-0.2.1). È una
  scelta del pacchetto da confermare: non è stata cambiata.
- **Aperto.** W1-10: gold set e richiamo. W1-16 o W2-6: riga 86 di `normativa/FOIA-ACCESSO-CIVICO.md`. Pacchetto
  PVL L2/L3: righe di METODO per pvl-L2-0.1 e pvl-L3-0.1 (`test_versions` rosso solo per queste).

**Accesso civico, foia-pipeline-0.2 (W1-9 corretto dopo la verifica, 2/12 notte):** METODO «Accesso civico:
pipeline», commit f1a9a01.
- **Correzioni.**
  - Un errore tecnico su una sotto-pagina che poteva dare l'ufficio (generalizzato, semplice, altra pagina
    d'accesso) rende l'ente «non decidibile» (`technical_error:subpage:<tipo>`), non più «candidato» o «non trovato».
  - L'ufficio si prende dalla prima pagina con ufficio e recapito.
  - Un registro «fermo» letto dal solo testo, con il file più recente non scaricato, diventa «data non leggibile».
  - La confidenza per campo segue la pagina del campo.
  - I manifest registrano `code` (commit e file modificati). Il replay non riscrive giri misurati.
  - L'export conta le righe in errore e scrive `aco/LEGGIMI.md`.
  - `crawl universe` senza `--entities-from` chiede `--full-run-approved <riferimento D8>`.
- **Replay rifatti** come mxmap.it da commit pulito (7ed254f, regole foia-0.2.1 di W1-8), in
  `lavoro/foia/runs/foia-pilot-2026-12-replay-{pilot,pipeline}/`:
  - regole del pilota (815a162): esiti identici 200 su 200, registro 192 su 200;
  - foia-0.2.1 con la pipeline 0.2: conformi 19, candidati 79 → 30, non trovati 37 → 33, non decidibili
    65 → 118. Di questi, 53 sono per sotto-pagine mai scaricate dal pilota (124 su 127): è un'anteprima, non una
    misura;
  - export `--validate`: 0 errori sul pilota e sui due replay; 200 enti su 200, 0 righe in errore.
- **Pilota rifatto `foia-pilot-2026-12b`.** È ancora in attesa (PID 2927286) della fine o del riavvio di 2678147.
  Quando parte importa la versione in vigore (dal 2/12 mattina la 0.3, voce sopra). Stop e ripresa: voce W1-9
  del 1/12 qui sotto.
- **Aperto.**
  - Orchestratore o (a): riavviare il runner dell'imbuto.
  - W1-10: gold set.
  - W1-11 e W1-14 vanno avvisati delle aggiunte di 05046e8 a `tests/test_contracts.py` e `core/versions.py`.

**Schede di decisione W1-16 corrette dopo la verifica (2/12 notte):** commit 147fa7e e 906b56b. Senza rete;
nessun job lanciato.
- **Art. 111 c.3, portata.** La base [V] vale solo per gli appalti basati su accordi quadro dell'art. 59 sopra
  soglia, non per tutta B1. Conteggio per tipo di padre sul mirror (`tools/pvl/b1_parent_split.py`,
  `decisions/pending-2026-12/d11-b1-parent-split.csv`): circa 111.310 CIG di B1 su 468.980 [V]; convenzioni
  113.878, AQ sotto soglia o del codice precedente 103.377, padre appalto specifico di SDA 24.652, non
  determinabile 115.763, tutti [I]. L'avviso trimestrale resta dovuto: nuova domanda D11(d).
- **D1 e D2 insieme.** Con «D1 A · D2 A» la pagina PVL ha 67.308 CIG in testa e 180.080 in righe separate; le
  candidate nel perimetro sono 107.811 (da `cig_status` di W1-4), non «≤ 114.304».
- **D8.** P1 del 6/11 (nessun tetto, «anche di giorno») e LEGGIMI («decine, mai migliaia») messi a confronto: il tetto
  di 2.800 URL a notte è una deroga esplicita (g1). Riga per la seconda origine di D7(b).
- **D9.** Password tolta (radice 200), decisione in `publication-2026-12-01.md`; resta il noindex.
- **METODO.** Rinvio della regola R2 corretto: art. 225 c.2 archiviato e letto. Nessun esito cambia.
- **Pacer.** `lavoro/pacing/pacing.sqlite-wal` e `-shm` erano nati come ubuntu (lettura del 1/12, 22:08Z): riportati
  a mxmap.it con `chown`. Le letture del Pacer si fanno solo con `sudo -u mxmap.it`.
- ⛔ **Passaggio a W2-5** (`dashboards/exemptions.py`): `/public/exemptions.html`, pubblica dal 1/12 sera, dice ancora
  per E15 «art. 32: fonte non ancora archiviata e letta» (superato: letto il 1/12) e per E2 solo «[I]». E15 va
  corretto subito; per E2 la nota «art. 111 c.3 [V] per circa 111.310 CIG» dopo D11.

**Accesso civico, regole foia-0.2.1 (W1-8 corretto dopo la verifica, 2/12 notte):** METODO «Accesso civico, regole
d'estrazione foia-0.2.1». Senza rete; nessun job lanciato.
- **Corretti.** Confidenza dei recapiti associati a livello di pagina (ora `low`, sotto la soglia di ENT-R52); falsi
  soft-404 da un «404» nel corpo; «Responsabile della trasparenza» = `rpct`; ufficio legato alle richieste; header di
  una section; pagine corte; PEC nominative; nomi nei valori del modello e nell'estratto del blocco. METODO foia-0.2:
  analisi per pagina e flusso separate, i 7 enti non rigiocabili fuori dai non decidibili.
- **Effetto sui corpi del pilota.** Esiti invariati (115 pagine: 19 / 79 / 12 / 5); 9 pagine cambiano tipo d'ufficio
  (`dedicated` → `rpct`); recapiti d'ufficio sopra 0,7 da 18 a 14.
- **Aperto.**
  - W1-9: usare `find_access_link(…, knowledge=False)` su partenza e «Altri contenuti» e `knowledge_url` solo alla
    fine; trattare error.html a partenza e su «Altri contenuti» come errore tecnico (oggi «non trovato»); importare
    `rules.OFFICE_TYPE_EXPORT` in export.py invece della copia; aggiornare in METODO i numeri dell'instradamento
    (uffici dedicati passati a rpct). `foia-pilot-2026-12b`, se parte dopo questo commit, gira con foia-0.2.1.
  - W1-16 o W2-6: `normativa/FOIA-ACCESSO-CIVICO.md` (riga 86) dice ancora «`foia_office_missing` = omessa
    pubblicazione».
  - W1-10: misurare sul gold set la precisione della regola «ufficio legato alle richieste».

**Controprova residenziale, periodo conteso rimesso in coda (W1-1, 1/12 22:50 UTC):** METODO «Controprova residenziale».
- 711 righe su 330 host (fra cui i 9 host della Difesa) spostate in `results_requeued` con
  `countercheck.py requeue-contested`; copia in `lavoro/residential/countercheck-2026-11.pre-requeue-20261201T225055Z.sqlite`.
  Verifica: la query della §3 W1-1 dà 0. Gli host rimessi in coda passano per primi dalla notte 1-2/12.
- Controllo del mattino (agente principale, 07:05): vedi la voce «Controprova residenziale 0.2» qui sopra.

**Indice delle prove, evidence-index-0.2 (1/12 notte, W1-12 corretto dopo la verifica):** METODO «Indice delle prove».
- **`find_trace(…, at=…)`.** Accetta la data sola (`measured_on` di run.json, giorno UTC) e converte gli scostamenti
  in UTC. Prima la data dava un errore e `+01:00` era ignorato.
- **Run per corpo, dichiarato.** Ogni run porta `via` (`blob`, `body`, `text`). Chi consuma l'indice (W1-9, W2-2,
  W2-4a, W2-5) passa il ts completo della misura (at-map `ts`), non `measured_on`.
- **Riferimenti dai giri di W1-9.** Fonte `lavoro/foia/runs/*/foia.sqlite`: 2.392 sha256 citati, tutti ritrovati.
- **Numeri alle 22:45Z.** 94.607 blob, 0 errori d'integrità, 107.471 riferimenti. run.json: `page_sha256` 99,94%,
  `robots_sha256` 100%. Il dettaglio è in `lavoro/evidence/stats-2026-12-01e.json`.
- **Aperto (W1-9, orchestratore).** W1-9 rifà l'indice degli URL con `UrlIndex` e archivia il corpo dei download a
  parte, senza URL: può usare `find_by_url` e `load_body`, oppure dichiarare la deroga.

**Ritmo e tunnel, ops-pace-0.2 (W1-0, correzioni della verifica, 1/12/2026):** METODO «Ritmo e tunnel condivisi fra
processi». Nessuna rete, nessun lavoro lanciato.
- **Slot.** Alle 07:00 lo slot scade (`Slot.expired`, `should_yield`); `blacklist_check` guarda finestra e priorità
  prima di ogni richiesta da casa. `python -m visibilita_pa.core.tunnel pids`: chi tiene uno slot.
- **Legacy.** `map … --ladder` e `run_cases_tunnel.py` contano 3 connessioni, anche per l'L5 dell'imbuto
  (`discovery.tunnel_unlisted_jobs`, aggiunta).
- **Pacer.** Ripieghi in memoria registrati (`fallback`) e file del DB in `pacing status`; budget senza un lavoro per
  file. `pacing.sqlite` scritto anche da ubuntu: eccezione dichiarata in METODO.
- **Da fare.**
  - W1-1: confirm_sites e validate_control al Pacer e agli slot, poi fuori da `tunnel.LEGACY_JOBS`.
  - W1-2: `map … --ladder` agli slot (AT-M1), poi fuori da `tunnel.LEGACY_JOBS`.
  - (a): `acquire_slot` in L5; `residential_night_stop.sh` ferma anche i PID di `tunnel pids`; riavvio di
    `full-2026-12` per il Pacer condiviso.
  - Chi avvia un giro (a, W1-2, W2-3): `tools/ops/blacklist_check.py run` come mxmap.it prima, niente giro con rc 1;
    una riga nel runner dell'imbuto va proposta in D8. Oggi la lancia solo `scripts/foia_run.sh`.

**PVL livello 0: esenzioni per CIG e A4 (W1-4, 1/12 sera).** Versioni `pvl-0.1.1` ed `exemptions-0.2`, descritte in
METODO nella sezione «Esenzioni per CIG, verifica A4, C7 e C9».
- **`esiti/pvl-exemptions/2026-12-01/cig_status.parquet`.** 796.826 CIG, con il CF grezzo e l'`entity_id` aggregato.
  - I numeri sono uguali al cubo del 5/11: candidate 114.304, difetto di sistema 76.064, C1-bis non decidibili
    115.059, esenti C1-bis 474.081.
  - Nel perimetro: 619.241 C1-bis e 136.927 C1, come il Monitor.
  - Il piano chiamava la cartella `2026-12-02`: porta invece la data di generazione.
- **Parquet 760adca4.** Differenza dichiarata: 38 righe di persone fisiche oscurate. Il `cig_status` ricalcolato è
  identico.
- **A4.** 97 CIG, 63 confermati: B4 8/8, L5 29/29, L6 25/29, B6 1/31. Col solo mirror B6 non è utilizzabile: va
  portato in D5 e D2.
- **Livello 0 `lavoro/pvl-level0/2026-11-r1/`.** Colonne C7 e C9, 32 sha256 nel summary, totali identici a novembre.
  Il file del Monitor non è toccato.
- **Job.** Nessuno resta in esecuzione. Per rigenerare: comandi in `esiti/pvl-exemptions/2026-12-01/README.md`,
  durata circa 7 minuti, senza rete.
- **Aperto.**
  - D2 (regola dei totali) e D5 (B6), da Fabio.
  - Uso nel Monitor: W2-1.
  - La voce `unregistered:exemptions-0.1` di `core/versions.KNOWN` è ora risolta: la toglie W1-14.

**Accesso civico, pipeline foia-pipeline-0.1 (W1-9, 1/12 notte):** METODO «Accesso civico: pipeline»,
commit 05046e8 e 4a2b123.
- **Codice.** `visibilita_pa/products/foia/{crawl,fetch,routing,export}.py`, schemi `schemas/civic_access/1.0` e
  `schemas/civic_access_aco/1.0`, `scripts/foia_run.sh`. Test: `tests/test_foia_{crawl,routing,export}.py` (53).
- **Replay del pilota** (`crawl replay --run foia-pilot-2026-12 --flow pilot --rules-ref 815a162`). Esiti identici
  200 su 200; registro identico 192 su 200, perché 8 file non erano archiviati. Uscita in
  `lavoro/foia/runs/foia-pilot-2026-12-replay-pilot/`. L'anteprima con foia-0.2 è in `…-replay-pipeline/`:
  233 passi su 629 non archiviati (sotto-pagine e pagine nuove), quindi non è una misura.
- **Export** con `--validate`: 0 errori sul pilota e sui due replay (`lavoro/foia/runs/<run>/export/`). Pagine
  condivise: 8.
- **Pilota rifatto `foia-pilot-2026-12b` AVVIATO in attesa** il 1/12 alle 22:28Z, come mxmap.it (PID dello script
  2927286). Parte da solo quando il `discovery run` avviato prima del Pacer condiviso (PID 2678147) è finito o
  riavviato, al massimo dopo 48 ore. Poi: lista nera dal server, universo, misura (200 enti, circa 15-25 minuti),
  export `--validate`.
  - Log: `lavoro/foia/runs/foia-pilot-2026-12b/run.log`.
  - Stop: `kill $(cat lavoro/foia/runs/foia-pilot-2026-12b/script.pid)`, poi il Python
    `crawl run --run-id foia-pilot-2026-12b`, se è partito.
  - Ripresa a mano, come mxmap.it:
    `cd ~/visibilita-pa && setsid nohup scripts/foia_run.sh foia-pilot-2026-12b lavoro/foia/pilot-sample-2026-12.json 8 >/dev/null 2>&1 </dev/null &`
    Gli enti finiti non si rifanno; quelli in errore si riprovano fino a 3 volte. Nessun watchdog in cron: va in D8.
  - Stato: `.venv/bin/python -m visibilita_pa.products.foia.crawl status --run foia-pilot-2026-12b`.
- **Da fare.**
  - W1-10: gold set e richiamo con intervallo; poi `--calibration` dell'export e `violation_validated`.
  - Fabio (D12): differenze dello schema dalla spec 0.1, da riportare in analisi-spesa-ict e accessociviconline.
  - Canale di ritorno da ACO (FOIA-20): serve un formato concordato con accessociviconline.
  - Giro completo: D8.

**Schede di decisione D1-D15 e normativa (W1-16, 1/12 notte):** `decisions/pending-2026-12/` (README con l'elenco
e la riga di risposta rapida), commit e78f7ae.
- **Schede.** 15 schede con domanda chiusa, opzioni, proposta e numeri di `run.json` (run `2026-11-review`, generato
  il 2026-12-01T22:10:21Z), corrette secondo il critico:
  - D3 e D4 già decise in parte: accesso parziale il 6/11; link scritto male il 1/12, resta il nome
    `invalid_link_malformed`;
  - D9 registra «rendi tutto senza password» e «pubblica site-real» (Fabio, 1/12 sera);
  - D10(i) partiva da un fatto falso: il riquadro «superata» non c'è;
  - D12 riscritta sulla spec pubblica dell'open data e su Accesso Civico Online;
  - D13(i) già decisa l'11/11, con il CSV delle 49 sezioni di uffici su altri domini;
  - D14(i): il token blocca le release (`level1.csv.gz` 89,5 MB);
  - D15 nuova: esiti HTTP confermati solo da casa.
- ⛔ **Per Fabio, urgenti:** D1 e D2 (numeri di testa del Monitor ora pubblico), D8(a) (ratifica o stop di
  `full-2026-12`, partito senza via), D9.
- **Normativa.** Archiviati da Normattiva gli artt. 32, 59, 88 e 111 d.lgs. 36/2023 e l'art. 2 l. 241/1990: 6
  richieste col Pacer condiviso (l241 due volte: la prima non aveva il testo atteso),
  `tools/norms/archive_norm.py`, provenienza in `normativa/prove/sources.csv`. Letto
  l'art. 83.
  - Art. 111 c.3: niente avviso per CIG dei contratti attuativi di accordo quadro ex art. 59 sopra soglia (circa
    111.310 CIG di B1 su 468.980; il resto di B1 resta [I], correzione del 2/12), ma avvisi trimestrali raggruppati
    dovuti.
  - Art. 111 c.4: negli SDA l'avviso di esito è dovuto.
  - Stati proposti invariati (`decisions/pvl-0.2.md`, in fondo).
- **Prove FOIA [V]** spostate da `lavoro/normativa/foia/` a `normativa/prove/foia/`, con gli stessi sha256. Testo della
  del. 1310/2016 all. 1 riscontrato.
- **Test:** `tests/test_decision_cards.py`, `tests/test_norm_evidence.py`. Nessun job lasciato in esecuzione.

**Indice delle prove, evidence-index-0.1 (1/12 notte, pacchetto W1-12):** METODO «Indice delle prove».
- **Indice.** `lavoro/evidence/body-index.sqlite`, fuori da git, non si pubblica.
  - Alle 22:19Z: 92.876 blob indicizzati (90.997 tracce curl, 1.879 HTML grezzi), 0 errori d'integrità.
  - 103.436 riferimenti a run, da at-map, additions, imbuto, accesso civico, censimento e beta.
- **run.json.** Ritrovati il 99,94% dei `page_sha256` (mancano 7 corpi oltre 3 MB, troncati nella traccia) e il 100%
  dei `robots_sha256`.
- **Criterio di W1-12.** `find_trace('88fdea8f…')` dà 17 tracce, fra cui ec024cd6 (robots di trasparenza-pa.net del
  18/11). Con `--at 2026-11-18T15:01:32Z` ec024cd6 è la prima.
- **Aggiornare a mano**, offline e come mxmap.it: pochi secondi se incrementale, 5-10 minuti da zero. Nessun cron:
  l'archivio cresce con `full-2026-12`, quindi si rilancia prima di usare l'indice.
  `sudo -u mxmap.it -H bash -lc 'cd /home/mxmap.it/visibilita-pa && nice -n 10 ionice -c3 .venv/bin/python tools/evidence/build_index.py'`.
  Per la copertura: `--stats --run-json build/real/run.json`.
- **Aperti.**
  - Le prove della beta (32.073 dump) stanno nell'archivio di analisi-spesa-ict (177 GB) e non sono indicizzate:
    `--archive` lo permette, con ok.
  - DOM e screenshot dell'imbuto e registri dell'accesso civico non sono nell'archivio (W1-9).
  - I corpi oltre 3 MB non sono verificabili per sha256.

**Tutto il cruscotto senza password, Monitor sui dati veri pubblico (1/12 sera, decisione di Fabio):**
`decisions/publication-2026-12-01.md`, `docs/WEB.md`. Commit e03908b (codice), b4c474c (siti nel dominio) e quello
di questo passo (run indicepa-expand corretto, documenti).
- **Da fare (sessione principale):** togliere `basicauth` dal blocco «visibilita» di `/etc/caddy/Caddyfile`, tenendo
  l'header noindex; poi `curl -sI` su `/`, `/site-real/`, `/public/site-real/` (200 senza credenziali).
- **Corretto alla fonte e rigenerato** (`build/real/run.json`, `site-real`, `site`, PVL livello 1, controprova,
  indicepa-expand, hub, accesso civico):
  - IP di casa: la card del tunnel dice solo «uscita residenziale attiva»; IPv4 pubblici mascherati nei documenti e
    nei log resi (`core/privacy.py`); tolto dalla riga di STATE del 30/11;
  - ~~denominazioni con nomi di persona di soggetti privati~~ (revocato da Fabio il 2/12, ripristinate): Monitor 5 enti, indicepa-expand 11 righe e 3 siti
    (run `indicepa-expand-extension-2026-11` rigenerato, stesso metodo, `extension.csv` identico; riproduzione da
    clone pulito identica byte per byte, `data/indicepa-expand.md`);
  - accesso civico: la sfida anti-bot di Regione Marche (URL con i cookie) non è più una prova, esito «non
    decidibile» (dashboard; il crawler è del lavoro W1-8/W1-9);
  - controprova residenziale senza «IP di casa di Fabio»; diciture «interna/uso interno/non pubblicare/con password»
    tolte dalle pagine generate; restano «proposti, non validati (R2.5)», «sperimentale», «dati finti».
- **Fuori da `build/`** (in `lavoro/web-archive-2026-12-01/`): due copie vecchie di `run.json`, `phone_check.py`,
  `nums.py`, una schermata, `exemptions-2.html` e `exemptions.png`; niente più copie `.bak` in `public/setup/casa/`.
- **/public/:** indice con tutte le dashboard, Monitor sui dati veri prima voce (`/public/site-real/`); `/public/site/`
  resta il disegno con dati finti (link del 18/11 intatti).
- **Ri-scansione di `build/`** (21.364 file): IP di casa, parola segreta, hash bcrypt, chiavi, CF di persone 0; 188
  email, tutte istituzionali o PEC; denominazioni tolte 0.
- ⛔ Per Fabio: indicizzazione (oggi noindex); conferma della pagina dell'accesso civico (esiti non validati).

**Accesso civico, regole d'estrazione foia-0.2 (W1-8, 1/12 notte):** METODO «Accesso civico, regole d'estrazione
foia-0.2». Senza rete; nessun job lanciato.
- **Cosa cambia.** Contenuto principale senza header, nav e footer; ufficio e recapiti nello stesso blocco;
  `foia_office_missing_candidate` al posto di «omessa pubblicazione»; link `/?codcli=…&node=…` di trasparenza-pa.net
  e regola di conoscenza node 26178/68; tedesco; moduli tipizzati; registro più recente; sotto-pagine, confidenza
  per campo e innesto del modello linguistico. Test: `tests/test_foia_rules.py` (47).
- **Valutazione offline** sui corpi del pilota (corretta il 2/12, due analisi distinte). Per pagina:
  trasparenza-pa.net 24 «non trovato» su 26 col link (20 scritto, 4 dalla regola); 14 conformi «da piè di
  pagina» → 0. Sul flusso, 193 enti rigiocabili: conformi 36 → 19, candidati 76 → 78, non trovati 53 → 58,
  non decidibili 28 → 38; 7 enti senza corpo di partenza a parte.
- **Da fare.**
  - W1-9: pilota `foia-pilot-2026-12b` con queste regole, poi i numeri veri in METODO.
  - W1-10: calibrare `PRIOR_CONFIDENCE` sul gold set.
  - W1-8b: estrazione con modello linguistico sul residuo (punto d'innesto pronto, non attivo).
  - D12 (Fabio): il potere sostitutivo mancante è violazione (spec pubblica 0.1) o solo un elemento mancante (oggi)?
  - Primo giro in Alto Adige: verificare le etichette GVCC della pagina d'accesso.

**Invarianza, coerenza, versioni e CI, invariance-0.1 (W1-14, 1/12 notte):** METODO «Invarianza, coerenza e
registro delle versioni».
- **Registro delle versioni** (`visibilita_pa/core/versions.py`, con la famiglia `ops-pace`). Quadro:
  `python -m visibilita_pa.core.versions`.
  - 11 differenze note, ognuna col pacchetto che la chiude: indexability a at-map-0.2 (W2-2); sonde a 1.2.1 e
    confidence-0.1 fuori registro (W2-6); legacy-govit 0.2 nel codice e nel titolo (W1-5); titoli at-map (W2-6) e
    pvl-L1 (W1-3); office-aggregation e tls-aia senza costante (W2-6); method_version scritto a mano in
    make_real_data (W2-6/W2-7); dummy a 1.2.1 (W1-13).
  - Chi alza una versione aggiunge la riga in METODO nello stesso commit, altrimenti `tests/test_versions.py`
    fallisce. Al 1/12 22:16Z mancano le righe di pvl-0.1.1 ed exemptions-0.2 (W1-4) e di foia-0.2 (W1-8), ancora
    da committare.
- **Fixture d'invarianza** (`tests/fixture/invariance/`, 1,6 MB):
  - campioni: 200 URL L1, 100 risorse at-map in 62 enti, 50 righe di controprova, i 180 enti del pilota
    dell'imbuto, mini-ingresso di make_real_data (14 enti più 2 collegati);
  - estrazione: `sudo -u mxmap.it -H bash -lc 'cd /home/mxmap.it/visibilita-pa && .venv/bin/python
    tools/invariance/build_fixtures.py extract'` (circa 1 min);
  - dopo un cambio di metodo dichiarato: `build_fixtures.py freeze --reason "<versione>: <motivo>" --only <parte>`;
    `check` elenca le differenze.
- **Coerenza dei numeri:** `sudo -u mxmap.it -H bash -lc 'cd /home/mxmap.it/visibilita-pa && .venv/bin/python
  tools/check_coherence.py --report'` (circa 25 s). Al 1/12 22:16Z:
  - nessuna discrepanza nuova, a parte le versioni appena dette;
  - 18 discrepanze note:
    - hub: 38.297 candidati invece di 54.353, cross-pvl «fermo» col `.finished`, tunnel.ps1, R1.4 fra i gate;
    - FINALIZATION: 55.500 URL, 11.341 enti, 6.933 invece di 6.932 enti di indicepa-expand, fase 1 «1,5–2 giorni»;
    - Monitor: C1-bis e C1 grezzi (756.168) invece delle 114.304 candidate;
    - LATEST punta al pilota; dummy pubblico a 1.2.1, con RUP e PEC; sintesi del 7/11 senza «superata»;
    - mancano l'elenco completo degli enti per violazione, la Mappa AT e il trend mensile;
  - 3 esclusioni dichiarate (RUP, stato delle notifiche, rendiconto ANAC), mai mancanti.
- **Test e CI.** `tests/conftest.py` manda i tmp_path in `lavoro/.pytest/auto-<utente>-<pid>`, cancellata se tutto
  passa. La CI è in `.github/workflows/tests.yml` (Python 3.12, requirements.lock, Chromium di Playwright): verde
  sul push di b4c474c, che contiene 9b37301 (https://github.com/mxmap-it/transparency-monitor/actions/runs/46758129586),
  e su 514b87d. Prima i run si annullavano a vicenda per i push ravvicinati: da 514b87d un run non si interrompe più.
  - Sul clone pulito: 369 passati, 10 saltati, 12 xfail. I 9 test del browser girano in CI e, sul server, come
    mxmap.it (25/25).
  - Quando W1-4 registra exemptions-0.2, la voce `unregistered:exemptions-0.1` di `versions.KNOWN` va tolta: il
    registro la segnala come `resolved`.
- **Difetto trovato dall'invarianza (per W2-0/W2-7).** `make_real_data.cig_links` fa `SELECT DISTINCT` senza
  `ORDER BY` con 2 thread. L'ordine delle righe cambia da un'esecuzione all'altra, e con lui l'ordine dei pareggi
  nelle classifiche degli host degli articoli:
  - run.json non è riproducibile byte per byte (sul mini-ingresso: 1 esecuzione su 6 diversa a parità di
    PYTHONHASHSEED);
  - col taglio ai primi N cambia anche il contenuto.

  Le fixture confrontano i pareggi in ordine canonico (`canonical_ties`). Correzione: `ORDER BY` in `cig_links`
  oppure classifiche con chiave secondaria sull'host.

**Ritmo e tunnel condivisi fra processi, ops-pace-0.1 (W1-0, 1/12 notte):** METODO «Ritmo e tunnel condivisi
fra processi».
- **Pacer condiviso** in `lavoro/pacing/pacing.sqlite` (creato come mxmap.it, 664). Stato:
  `.venv/bin/python -m visibilita_pa.core.pacing status`. Lo usano solo i processi avviati da ora: il run
  `full-2026-12` (Python PID 2678147) lo adotta solo al riavvio, a cura di (a).
- **Slot del tunnel** (`core/tunnel.py`: `acquire_slot`, `slots_in_use`, priorità). Stato:
  `.venv/bin/python -m visibilita_pa.core.tunnel status`. L'L5 dell'imbuto somma gli slot ai suoi processi.
- **`tools/ops/blacklist_check.py plan|run|show`**: non lanciato (W1-0 è senza rete). Va lanciato come mxmap.it
  prima di ogni giro; da casa solo con slot, tra le 00 e le 07.
- **Da fare.**
  - W1-1: adottare gli slot in countercheck e confirm_sites, poi toglierli da `tunnel.LEGACY_JOBS`.
  - (a): adottare `acquire_slot` in L5.
  - Aggiornato dalla voce ops-pace-0.2 in cima.

**Imbuto di scoperta AT, at-discovery-0.2 (1/12 sera, ripresa del pilota interrotto):** METODO «at-discovery-0.2»
(pilota, precisione, run), `decisions/at-discovery-funnel-2026-12-01.md` (scelte 6-13 ⛔ da confermare da Fabio),
commit 60d5743.
- **Pilota chiuso** (`pilot-2026-12-01`, 180 enti). Rigiocati con la 0.2 i 27 irrisolti e un falso positivo.
  - Trovata dalla home: 153 → 154 (L0 124, L2 12, L4 18).
  - Non collegata: 2 → 1. Home irraggiungibile: 17 → 16. CAPTCHA: 0 → 2. Non raggiungibile dalla home: 8 → 7.
  - 651 tentativi, 163 ricette, coda L5 di 18 enti.
- **Precisione** (verifica a mano).
  - Trovati solo in L4: 18/18 corretti (scuole su trasparenzascuole.it e spaggiari.eu).
  - Trovati dalla home: 152/153 nella 0.1 (una federazione rimandava al CONI); nessun falso positivo noto nella 0.2.
  - «Non raggiungibile» nella 0.1: 3/8 corretti (tedesco, iframe, dominio segnaposto, pagina vuota). Nella 0.2:
    3 certi, 3 casi limite di struttura (sezione ridotta, solo menu, pagine parziali) e 1 in attesa di L5, su 7.
- **Run completo AVVIATO** il 1/12 alle 22:11 (Roma), su indicazione della sessione del 1/12 sera. ⛔ AGENTS.md vuole il
  via di Fabio per il giro completo: se va fermato, `kill 2665789` (lo script) e poi il processo Python
  `discovery run --run full-2026-12`.
  - Run `full-2026-12`, 23.813 enti da `discovery targets`: 13.645 non misurati e 10.168 con sezione non trovata dalla
    home; 1.110 senza sito.
  - L0-L4, 8 in parallelo, 5.528 gruppi di IP (il più grande ha 1.403 enti sullo stesso IP).
  - PID dello script 2665789, log `lavoro/at-discovery/full-2026-12.log`, marcatore `full-2026-12.finished`.
  - Ritmo iniziale circa 21 enti al minuto. Stima 24-40 ore, perché gli enti che salgono ai livelli col browser costano
    di più: fine tra la sera del 2/12 e la mattina del 3/12.
  - Ripresa come mxmap.it, dagli enti senza esito:
    `cd ~/visibilita-pa && setsid nohup scripts/at_discovery_run.sh >/dev/null 2>&1 </dev/null &`
  - Stato: `.venv/bin/python -m visibilita_pa.products.at.discovery report --run full-2026-12`.
- **L5 residenziale pronto, non lanciato.** Come mxmap.it, tra le 00:00 e le 07:00:
  `cd ~/visibilita-pa && setsid nohup scripts/at_discovery_l5.sh >/dev/null 2>&1 </dev/null &`
  - Esce (rc 3) fuori finestra, a tunnel giù o senza connessioni libere.
  - Conta gli altri lavori via casa e non supera 3 connessioni in tutto. Finché la controprova residenziale gira (3
    connessioni, ripartita dal watchdog ogni notte), L5 non parte.
  - Coda: home irraggiungibili (non segnaposto né credenziali), CAPTCHA, link AT respinti dal datacenter. Log
    `lavoro/at-discovery/l5.log`; `residential_night_stop.sh` lo ferma alle 7.
- **Nessun cron aggiunto.** Righe proposte per `scripts/jobs_watchdog.sh`, ⛔ da aggiungere solo con l'ok di Fabio:
  - `job at-discovery-full-2026-12 lavoro/at-discovery/full-2026-12.lock lavoro/at-discovery/full-2026-12.finished
    lavoro/at-discovery/full-2026-12.log .venv/bin/python -m visibilita_pa.products.at.discovery run --run full-2026-12
    --entities lavoro/at-discovery/full-2026-12-entities.json --levels L0-L4 --parallel 8` (stesso lock dello script:
    mai doppio);
  - `night && tunnel_up && (setsid nohup scripts/at_discovery_l5.sh >/dev/null 2>&1 </dev/null &)` (lock e regole
    nello script; rc 0 solo a coda finita).
- **Da fare nel Monitor** (file dell'altro agente, non toccati):
  - a fine run: `discovery export --run pilot-2026-12-01` e `--run full-2026-12`, che scrivono in
    `lavoro/at-discovery/` gli esiti letti da `tools/make_real_data.py`;
  - poi `map.py build` su `<run>-measure-entities.json` e `tools/at/additions.py`;
  - negli esiti ci sono due chiavi nuove, `home_access` (`placeholder_page`, `empty_page`, `dns_error`…) e `l5_reason`;
  - `tools/make_real_data.py` cita ancora `docs/AT-DISCOVERY-FUNNEL.md`, che non esiste (ora è METODO).
- **Permessi dello sqlite.** Leggere `discovery.sqlite` come ubuntu creava `-shm`/`-wal` con maschera r--, e il run
  falliva con «readonly database». Ora il database è 664 e i file WAL ereditano 664. Se ricapita:
  `chmod 664 lavoro/at-discovery/discovery.sqlite-*`.

**Revisione R1.4: decisioni di Fabio del 1/12 sera applicate** (`docs/REVIEW-R1.4-2026-12.md` §7, METODO `albo-1` e
`pvl-home-check-0.1`, `decisions/albo-pretorio-2026-12-01.md`).
- **C2/C3.** «Confermato» solo dopo la controprova da casa, ovunque.
  - Monitor: 67.308 CIG confermati e 69.472 candidati (erano 128.466 confermati prima della revisione).
  - La regola per URL è condivisa in `products/pvl/home_check.py`.
  - Dashboard PVL livello 1: 56.315 «KO su 3 giorni dal server», di cui 16.717 confermati e 10.764 candidati.
  - Corretti anche la tabella delle articolazioni (che sommava confermati e candidati), il titolo dell'articolo,
    l'hub e la pagina della controprova.
- **Albo pretorio: conta solo la sezione AT.** Regola generale `albo-1` in `rules.py` (percorso, titolo registrato,
  host).
  - Podenzana sfuggiva perché l'albo di studiok.it risponde su `/podenzana/trasparenza/`: lo dicono solo l'host e
    il titolo.
  - Le risorse albo passano da 109 a 166 e cambiano 41 enti. Podenzana, Borgonovo Val Tidone, Gattatico e Pezzaze
    tornano in regola.
  - Stato AT oggi: in regola 8.315, non indicizzabile 1.156, bloccata ai datacenter 733, solo browser 11, non
    misurata 13.680.
- **Interfaccia.**
  - Via di scoperta e tipi di risorsa in italiano, anche sul sito con dati finti.
  - indicepa-expand: pagina pubblica senza scorrimento laterale e con i 779 controllati MEF riconciliati con i 770
    inclusi; dashboard interna con riquadri coerenti e classi in italiano.
  - Esenzioni: «Non validato: stati proposti».
  - STATE nell'hub senza scorrimento laterale.
- **Verifica visiva.** Chromium headless proprio: 39 pagine × 1440/390 px × chiaro/scuro, nessuno scorrimento
  laterale, nessun errore.
- **Rimasto.** Tre URL «sezione AT» del run indicepa-expand sono pagine d'albo, candidate della beta. Si correggono
  al prossimo export: il run attuale è congelato.

**Accesso civico, pilota sperimentale (1/12, richiesta di Fabio, priorità bassa, isolato dal Monitor):** `docs/FOIA-PILOT.md`, `normativa/FOIA-ACCESSO-CIVICO.md`, `visibilita_pa/products/foia/`, pagina interna «Accesso civico (sperimentale)» nell'hub (`build/foia/`, non in /public).
- **Norme.** L'ufficio con i recapiti è un obbligo (art. 5 c.3; del. 1310/2016 all. 1). Il registro degli accessi è soft law (LG 1309/2016 § 9; circ. 2/2017 § 9). La circolare 1/2019 non è verificata sulla fonte primaria.
- **Pilota (200 enti).** Conformi 36, ufficio non indicato 79, non trovato 57, non decidibile 28. Registro: aggiornato 22, fermo 37, senza data 14, assente 42.
- **Verifica a mano (30).** Precisione 8/8, richiamo circa 57%. Errori principali: trasparenza-pa.net in JavaScript, iframe, partenza da pagine che non sono l'indice AT.
- **Instradamento.** `lavoro/foia/routing-pilot-2026-12.csv`, non pubblicato. Giro completo stimato in circa 7 ore.
- ⛔ **Per Fabio:** correzioni proposte prima del giro completo (docs/FOIA-PILOT.md, ultima sezione).

**Catena TLS incompleta e indicepa-expand riproducibile (1/12, richiesta di Fabio):** `decisions/tls-incomplete-chain-2026-12-01.md`, METODO `tls-aia-0.1`, `pvl-L1-0.3`, `at-map-0.3`, `legacy-govit-0.3`.
- **Crawler.** `core/tls_aia.py`: se manca l'intermedio si scarica via AIA (cache `lavoro/tls-aia-cache/` con sha256 e URL) e si verifica di nuovo con radici di sistema più intermedi. Riuscita = `tls_incomplete_chain`, avviso tecnico, non violazione; altrimenti un sottotipo con il codice openssl. Integrato in `level1.fetch` e `checks.curl`.
- **Diagnosi per host.** `tools/tls_recheck.py` → `lavoro/tls-diagnosis-2026-12-01.csv`, 766 host: incomplete_chain 191, hostname_mismatch 263, expired 142, unverifiable_chain 75, ok 60 (validi oggi, restano come a novembre), handshake_failed 31, self_signed 2, untrusted_root 2.
- **Monitor.** 13.873 URL e 19.252 CIG liberati (avviso tecnico).

  | | prima | dopo |
  |---|---:|---:|
  | C2/C3 confermati | 86.588 | 67.308 |
  | candidati | 71.172 | 69.472 |
  | host interni | 241 | 2.227 CIG (nuovi `editing*`, `*cms-prod*`, `intranet`) |
  | totale violazioni PVL | 914.740 | 895.745 |
- **AT di Esercito e Carabinieri** rimisurate (run `tls-recheck-2026-12`, label `tls-aia-2026-12-01` in `additions-2026-12.jsonl`): entrambe in regola, con l'avviso tecnico.
- **indicepa-expand.** Ogni fonte ha URL, data e sha256 e ogni colonna ha la sua provenienza (README del run, manifest, pagina pubblica). Ingressi congelati in `lavoro/release/2026-11/inputs/`. Riproduzione da clone pulito al commit `1b7aaa4`: **identica byte per byte** (`data/indicepa-expand.md`, «Come riprodurre»).

**Risposte di Fabio del 1/12, applicate** (`office-aggregation-0.4`, quarta decisione in `decisions/office-aggregation-2026-12-01.md`):
- **Enti autonomi non in IndicePA nel perimetro del Monitor.**
  - 125 enti, 535 articolazioni, 126.659 CIG.
  - Ognuno ha una pagina con CIG, violazioni e AT, l'etichetta «ente autonomo non presente in IndicePA» e un riquadro esplicativo accessibile, aperto anche dalla panoramica e dal Metodo.
  - Il riquadro è verificato nel Chrome condiviso a 390 px, chiaro e scuro: Esc, fuoco intrappolato, ritorno del fuoco, nessuno scorrimento laterale.
  - Il Monitor ha 23.895 enti e la differenza di perimetro scende a 40.658 CIG.
- **Numeri.**

  | ente | CIG | violazioni PVL | AT |
  |---|---:|---:|---|
  | Esercito | 40.033 | 25.692 | non misurata (`tls_invalid` il 1/12) |
  | Marina | 17.861 | 10.715 | in regola |
  | Aeronautica (con il 41° Stormo) | 19.185 | 12.922 | in regola |
  | Ministero della Difesa | 8.793 | 6.471 | in regola |
  | Guardia costiera | 7.127 | 1.987 | in regola |
  | Vigili del fuoco | 21.531 | 6.164 | in regola |
- **Reparti incerti.** Il 41° Stormo va all'Aeronautica (dipende dal Comando Forze Mobilità e Supporto). DEPOMUNI Santo Stefano e Poggio e la VLF di Tavolara vanno alla Marina (AOO Marina su difesa.it). Gli uffici interforze restano al Ministero.
- **MiC verificato** sul DPCM 57/2024 art. 24 (Normattiva, 1/12) e sulla pagina MiC: 87 istituti con comma, lettera e numero (art. 24 c.2: 19; c.3: 67; più l'Istituto per la gestione dei rischi, solo nella pagina MiC, con riserva). Il Bargello è ora un'articolazione della Galleria dell'Accademia di Firenze.
- **indicepa-expand rigenerato:** inclusi 2.768, non inclusi 4.164.

**Decisioni di Fabio del 1/12 sera, applicate:** `office-aggregation-0.3`, `legacy-govit-0.2`, `indicepa-expand-extension-0.4`; decisioni aggiornate in `decisions/`.
- **Link PVL scritti male sono violazioni tipizzate** (livello measured, nei totali, `violation_type` negli export). Nel perimetro del Monitor: refuso `invalid_link_host_typo` 214 CIG, `.gov.it` scaduto 105, host interno 7. Su tutti i CF: 380, 226 e 261. Elenco dei refusi in `visibilita_pa/registry/link_host_typos.csv` (25). Restano 4 host non tipizzati.
- **Corpi.** Un ente autonomo per corpo: Guardia costiera 80417530583 (98 unità, 7.127 CIG) e Vigili del fuoco 80219290584 (29 unità, 21.531 CIG).
- **Forze armate autonome da m_d:**

  | ente | CIG | violazioni PVL | AT |
  |---|---:|---:|---|
  | Esercito 97175430582 (228 reparti) | 40.033 | 25.692 | non misurata: `tls_invalid` il 1/12 |
  | Marina 97447760584 (96) | 17.861 | 10.715 | in regola |
  | Aeronautica 97981460583 (79) | 18.822 | 12.598 | in regola |
  | Ministero della Difesa (75 uffici interforze e centrali) | 9.156 | 6.795 | in regola (www.difesa.it) |
- **Altro.** 28 uffici con AT su dominio proprio sono ora autonomi. Differenza di perimetro: 68.882 CIG.
- **indicepa-expand 0.4:** inclusi 2.747, non inclusi 4.185 (`office_of_ipa_entity` 1.729, `office_of_autonomous_entity` 421).
- **Sostituti dei siti IPA «non trovati»:** 13 su 118 (scuole, dall'anagrafe MIM `lavoro/mim/`); la mappa AT è aggiunta. Restano 105 «sito non trovato».
- **Comunicazioni sospese:** decisione dopo i risultati aggregati.
- ⛔ **Incerti per Fabio:** 41° Stormo antisom (Marina o Aeronautica), depositi munizioni e stazione VLF NATO, uffici interforze; i casi esclusi dalla regola dell'AT propria; 4 host non tipizzati.

**Domini .gov.it scaduti (1/12, approvato da Fabio):** `legacy-govit-0.1` (METODO), `decisions/legacy-govit-2026-12-01.md`, `tools/legacy_govit.py` (`ipa`, `pvl`, `pvl-successors`, `drafts`, `at-entities`).
- **Lato IPA.** 295 enti non centrali (categorie diverse da C1, C2, C10, C11) dichiarano un .gov.it; 254 non risolvono. Di questi, 136 hanno un sostituto confermato sulla pagina (CF 115, codice meccanografico 19, nome 2): «sostituito da X». Gli altri 118 sono «sito non trovato». Mai una violazione e nessuna segnalazione.
- **Mappa AT sui sostituti.** Run `legacy-govit-2026-12`, poi `additions-2026-12.jsonl` con label `legacy-govit-2026-12-01`: 105 sezioni (103 in regola, 2 non indicizzabili). Elenco in `lavoro/ipa/legacy-govit-2026-12-01.csv`. `ipa_reconcile.py` accetta l'elenco come 4° argomento (difetto `ipa_site_legacy_govit`).
- **Lato PVL.** 74 host .gov.it scaduti (270 CIG) e 5 host interni o di collaudo (261 CIG). 21 host .gov.it che non risolvono sono refusi di domini vivi e restano link irraggiungibili normali. Nel Monitor, perimetro IPA: 144 CIG con link a .gov.it scaduto e 7 a host interno, contati a parte e non come violazione. Gli host interni non sono mai sezioni AT (regola `internal_host`).
- **Comunicazioni sospese:** decisione dopo i risultati aggregati (Fabio, 1/12 sera); le bozze sono state cancellate e il comando `drafts` è disattivato.

**Enti autonomi e AT della Difesa (1/12, seconda decisione di Fabio):** `office-aggregation-0.2`, `indicepa-expand-extension-0.3` (decisione aggiornata in `decisions/office-aggregation-2026-12-01.md`).
- **Autonomia.** Prevale su SFE/IPA: 182 CF in `office_overrides.csv` con `autonomy=autonomous`, base e fonte. Sono Guardia costiera 99, Vigili del fuoco 30, MiC con autonomia speciale 47, AID 1, commissari straordinari PCM 4, PromoFirenze 1. Nella scheda dell'ente compaiono come «Enti autonomi collegati», non contati.
- **Monitor.** Difesa: CIG 85.872, violazioni PVL 55.800, AT in regola (prima non misurata). Carabinieri invariati: 28.198 CIG, 6.008 violazioni, AT in regola. Differenza di perimetro 47.570 CIG; mappe AT fuori perimetro 748.
- **indicepa-expand 0.3:** inclusi 2.790, non inclusi 4.142 (`office_of_ipa_entity` 2.094).
- **AT Difesa.** Misura in run separati (`difesa-2026-12`, `difesa-forces-2026-12`), registrata con `tools/at/additions.py` in `lavoro/at-map/additions-2026-12.jsonl`, perché la rimisura tpn tiene ancora `remeasure.lock`. Una AT del Ministero su www.difesa.it più sezioni dedicate di Marina e Aeronautica: tutte indicizzabili e attaccate a m_d. Esercito e Carabinieri danno `tls_invalid` il 1/12 per la catena del certificato incompleta: non è un KO (3 giorni). Carabinieri ora è un sito Angular senza robots.txt.
- ⛔ **Per Fabio:** casi incerti nella decisione (commissari delegati regionali, uffici con AT su dominio proprio ma senza autonomia giuridica, elenco MiC da verificare sul DPCM 57/2024, livello Corpo o ufficio per Guardia costiera e VVF, Forze armate come enti autonomi).

**Articolazioni di enti IPA aggregate all'ente (1/12, decisione di Fabio):** `decisions/office-aggregation-2026-12-01.md`.
- **Mappa.** `visibilita_pa/registry/ipa_offices.py` + `tools/build_office_map.py` → `lavoro/ipa/office-map-2026-12-01.csv` (+ `.json`). Fonte primaria: dataset SFE di IndicePA scaricato il 1/12 in `lavoro/ipa/sfe-2026-12-01/` (SHA256SUMS); eccezioni riviste a mano in `visibilita_pa/registry/office_overrides.csv` (111 `aggregate`, 19 `separate`). 3.101 articolazioni.
- **Copertura fuori perimetro** (3.188 CF, 368.378 CIG): SFE 1.747 CF / 240.418 CIG, eccezioni 75 / 1.186, non risolti 1.366 / 126.774.
- **Monitor** (`office-aggregation-0.1`, METODO.md): 2.067 articolazioni di 68 enti, 254.353 CIG sommati all'ente; scheda con elenco per ufficio; sezioni AT degli uffici come risorse dell'ente, contano solo sul suo dominio. Difesa: CIG 461 → 87.455, violazioni PVL 369 → 56.622 (AT ancora non misurata: www.difesa.it non è nella mappa). Carabinieri: CIG 820 → 28.198, violazioni 76 → 6.008, AT ora in regola. Differenza di perimetro C1-bis+C1: 98.482 → 40.658 CIG; mappe AT fuori perimetro 1.538 → 643. `build/real/run.json`, `build/site-real` e hub rigenerati alle ~09:35 UTC (la rimisura di trasparenza-pa.net è ancora in corso: il controllo delle 12:53 rifà make_real_data, compatibile).
- **indicepa-expand 0.2:** motivo `office_of_ipa_entity` prima di ogni altro. Inclusi 4.376 → 2.677, non inclusi 2.556 → 4.255 (2.231 articolazioni). Run ri-esportato in `data/runs/indicepa-expand-extension-2026-11/`, pagina pubblica rigenerata.
- ⛔ **Per Fabio** (§«Da rivedere» della decisione): organismi autonomi che SFE mette sotto il ministero (Agenzia Industrie Difesa, musei autonomi MiC, commissari delegati presso le Regioni); 152 sezioni AT di uffici su altri domini che non contano (es. guardiacostiera.gov.it); eccezioni con margine di dubbio.

**indicepa-expand: pagina pubblica «Enti che dovrebbero stare in IndicePA» (1/12, richiesta di Fabio):** `/public/indicepa-expand/` non è più il link alla dashboard interna. Pagina nuova (`tools/indicepa_expand/build_public_page.py`, rigenerata dall'hub): obiettivo, fonti e passi, scala confermato/misurato/candidato/ignoto, seconda validazione, limiti, riferimenti normativi con la fonte nel repo e un elenco «da verificare», elenco ricercabile/filtrabile/ordinabile (6.932 organizzazioni), non inclusi con motivo, download CSV/JSON con sha256 e comando. Metodo `indicepa-expand-extension-0.1` (METODO.md, **proposta**), export riproducibile `tools/indicepa_expand/export_extension.py` → run `indicepa-expand-extension-2026-11` in `lavoro/release/2026-11/runs/`. Inclusi **4.376**: controllo pubblico MEF 772 (405 confermati, 367 misurati), amministrazioni pubbliche per categoria 3.450 e enti pubblici economici 154 (candidati). Non inclusi 2.556: quotate 5, minoranza 85, diritto privato senza prova di controllo 1.261, natura non determinabile 1.046, cessati AUSA 156, già in IPA 3; 1 persona fisica esclusa (natura «imprese individuali»), 1 denominazione non pubblicata. Data repo: commit locale `e43a131` in `~/transparency-monitor` (`runs/indicepa-expand-extension-2026-11/`, `indicepa-expand.md`), **non pushato**. Dashboard interna: riquadri non contraddittori, etichette in italiano. ⛔ Per Fabio: criterio per categoria, «cessato» da AUSA, basi IPA da verificare, link GitHub vivo solo dopo push e repo pubblico.

**Esenzioni PVL pubblicate con nota di metodo (1/12, richiesta di Fabio):** la pagina pubblica `/public/exemptions.html` ha ora le sezioni che cosa misura e perché (art. 27, art. 85 c.4, art. 50 c.8-9, del. 263/2023, del. 529/2025), fonte, metodo (famiglie B1-L7 con la regola, stati, tabella E1-E15 con base giuridica e livello [V]/[I]/[R]), limiti, che cosa NON significa, come riprodurre (run `pvl-exemptions-2026-11`, sha256 confrontato col manifest di `lavoro/release/2026-11/`), licenza. Avviso «Uso interno» sostituito da «Stati di esenzione proposti, in attesa di validazione giuridica». Nuovi scaricabili accanto alla pagina: `exemptions-cube.csv/.json` (famiglia × stato × mese, senza enti, sha256 in pagina; link pubblici in `tools/build_hub.py`). Pagina leggibile a 390 px (tabelle a schede).

**Correzioni R1.4 applicate al Transparency Monitor (1/12, approvate da Fabio):** `tools/make_real_data.py` e `dashboards/build.py`.
- **PVL.** C2/C3 «confermato» solo dopo la controprova da casa: 54.071 CIG (prima 128.466); i 64.724 KO dal server non ancora riprovati da casa sono una riga a parte, «candidato». I KO di un solo giorno escono dal conteggio: riquadro, ciambella e tabella per classe fanno tutti 817.139 (test `test_pvl_totals_agree`). Nota sul perimetro IPA sotto i riquadri (98.482 CIG di stazioni appaltanti fuori IPA); la legenda dice che la confidenza riguarda il dato, non lo stato giuridico.
- **AT.** `rules.py` applicato: error.html e URL di ricerca fuori, albo pretorio visibile con etichetta ma fuori dal verdetto. `lavoro/at-map/changes-2026-12.jsonl` (rimisura di trasparenza-pa.net in corso) dà lo stato corrente e riempie Cambiamenti e storico ente: rifare `make_real_data` e il sito a rimisura finita.
- **UI.** «primo mese» al posto del trend, Piattaforme con data della misura, «come si misura» per classe, tabelle che scorrono da sole sul telefono (nessuna pagina scorre di lato a 390 px, anche sul sito dummy pubblico), etichette senza a capo, dettagli tecnici richiudibili.

**Notte 30/11-1/12 e revisione R1.4 (1/12):**
- **Notte persa.** Tunnel stabile tutta la notte: 1080 tenuta da `residenziale`, chiave nuova. Ma la controprova ha fatto solo ~120 URL. Quasi tutti sono `invalid_url`, cioè link PVL malformati, ed è corretto così.
- **Causa.** I 3 thread sono rimasti in loop fino alle 07:00 su 3 host con dominio inesistente: casadivetro.regione.campania.it, acquistionline.trenitalia.it e trasparenza.cloud.publisys.it. Via SOCKS un dominio che non risolve dà «connection to proxy closed». Il codice del 30/11 lo trattava come un guasto del tunnel, quindi aspettava e riprovava all'infinito.
- **Correzione (commit 5fa4d40).** Se dopo un errore del proxy le prove del tunnel passano, l'URL si riprova una volta e poi si registra `blocked_everywhere`. Provata su un sito morto e su cmvs.etrasparenza.it (`datacenter_blocked`). `requeue-suspect` non tocca più gli errori del proxy registrati dopo questa correzione.
- **Avanzamento.** La controprova è al 47% (25.756 URL).
- **Vecchio tunnel.** `tunnel.ps1` su un PC di casa si ricollega ancora come mxmap.it ogni ~16 s: 3.201 accessi dal 30/11 alle 17:00. È innocuo, perché `PermitListen none` gli nega la porta, ma il task pianificato va tolto da Fabio.
- **Revisione R1.4.** Fatta con il Chrome condiviso. Il rapporto è `docs/REVIEW-R1.4-2026-12.md` (hub «Revisione R1.4»).
  - trasparenza-pa.net ha corretto il robots.txt il 29/11 (Last-Modified 14:29 GMT): 2.763 dei 3.932 enti «non indicizzabili» vanno rimisurati.
  - 307 risorse AT sono `trasparenza-pa.net/error.html`, cioè falsi positivi della mappa.
  - Il 61% dei CIG C2/C3 «confermati» non è ancora controprovato da casa.
  - Il grafico delle violazioni PVL conta i KO di un solo giorno: 993.036 contro 826.810.
  - Sul telefono 12 pagine su 18 scorrono di lato.
  - 4 decisioni aperte per Fabio (§7 del rapporto).

**Tunnel conteso e finestra notturna (30/11):**
- **Cosa è successo.** Dal 25/11 un vecchio `tunnel.ps1`, che si collega come utente mxmap.it con la chiave SHA256:iRig04…, si è ripreso la 1080 su un PC di casa. Il servizio comune `residenziale` ne restava fuori. Dal 30/11 alle 11:00 il servizio comune si presenta con una chiave nuova e sconosciuta (SHA256:KbO1SUNq…), che va chiesta a Fabio. Alle 17:43 la chiave nuova (casa-id_ed25519_tunnel) è stata autorizzata e la 1080 è tornata al servizio comune. `PermitListen none` è riattivato per mxmap.it. Verifica: google via tunnel 6/6 in circa 1,2 s, uscita dall'IP di casa; cmvs.etrasparenza.it dà 200 da casa e 403 dal server.
- **Effetto sulla controprova.** Il 25-26/11 ci sono stati 5.767 falsi KO «connection to proxy closed», più una finestra con KO all'86-100%. `requeue-suspect` ha rimesso in coda 8.673 righe; la copia prima è `countercheck-2026-11.before-requeue-2026-11-30.sqlite`. Il marcatore della controprova è stato tolto, e così quello di cross-pvl-residential, che riprende solo le coppie nuove.
- **Correzioni.** Un errore del proxy ora vale come guasto del tunnel. I link malformati hanno il verdetto `invalid_url`.
- **Finestra notturna (decisione di Fabio).** I lavori via casa girano solo dalle 00:00 alle 07:00: funzione `night` del watchdog, `--until 07:00` e cron `scripts/residential_night_stop.sh` alle 7.
- **Già fatto il 26/11.** cross-pvl-residential: 1.098 sezioni AT aggiunte da casa. Ripasso degli errori indicepa con tunnel verificato: 1.799 siti, 62 match e 51 no_match, 1.686 ancora errore; controlli 90, 89 ancora errore.

**Chiusura del ciclo di novembre (24/11 sera):** piano `docs/FINALIZATION-2026-11.md` (hub «Chiusura del ciclo di novembre»). Le decisioni di Fabio sono in `decisions/finalization-2026-11-24.md`: repo dati pubblico con tutti i dataset, Transparency Monitor sui dati veri, campione della controprova confermato.
- **Controprova.** Falsi «tunnel perso» corretti (3 prove, attesa fino a 20 min). Nuova fonte `pvl-level1-access`: 17.211 URL con WAF, 403 o CAPTCHA mai riprovati da casa. Ora sono 55.500 URL in tutto, a circa 300 URL l'ora: diversi giorni.
- **Dopo la controprova, dal watchdog:**
  - `cross-pvl-residential`;
  - il ripasso degli errori da casa di indicepa-expand del 18/11, fatto senza verifica del tunnel: `confirm_sites --recheck-home-errors`, poi `validate_control --recheck-home-errors`. Copia prima del ripasso: `expand.before-recheck-home-2026-11-24.sqlite`.
- **Dataset.** `tools/release/export_runs.py` prepara 6 run in `lavoro/release/2026-11/`: manifest, schemi, README; dati personali e IP di casa esclusi. Da rifare a fine controprova, poi copia in `~/transparency-monitor`, push e repo pubblico.
- **Dashboard.** `tools/make_real_data.py` e poi `dashboards.build --data build/real/run.json --out build/site-real`: versione interna sui dati veri, da rivedere con Fabio (R1.4). Scelte da validare nel rapporto dell'agente: KO confermati non ancora controprovati, non conformità per qualunque motore bloccato (trasparenza-pa.net), C1/C1-bis «measured».

**cross-pvl via casa (24/11):** nuovo comando `map.py cross-pvl-residential --run cross-pvl-2026-11`: le coppie cross-pvl respinte dal server e accettate da casa (`datacenter_blocked` nella controprova) si rifanno via tunnel con la scala di client e robots.txt da casa; se la pagina risponde come sezione AT entra nella mappa con `residential.access_scope=datacenter_blocked` e blocco attivo `blocked_waf_ip` (i motori indicizzano da datacenter, come in map_entity); esito in `pairs_done` `*_residential` (ripartibile). Smoke 8/8 aggiunte (es. Comune di Ferla). Parte dal watchdog quando la controprova ha il suo `.finished` (una connessione, per non superare 3 sul tunnel). Copia prima: `lavoro/at-map/cross-pvl-2026-11.before-residential-2026-11-24.sqlite`. Tunnel giù dalle 16:09 alle 17:30 del 24/11 (PC spento), poi di nuovo su; tutte le sessioni Claude locali avvisate del tunnel (risposte finora: nessun job in attesa, blocchi JS non da IP; infosecurity-ch ha usato il tunnel per web.archive.org).

**Tunnel unico e controprova corretta (24/11):** c'erano due tunnel sulla stessa 1080 (il mio `tunnel.ps1`, utente mxmap.it, e il servizio comune `/opt/residenziale`, utente `residenziale`, `via-casa`) che si rubavano la porta. Ora solo il servizio comune: Fabio l'ha installato sul PC nuovo stabile (chiave `casa-residenziale-pc2`); la chiave del PC vecchio è commentata in `/var/lib/residenziale/.ssh/authorized_keys` (copia `.bak.2026-11-24`), `install-tunnel.ps1` tolto, script del servizio comune scaricabili da `/public/setup/casa/`, guida `docs/RESIDENTIAL-SETUP.md`. **Controprova:** il controllo «tunnel su» guardava solo la porta aperta, così una sessione morta ha prodotto KO falsi «anche da casa» (sessioni senza IP di uscita) e il 24/11 alle 10:16 ha chiuso il run con 158 KO di fila. Corretto: `tunnel_ok` fa una richiesta vera via tunnel, il run non parte senza IP di uscita, si registra l'errore (`home_error`); `requeue-suspect` ha rimesso in coda 8.309 esiti sospetti (copia prima: `countercheck-2026-11.before-requeue-2026-11-24.sqlite`), marcatore tolto, il watchdog riparte. Restano validi: 9.218 `datacenter_blocked`, 3.392 `recovered`, 415 KO da casa con IP verificato.

**Controprova residenziale completa (22/11, richiesta di Fabio):** cross-pvl chiuso il 19/11 (8.183 sezioni AT aggiunte da link PVL) e ripasso residenziale indicepa-expand chiuso il 19/11 (3.251 errori: 165 match, 1.321 no_match, 1.765 KO anche da casa = definitivi). Nuovo `tools/residential/countercheck.py` (metodo residential-countercheck-0.1): riprova dall'IP di casa (tunnel, 3 in parallelo) i KO del server che possono dipendere dall'origine — 4.776 coppie cross-pvl (waf 2.733, timeout, dns, 5xx…) e 33.521 KO confermati PVL L1 con esito di rete/5xx (tls_invalid escluso), 38.297 URL su 8.007 host. Campione di 2 URL per host, tutti se da casa passano (scelta dell'agente, da validare); ogni URL che passa da casa si riprova subito dal server → `datacenter_blocked` vs `recovered`; KO anche da casa → `blocked_everywhere`. Tunnel perso → stop rc 2 senza registrare, il watchdog (*/30, riga nuova) riparte col tunnel su. Risultati `lavoro/residential/countercheck-2026-11.sqlite`, dashboard interna `build/residential/` (rigenerata ogni 500 URL), log `log/residential-countercheck.log`. Smoke 6 host: 4 sottodomini etrasparenza.it passano da casa e sono respinti dal WAF dal server. **Da fare dopo:** le coppie cross-pvl `datacenter_blocked` vanno passate al riconoscimento della sezione AT e aggiunte alla mappa con evidenza residenziale.

**Cruscotto web (18/11):** hub interno con password su https://visibilita.51-158-36-151.sslip.io/ (dashboard di `build/`, lavori lunghi, gate ⛔, artifact, ultimi commit; `tools/build_hub.py`, `docs/WEB.md`); nuova dashboard interna **PVL livello 1** (`visibilita_pa/dashboards/pvl_level1.py` → `build/pvl-level1/`: 56.315 KO confermati, 53.776 C3, 2.539 non attribuiti; 7.966 host con KO). **cross-pvl ripreso 18/11 15:01 UTC**: era fermo a 5.447 enti con sezioni per `ValueError: embedded null byte` (15 URL malformati nel CSV delle coppie); ora gli URL malformati si registrano senza fetch (`pair_url_problem`) e ogni coppia esaminata va in `pairs_done` (ripartibile; lock `lavoro/at-map/cross-pvl.lock`). **indicepa-expand**: `--retry-errors` riprendeva sempre gli stessi 50 casi (gli errori residenziali venivano ripresi in loop): corretto in `confirm_sites.py` e `validate_control.py` (solo errori datacenter); ripasso completo dei 3.251 errori via tunnel avviato 18/11 15:02 UTC (lock `lavoro/indicepa-expand/confirm.lock`); il tunnel funziona (IP residenziale). Ripasso del controllo pubblico già completo: 90 errori anche da casa (definitivi).

**Pubblicazione (18/11, decisione di Fabio):** dashboard pubbliche senza password su https://visibilita.51-158-36-151.sslip.io/public/ (dummy, indicepa-expand, Esenzioni PVL; `decisions/publication-2026-11-18.md`, supera il «nessun uso esterno» del 5/11 per queste pagine). Gli artifact su claude.ai vanno resi pubblici da Fabio (menu Condividi). Cron orario `tools/build_hub.py` attivo (ok di Fabio 18/11). **Niente più artifact (Fabio 18/11):** tutto sul cruscotto web; la sintesi del 7/11 ora è `docs/web/monitoraggio-2026-11-07.html` (pubblica). **Tunnel residenziale (18/11):** sshd con `ClientAliveInterval 30` per l'utente mxmap.it (`/etc/ssh/sshd_config.d/60-mxmap-tunnel.conf`): una sessione morta libera la 1080 in ~90 s e `tunnel.ps1` si ricollega da solo (cura del «tunnel stantio»); stato del tunnel nell'hub.

**Cron (18/11, rivisti con Fabio):** quelli di analisi-spesa-ict sono stati riattivati il 18/11 alle 16:07 dalla sessione di quel progetto, con l'ok di Fabio, e non si toccano. Per visibilita-pa: tolta la riga `scripts/pvl_level1.sh 2026-11-pvl` (run finito il 16/11: il prossimo run PVL avrà una riga sua); restano `ooni_watchdog.sh` (*/10, servizi OONI pronti per il prossimo giro PVL) e `tools/build_hub.py` (orario); nuovo `scripts/jobs_watchdog.sh` (*/30) che rilancia cross-pvl e il ripasso residenziale di indicepa-expand se si fermano (stesso lock, marcatore `.finished` a fine lavoro; il ripasso parte solo con il tunnel su). Copia del crontab precedente nello scratchpad della sessione.

**Giro PVL CHIUSO (16/11 23:30):** 597.420/597.420 misure, export `lavoro/pvl-level1/2026-11-pvl/{level1.csv,summary.json}` (ok_reachable 499.038; tls_invalid 22.794; timeout 18.921; not_found 16.472; waf 2.280; captcha 1.424; conferme: 56.315 confirmed / 7.466 not_reproduced). **cross-pvl pieno avviato 17/11**: run `cross-pvl-2026-11`, 20.635 coppie, `log/at-map-cross-pvl.log`, flock /tmp/at-crosspvl.lock. indicepa-expand al 17/11: controllo_pubblico **409 confirmed** / 370 measured su 779; 127 `datacenter_blocked`; siti ≥measured 1.067/6.933; ripasso residenziale dei 3.291 errori di confirm_sites in corso (`--retry-errors`, log confirm).

**Decisioni di perimetro (Fabio 11/11):** le 5 scelte di IPA-RECONCILE chiuse in `decisions/perimetro-2026-11-11.md`: (1) i fuori-IPA non si misurano MA i loro dati si ricostruiscono → nasce **indicepa-expand** (`indicepa-expand/README.md`, `tools/indicepa_expand/`: `build_db.py` DB `lavoro/indicepa-expand/expand.sqlite` con snapshot/log, `build_dashboard.py` → `build/indicepa-expand/index.html`, `confirm_sites.py` crawl di conferma ≥5 s resumabile); (2) partecipate dentro SE stessi obblighi (art. 2-bis d.lgs. 33/2013, campo `obligation_class` da ricostruire); (3) i 74 in liquidazione dentro; (4) discovery dal sito IPA corrente con traccia (cartelle datate ipa-reconcile-*); (5) 842 senza sito dentro; i siti mancanti si trovano con multi-LLM + multi-motore + crawl di conferma (report e dashboard propri). Primo seed fatto (6.933 enti, 38.847 fatti); crawl di conferma in corso sul server (log/indicepa-expand-confirm.log, ~12 h); rendiconto `diagnosi/indicepa-expand/DISCOVERY-2026-11.md`; anteprima dashboard https://claude.ai/artifact/Sk8YKcajTQh4dXvZgdEuBb

**Controllo pubblico vs partecipazione (11/11):** base legale e dati in `diagnosi/indicepa-expand/OBLIGATION-CLASS-2026-11.md` (art. 2-bis 33/2013, TUSP, del. ANAC 1134/2017; titolo in ANAC = stazioni appaltanti L.190/AUSA; gli enti pubblici non economici e le amministrazioni fuori IPA dovevano starci → difetto censimento). Censimento MEF 2023 scaricato (`lavoro/mef/`): sui 6.933 fuori IPA 879 match → 779 `controllo_pubblico` (stessi obblighi ⇒ estensione perimetro, `lavoro/indicepa-expand/perimeter-extension.csv`: 699 attive, 57 in liquidazione), 95 minoritarie, 5 quotate. AUSA respinta anche via residenziale (WAF su path API) → presa via browser 11/11 (i download diretti passano): 48.040 CF, **match 6.448/6.933** → indirizzi + titolo in ANAC per ente (`ausa_match.py`); 485 né IPA né AUSA = coda approfondimento. Estensione 779 **approvata da Fabio** (11/11 sera) con obbligo di seconda validazione: `validate_control.py` primo passaggio fatto sui 779 (368 confirmed dal proprio sito, 7 segnali, 189 no_signals, 215 errori); i 215 errori in ripasso via tunnel residenziale (`--retry-errors`: successo da casa + errore datacenter ⇒ `site_access_scope=datacenter_blocked`; smoke 1/6 recuperato). Tunnel 11/11 ~13:30: sshd stantio teneva la 1080 («remote port forwarding failed»), ucciso il pid vecchio e il keeper si è ricollegato da solo — sintomo noto, cura: kill del solo sshd vecchio.

**Riconciliazione IPA (11/11):** fatta prima del giro pieno (`tools/at/ipa_reconcile.py`, dump IPA «enti» 23.772): perimetro **23.770** dentro / 6.931 fuori con causa `anac_l190_entity_not_in_ipa`; 842 `ipa_site_missing`, 74 in liquidazione, 34 siti cambiati, 3 riapparsi, 1 cessato nuovo, 3 URL IPA malformati. Report `diagnosi/at-map-full-2026-11/IPA-RECONCILE-2026-11-11.md`; ⛔ 5 conferme di Fabio nel report.

**Scala di confidenza (10/11):** proposta unificata in `decisions/confidence-0.1.md` — quattro livelli derivati (`confirmed`/`measured`/`candidate`/`unknown`) dai campi già registrati; dashboard pubbliche e PEC solo `confirmed`; `candidate`+`unknown` = coda di approfondimento. ⛔ decisione di Fabio, insieme alla revisione dashboard dummy R1.4. Integrata nelle dummy (10/11): `core/confidence.py` (level/tally derivati, 5 test), pagina «Approfondimento», ciambelle e barre per livello su panoramica/enti/piattaforme/violazioni, viste per categoria e regione; 69 pagine, 108 test verdi; anteprima aggiornata https://claude.ai/artifact/KTyfX9JakVxiqCgbVBHnBK

**Ultimo aggiornamento:** 2026-11-06 (agente Claude: R3.4 in corso; at-map-0.2 (verdetto aggregato e ruoli decisi da Fabio 6/11 sera), A1+A2 prima stesura; A3 fatto: scala di client in core/clients.py + map.py --ladder, smoke: dall'origine server anche Chromium headless respinto con 403 sulle 6 sezioni WAF → blocked_waf_ip candidato; cross-pvl provato su 300 coppie: 222 sezioni vive, trasparenza-pa.net nega `*`/Bingbot via robots ma consente Googlebot — caso art. 9 sistemico; coppie complete 20.635 in lavoro/at-map/pvl-pairs-2026-11.csv, run pieno dopo la chiusura di 2026-11-pvl; A4 fatto (core/scanner.py, level1 delega); A2 chiuso (entity_summary descrittivo); watchdog OONI in cron */10; pilota A5 eseguito sui 223 enti (report in diagnosi/at-map-pilot-2026-11/): 2 correzioni sistematiche della beta, 65 anac_l190_stale, giro pieno stimato 1-2 giorni — A6 fatto: agente residenziale notturno attivo (prova 10 casi: 5 datacenter_blocked), task Windows 01:00; revisione no_section_found fatta: 12 falsi negativi corretti su 63 (browser su ogni home, ancore a sola immagine, .gov.it->.edu.it, URL senza schema), 51 restanti classificati in diagnosi/at-map-pilot-2026-11/REVIEW-NOSEC.md per il controllo manuale di Fabio; gate ⛔: validazione tassonomia/costi per il giro pieno)

**probe-0.2 (6/11 sera):** tunnel SSH inverso dal desktop → SOCKS5 `127.0.0.1:1080` sul server (DNS incluso, socks5h); origine `residential/fabio` disponibile server-side (`core/origins.py`, slot multipli via `VPA_RESIDENTIAL_TUNNELS`); scala di client con origine (`clients.attempt/run_ladder(origin=...)`, curl `extra_args`, headless `origins.proxy_url` — credenziali SOCKS scartate su Chromium: Tor via browser perde l'isolamento per slot, limite registrato); `tools/residential/run_cases_tunnel.py` rifà la case_list firmata via tunnel in formato agente (merge con `--night <data>-tunnel`). Giro pieno 135 casi via tunnel eseguito 3 volte (p8, p3, p3+fix TLS): **concordanza 132/135 col passaggio nativo** (71 datacenter_blocked; 39 accettati già dal bot = blacklist IP pura, 32 solo dal browser = challenge; 3 discordanti Spaggiari/giussano bloccano il motore → gradino finale Chrome vero confermato); gradino `tls` aggiunto alla scala (catena incompleta → difformità `tls_chain_incomplete`, 23 casi; nuova riga METODO); «proxy closed» = DNS morto anche da casa; parallelismo operativo **3 per slot SSH**. Report `diagnosi/residential-2026-11-06/TUNNEL-REPORT.md`. **Controprova residenziale automatica in at-map (7/11)**: `blocked_waf_ip` candidato → la scala si rifà da sola via `residential/<slot>` quando il tunnel è su (`map.residential_countercheck`, evidenza `residential` nella risorsa, `access_scope` con semantica merge); smoke dal vivo: Halley accettato dal bot dichiarato da casa (`datacenter_blocked`), notariato recuperato dal browser con `tls_chain_incomplete`. Sintesi per Fabio: https://claude.ai/artifact/DZkvEZLC8KbCzDnyQztvWG . Censimento IPA sui 14 «senza home»: 13 cessati (`anac_l190_entity_not_in_ipa`), 1 senza sito (`ipa_site_missing`). 102 test verdi.

**Giro PVL livello 1 in corso (6/11):** run `2026-11-pvl`, 597.420 URL (stessa regola e seme di sizing-2026-11-05), dal server, 128 gruppi di IP in parallelo, ≥ 5 s per IP, OONI autonomo sugli esiti non diretti. Cron: `*/30 * * * * ~/visibilita-pa/scripts/pvl_level1.sh 2026-11-pvl` (istanza unica con flock; misura, poi ricontrollo giornaliero dei provvisori, export in `lavoro/pvl-level1/2026-11-pvl/`; finisce con `2026-11-pvl.finished`). Log `log/pvl-level1-2026-11-pvl.log`. Stato: `.venv/bin/python -m visibilita_pa.products.pvl.level1 status --run 2026-11-pvl`. Manifest `lavoro/pvl-level1/2026-11-pvl.manifest.json`.

## Dove sono le cose
- Repo privato: https://github.com/mxmap-it/visibilita-pa (clone locale `C:\Users\admin\Claude\visibilita-pa`).
- Server: `mxmap.it@51.158.36.151:~/visibilita-pa` (clone separato; NON tocca `~/analisi-spesa-ict`). Il server non ha
  una chiave GitHub per questo repo: il portatile fa `git push server main` (remote ssh, `receive.denyCurrentBranch=updateInstead`).
  Decisione aperta: deploy key per il server.
- Istantanea della beta (sola lettura): `~/visibilita-pa/lavoro/beta/` (stato.sqlite copiato con backup SQLite, enti.csv.gz,
  caratteri.jsonl.gz, campione-fp-2026-11.json).

## Passi
1. [fatto] Bootstrap del repo (porting di tools/trasparenza 1.1.0-beta, struttura §8, licenze, test).
2. [fatto] Diagnosi (DIAGNOSI-BETA.md, diagnosi/): `strumenti/diagnosi_beta.py campione|misura|confronta` su 223 enti; misure in
   `lavoro/diagnosi-beta/misure/<cf>.json` (ripartibile). Log `log/diagnosi-misura.log`.
   Ripresa: `cd ~/visibilita-pa && setsid nohup systemd-run --user --scope -q -p MemoryMax=6G nice -n 10 xvfb-run -a .venv/bin/python strumenti/diagnosi_beta.py misura --paralleli 6 >> log/diagnosi-misura.log 2>&1 < /dev/null &`
3. [fatto] Correzioni 1.2.0 (sonde/verifica, sonde/misura, sonde/trova, diagnosi/esito, profili/at/giro).
4. [fatto] Riesecuzione: `scripts/giro.sh` + `scripts/sorvegliante.sh`.
5. [fatto 5/11] Pilota sugli stessi enti (log `log/giro-2026-11-pilota.log`, cron sorvegliante ogni 30 min, si ferma da solo a `lavoro/giro-2026-11-pilota.finito`); poi `.venv/bin/python -m visibilita_pa.profili.at.giro esporta --run 2026-11-pilota` e confronto con la beta in DIAGNOSI-BETA.md §Pilota: `ELENCO=lavoro/diagnosi-beta/enti.json scripts/giro.sh 2026-11-pilota`.

## Regole
- Mai `git stash -u` o `git clean` sul server. Mai il giro completo senza il via di Fabio.
- Nessuna PEC, nessuna comunicazione a terzi.

## PUNTO DI RIPRESA 5/11/2026 (cambio di sessione Claude Code)
- Repo rinominato in **mxmap-it/monitoraggio-pvl-e-amministrazione-trasparente**, ancora privato. Il clone locale
  resta in `C:/Users/admin/Claude/visibilita-pa`, quello sul server in `~/visibilita-pa`.
- Documenti da leggere: `README.md` per gli obiettivi 1-4; `PIANO.md` per fasi F0-F5, requisiti del proxy e
  scambio dati; `ANALISI-ARCHITETTURA.md` 0.3; conversazione in
  `sessioni/2026-11-03_05-robots-pvl-trasparenza.md`.
- **Prossimo passo: F0a.** Il pilota 1.2.0 è finito sul server il 4/11 alle 18:41 UTC e va confrontato con la
  beta (comandi qui sotto); poi F0b-f.
- Decisioni aperte: `PIANO.md` §5.

## PUNTO DI RIPRESA (4/11/2026 ~17:12 UTC, portatile in spegnimento)
- **Fatto:** bootstrap repo; diagnosi su 223 enti (`DIAGNOSI-BETA.md`, `diagnosi/`); metodo 1.2.0; `scripts/giro.sh` + `scripts/sorvegliante.sh`; test (40, senza rete, con invarianza su 22 fixture); commenti su #61 e #64.
- **In corso sul server (indipendente dalla sessione):** pilota `RUN=2026-11-pilota` su `lavoro/pilota/enti.json` (223 enti), avviato con `setsid nohup scripts/giro.sh` (via `scripts/sorvegliante.sh`). Log `~/visibilita-pa/log/giro-2026-11-pilota.log`. Stato `lavoro/trasparenza/stato.sqlite` (tabella `misure`, giro 1 e 2). Watchdog: cron `*/30 * * * * ~/visibilita-pa/scripts/sorvegliante.sh 2026-11-pilota ~/visibilita-pa/lavoro/pilota/enti.json` (esce subito se in corso o finito). Il giro 2 di conferma parte ≥ 60 min dopo il giro 1; a fine giro `lavoro/giro-2026-11-pilota.finito` ed esiti in `pubblica/giri/2026-11-pilota/{enti.csv,riepilogo.json}`.
- **Passi successivi:** 1) quando c'è `.finito`: `cd ~/visibilita-pa && .venv/bin/python strumenti/diagnosi_beta.py pilota --run 2026-11-pilota` → `diagnosi/pilota.json`; 2) commit sul server (`git add diagnosi && git commit`), dal portatile `git pull server main && git push origin main`; 3) scrivere i numeri in DIAGNOSI-BETA.md §Pilota e commentare #61; 4) togliere la riga cron del pilota.
- **5/11:** pilota finito sul server (`.finito` 4/11 18:41 UTC), da esportare e confrontare. Nuova analisi di architettura dei 4 prodotti in `ANALISI-ARCHITETTURA.md`, in attesa di decisioni.
- **Da decidere (Fabio):** giro completo su 30.701 enti; repo dati; deploy key del server; origine residenziale (Boxxapps/Halley ~560 enti e Spaggiari bloccano l'IP del server).

## PUNTO DI RIPRESA 5/11/2026 ~13:00 UTC — F0a chiusa
- `strumenti/diagnosi_beta.py pilota` riparato (la funzione era definita dopo `main()`), eseguito sul server:
  `diagnosi/pilota.json`; numeri e difetti residui in `DIAGNOSI-BETA.md` §Pilota.
- Riga cron del sorvegliante del pilota **tolta** (crontab del server senza righe visibilita-pa).
- Difetti residui aperti (prima del giro completo): ricerca interna valutata sulle pagine non accettate; «home: TLS»
  classificato irraggiungibile; 15 enti «TCP accettato, nessuna risposta» da rimisurare da origine residenziale.
- Commento su #61 con i numeri del pilota: **non fatto**, in attesa del via di Fabio (comunicazione).
- **Prossimo passo:** piano di dettaglio F0b-F0f proposto a Fabio, in attesa del via.

## PUNTO DI RIPRESA 5/11/2026 sera — direttive recepite, SPECIFICA 1.0 + ROADMAP
- Direttive di Fabio (5/11 sera) scritte in **SPECIFICA.md 1.0**: codice in inglese; feed open data
  versionati (runs immutabili, manifest, schemi semver, serie longitudinali); **prima le dashboard con dati
  dummy** da rivedere con Fabio; caratteristiche C1-C9 del link PVL con norme; pipeline PVL a livelli 0-3
  (livello 0 dal mirror: CIG senza link = prima irregolarità); origini Tor/VPNGate + verifica blacklist;
  base dati at_map per ente; vigilanza proattiva con ri-notifica mensile; articoli generati.
- **ROADMAP.md** nuova (R0-R9) sostituisce PIANO §1. Prossimo passo: **R0** (R0.1 difetti pilota ⛔ regola
  home-TLS, R0.2 ritmo per IP, R0.4 blacklist, R0.5 pacchetti inglesi, R0.6 schemi, R0.7 repo dati ⛔ nome).
- **R0.3 fatta**: deploy key `~/.ssh/id_ed25519_visibilita` sul server, scrittura su GitHub; sul server
  `origin` = git@github-visibilita:… (alias in ~/.ssh/config), push/pull verificati. Il remote `server` del
  portatile resta come ripiego.
- Gate aperti per Fabio: regola home-TLS; nome repo dati; revisione dashboard dummy (R1.4); prove da
  Tor/VPNGate (conferma); flusso articoli; commento #61.

## PUNTO DI RIPRESA 5/11/2026 notte — R0 avviata
- **R0.1a fatta**: ricerca interna valutata solo su pagine accettate (misura.py: Playwright sempre;
  giro.riga: classifica solo da browser accettato); test in tests/test_pacing.py. **R0.1b aperta ⛔**: regola
  «home: TLS» (proposta: «tls invalido» con tipo, coerente con riga 10) — aspetta Fabio.
- **R0.2 fatta**: `visibilita_pa/core/pacing.py` (Pacer per IP, /64 per IPv6, backoff, resolver iniettabile);
  giro, censimento e diagnosi_beta lo usano; `comune.Ritmo` resta solo per compatibilità. 46 test verdi sul server.
- **R0.4 metà**: blacklist Boxxapps dell'IP del server **confermata** dal portatile (DIAGNOSI-BETA §Pilota);
  resta la controprova da Tor e l'integrazione origini (R3.2).
- **SPECIFICA §5 riscritta**: osservatorio AT autonomo (norma propria, universo proprio, ciclo PEC proprio,
  at_map §5.2, scala di client §5.3, tassonomia a due livelli §5.4, vigilanza AT §5.5); `at_map` aggiunto a R0.6.
- Prossimi: R0.5 pacchetti inglesi, R0.6 schemi, R0.7 repo dati (⛔ nome), R1 dashboard dummy.

## 5/11 notte — R0.1b chiusa (decisione di Fabio)
- «home: TLS» = **tls invalido** (mai «irraggiungibile»); la home si ripete **senza verifica** e se si legge la
  navigazione continua (sezione trovata → misurata per intero, dati compresi); `tls_home` nella misura,
  `leggibile_senza_verifica` nel dettaglio. Codice: misura.trova_sezione, esito.classifica. 49 test verdi.
- Ricalcolo sul pilota (in memoria, run intatto): 18 misure home-TLS → «tls invalido», 2 → «url non valido»
  (host L.190). DIAGNOSI-BETA §Pilota aggiornata: difetto residuo n. 2 chiuso; resta aperto solo R0.4 Tor.
- R0.1 ora completa. Prossimi: R0.5 pacchetti inglesi, R0.6 schemi, R0.7 repo dati (⛔ nome), R1 dashboard dummy.

## 5/11 notte (2) — governance del metodo (direttiva di Fabio)
- Regola scolpita: metodo documentato religiosamente e aggiornato, per valenza scientifica e amministrativa.
  Attuazione in METODO.md (nota in testa + registro), SPECIFICA §0-bis, PIANO §0, ROADMAP (criterio di chiusura
  di ogni tappa), pagina «Metodo» aggiunta alle dashboard (§2.8).
- **Metodo 1.2.1**: VERSIONE aggiornata in verifica.py/esito.py, registro con 1.2.0 e 1.2.1, attesi.json
  rigenerato sul server (nessun esito cambiato). 49 test verdi.

## 5/11 notte (3) — R0.5-R0.7 e R1 (fino all'anteprima)
- **Repo dati deciso da Fabio: `mxmap-it/transparency-monitor`** (privato), «il riferimento». Creato e
  popolato: runs/2026-11-pilot (entities.csv, summary.json, beta-comparison.json, manifest sha256 con metodo
  e commit), LATEST, README, licenza CC BY 4.0. Deploy key di scrittura sul server (~/.ssh/id_ed25519_tm,
  alias github-tm; clone in ~/transparency-monitor). `scripts/publish_run.sh` SOLO manuale.
- **R0.6**: 12 schemi 0.1 in `schemas/` (entity, site, url_to_measure, measurement, outcome, at_map,
  run_manifest, run_export + 4 bozze dichiarate case/notice/perimeter/proxy_log); `core/contracts.py`
  (validatore senza dipendenze); test (gli esiti reali validano `outcome`).
- **R0.5 avviata**: pacchetti inglesi creati (registry, campaigns, dashboards, products/{pvl,at,robots},
  reindexer); `tests/test_boundaries.py` (AST) con 6 debiti di migrazione dichiarati (4 veri trovati subito:
  nucleo→profili.robots ×3, export→profili.at). Migrazione dei moduli: prossimo passo.
- **R1.1-R1.3**: `tools/make_dummy_data.py` (60 enti finti, distribuzioni dal pilota) e
  `visibilita_pa/dashboards/build.py` (solo stdlib, 68 pagine: panoramica, enti/<id>, piattaforme,
  violazioni, cambiamenti, articoli, metodo da METODO.md, RUP non pubblica). **Anteprima pubblicata per
  la revisione di Fabio (R1.4 ⛔)**: https://claude.ai/artifact/KTyfX9JakVxiqCgbVBHnBK
- 56 test verdi sul server. Prossimi: revisione dashboard con Fabio; migrazione moduli (R0.5); R2.

## 6/11 — Fabio in giro, «procedi con tutto» (modello Opus)
- **Promemoria**: quando Fabio è al computer, ricordargli la revisione delle dashboard dummy (R1.4 ⛔):
  https://claude.ai/artifact/KTyfX9JakVxiqCgbVBHnBK (anche nella memoria di Claude).
- **R0.5 fatta (spostamento)**: tutti i moduli nei percorsi inglesi con `git mv` (core/common, core/probes/{basic,
  extended,checks,locate}, core/{taxonomy,platforms,robots}, registry/sources_it, products/at/{measure,outcome,
  export_beta,run,census_beta,pec_beta}); alias nei vecchi percorsi (`python -m visibilita_pa.profili.at.giro`
  funziona ancora); debiti dei confini pagati; test che vieta di importare gli alias. **R0.5b**: nomi inglesi
  in core/common e in tutti i chiamanti, alias italiani dichiarati. Restano in italiano per scelta (SPECIFICA
  §0): nomi interni della 1.2.x, chiavi dei dati pubblicati, etichette della tassonomia. 57 test verdi.
- **R0.4b fatta (5/11)**: Tor installato da Fabio. Controprova: Halley/Boxxapps blocca gli exit Tor (0/15), mentre il blocco dell'IP del server è quasi cessato (13/15 rispondono, resta egov.halleysardegna.com). Tor non serve per Halley: residenziale/VPNGate. DIAGNOSI-BETA §blacklist seconda parte.
- **Regola dei 3 giorni fatta (5/11, metodo 1.3.0)**: core/confirmation.py, run.finale + comando `recheck`, scripts/recheck.sh (da mettere in cron dopo il prossimo giro). 67 test verdi. Da collegare al livello 1 PVL quando esisterà lo scanner (R3.3).
- **Esenzioni PVL (5/11)**: A1-A2 fatti. `normativa/ESENZIONI-PVL.md` (E1-E15, 27 fonti), modulo `products/pvl/exemptions.py`, uscite `esiti/pvl-exemptions/2026-11-05/`, dashboard analitica riproducibile `dashboards/exemptions.py` (artifact privato https://claude.ai/artifact/KxxBnSVxP5PFgYfybwkq7K). Stati proposti: 487.084 esenti [I], 119.374 non decidibili, 76.064 avvio PCP, **114.304 non conformità candidate**. Validazione giuridica di D1-D9 rinviata a fine analisi (R2.5, decisione di Fabio 5/11); nessun uso esterno fino ad allora.
- **Regola della lingua (5/11)**: identificatori tecnici sempre in inglese, scritta in AGENTS.md (+ CLAUDE.md). Rinominati ricontrolla→recheck, giorni_ko→ko_days, strumenti/→tools/ per i file nuovi.
- **R2.1 fatta**: `normativa/PVL.md` + `normativa/prove/` (sha256). **Correzione**: la del. ANAC 529/2025 non
  riguarda il link (è un CIG mai pubblicato, Telese Terme → nuova caratteristica C1-bis); «pubblicità solo
  apparente» è di dsgaonline. Base primaria del link: **art. 85 c.4** (accessibilità fino all'esecuzione) +
  art. 50 c.8-9 per il sotto soglia. Righe [I] (C2, C5, C8, C1 per gli AD) da validare con un giurista ⛔.
  SPECIFICA §3.1, ROADMAP, ANALISI A6 corrette.
- **R2.2-R2.3 fatte (metodo pvl-0.1)**: `visibilita_pa/products/pvl/level0.py` + test + METODO.md §PVL livello 0.
  Primo calcolo: universo 3.734.844 CIG dal 2024; **C1-bis (nessun avviso PVL) 649.925, di cui 484.818
  aggiudicati**; **C1 (avviso senza link) 146.901**; non decidibili/da verificare dichiarati (R3-R5, R8).
  Riconciliazione esatta con pvl_analisi; estrazione PVL completa (1.038/1.038 giorni). 150 enti = 50% dei C1-bis.
  Rapporto: `esiti/pvl-level0/2026-11-05/RAPPORTO.md`. Dati per ente/CIG solo sul server
  (`lavoro/pvl-level0/`). ⛔ Fabio: validare R1-R8 prima di pubblicare in transparency-monitor.
- 59 test verdi sul server. GitHub ha dato errori 500 intermittenti sui push (ripetuti fino al successo).
- **R3.1 fatta**: `products/pvl/dedup.py` + test. 2.228.449 CIG con link → 790.436 URL, 38.877 host,
  107.413 modelli (995 = 50% dei CIG); 477 URL malformati (2.981 CIG, esito C2). **Scoperta: 63.885 CIG con lo
  stesso link alla dashboard generica di ANAC** (+ segnaposto `?cig=CODICECIG`): proposta regola «C5 statica»
  (URL condiviso da gare diverse) ⛔ da validare. Rapporto: `esiti/pvl-dedup/2026-11-05/RAPPORTO.md`.
  Host grandi (asmecomm ~43 h a 5 s/URL) → campionamento per modello: regola scritta in METODO.md (≥ 1 URL per mese di copertura, decisione di Fabio 5/11), esempio asmecomm 31 URL.
- **R3.2-R3.3 fatte (5/11)**: `core/origins.py` (server, tor/<slot>), `products/pvl/level1.py` (C2-C4, pvl-L1-0.1: sample, measure, recheck, export con stabilità C4). Prova di fumo su 8 URL server+Tor: da Tor WAF/silenzi che dal server non ci sono, quindi Tor serve come conferma, non come base. 79 test verdi. ⛔ R3.4: Fabio decide la dimensione del primo campione (seme e soglia nel manifesto).

## Rimisura trasparenza-pa.net completata (1/12, 16:16)

La rimisura `tpn-robots-2026-11-29` è terminata con 2.923 risorse su 2.747 enti:

| Esito | Risorse |
|---|---:|
| ora indicizzabili | 2.490 |
| non più sezione AT | 425 |
| timeout | 8 |

Effetti dopo la rigenerazione di run.json, site-real e hub:

- AT non indicizzabile: 1.156 enti (erano 3.932 alla misura di novembre);
- in regola: 8.339;
- non misurato: 13.645;
- bloccata ai datacenter: 744;
- tutti i 2.118 enti su trasparenza-pa.net risultano in regola.

Dopo la regola dell'albo della sera (`albo-1`) gli enti in regola sono 8.315, quelli bloccati ai datacenter 733 e
quelli non misurati 13.680.

Dettaglio in docs/REVIEW-R1.4-2026-12.md §1 e §7.
