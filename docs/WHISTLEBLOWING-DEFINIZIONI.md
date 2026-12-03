# Whistleblowing: definizioni importate da Whistleblowing Monitor Italia (3/12/2026)

- **Decisione di Fabio (3/12).** Portare il progetto Whistleblowing Monitor Italia dentro transparency-monitor:
  analizzarlo, importarne le **definizioni**, e rifare l'implementazione da zero sul nostro imbuto di scoperta, sul
  ritmo comune delle richieste (Pacer), sulle prove e sul modello di stato (`docs/PERCORSI-PROBATORI.md`). Il
  progetto separato e i suoi dati si cancellano **alla fine**, dopo l'import. La priorità resta chiudere AT e PVL:
  questo blocco è una fase futura.
- **Fonte letta in sola lettura** (utente `wbmonitor`): `/home/wbmonitor/whistleblowing-monitor-italia`, 57 commit
  dal 12/6 al 16/6/2026, ultimo `0480167` «Rubric v1.3: tighten tema + canale (calibrated on Claude gold)». File
  principali: `PROJECT_DOCUMENT.md` (v1.0 del 12/6), `src/web/templates/documentazione.html` (metodologia pubblica,
  sintesi v1.2), `src/wb_content.py` (rubrica v1.3), `src/fingerprint.py`, `src/rpct.py`, `src/ingest_rpct.py`,
  `src/ingest_wbpa.py`, `src/policy.py`, `tools/retry_due.py`, `runners/claude/wb_discover.py` e `wb_validate.py`;
  base dati `data/db/wbmonitor.db` (83 MB, ultimo giro completo `scan_run` 20, 15-16/6/2026).
- **Archivio.** Fabio ha deciso di portare il progetto in questa piattaforma e di cancellarlo **alla fine**, dopo
  l'import delle definizioni (ROADMAP, R11). Il progetto è archiviato in `lavoro/archive/wbmonitor-2026-12-03/`
  (fuori da git), con `SHA256SUMS`:

  | file | contenuto | sha256 |
  |---|---|---|
  | `repo.bundle` | tutta la storia git (57 commit) | `33a20216c667621fed6f324a941b71afc185cd9c7ed2e72525ebaf976b7852c6` |
  | `uncommitted.diff` | modifiche non committate (solo il bit di esecuzione di `tools/retry_cron.sh`) | `0c4a001e89b45dc0a299942b6246ab9aefb573440d6209156783c07877e12ac6` |
  | `wbmonitor.db` | copia coerente della base dati (enti, giri, esiti, registro WhistleblowingPA, validazioni, ritentativi, RPCT) | `cf411fe0301b049899ebcfca8148776de93692ca8d5c6b0952047a685c03e784` |
  | `data-db-exports-gold-rpct.tar.gz` | export, cartella gold, `rpct_anac.json` | `f2d37aec3ed176bbd3ee86304fe308abb9b8e56929e857907604e32e40e6b932` |
  | `policies.tar` | PDF delle policy scaricati (4,1 GB) | `985d4c72f9cfb8c6b2d00ac50d2591298e4028186e7b3dd8a68d010a8c041be4` |

  I 15 GB di log di debug non sono conservati. I numeri di questo documento vengono da `wbmonitor.db` dell'archivio,
  letto in sola lettura.
- **Stato di questo documento.** Definizioni, non sviluppo. Nessuna misura parte da qui. Le norme non sono ancora in
  `normativa/`: ogni riferimento normativo sotto è **[R] da verificare** sulla fonte primaria (con
  `tools/norms/archive_norm.py`) prima di diventare una regola.
- **Legenda delle scelte.** **Tenere**: entra così com'è. **Ridefinire**: entra cambiato, con il perché.
  **Lasciare**: non entra.

---

## 1. Obiettivi

| obiettivo del progetto WB (PROJECT_DOCUMENT §2.2) | scelta | note |
|---|---|---|
| 1. censimento universale delle PA di IndicePA (~23.000) | **tenere** | stesso perimetro del Monitor (IndicePA con articolazioni aggregate, `office-aggregation-0.4`) |
| 2. accessibilità del canale digitale: raggiungibile da internet, senza autenticazione interna, anonimato, SPID/CIE | **ridefinire** | diventa l'asse «accessibilità d'uso» (§9), con stati e prove; l'anonimato si legge dall'interfaccia, non si prova inviando |
| 3. software della piattaforma | **tenere** | censimento con versione (§4) |
| 4. contatti RPCT pubblicati | **ridefinire** | si registra la presenza del RPCT e di un recapito funzionale; i nomi di persona si trattano come in D12(ii) |
| 5. canali non digitali (email, telefono) | **ridefinire** | censimento dei canali (§5): piattaforma, email/PEC, telefono, orale/incontro, canale esterno ANAC |
| 6. policy di whistleblowing visibile e PDF archiviato | **ridefinire** | la policy diventa una prova (WARC con sha256), letta dalla rubrica e dal passaggio LLM |
| 7. monitoraggio longitudinale mensile | **ridefinire** | nel ciclo continuo, con istantanee versionate (PERCORSI-PROBATORI §8) |
| 8. open data CSV, XLSX, JSON | **ridefinire** | stesso canale degli altri prodotti (`data/runs`, manifest sha256, CC BY 4.0) |
| Fase 2: società quotate (CONSOB, MOG 231, OdV) | **lasciare** per ora | fuori dal perimetro di transparency-monitor; da rivalutare solo con una decisione di Fabio |
| dashboard FastAPI + Bootstrap Italia, uvicorn su 443 senza reverse proxy, certbot | **lasciare** | il sito è statico, servito da Caddy (docs/WEB.md) |

## 2. KPI

| KPI WB | definizione originale | scelta | KPI nel nostro quadro |
|---|---|---|---|
| K1 copertura canale digitale | % PA con canale digitale attivo e raggiungibile | ridefinire | enti con canale `confirmed` (tema + canale reale, due misure concordi) sul perimetro misurabile |
| K2 accessibilità pubblica | % canale accessibile senza autenticazione interna | ridefinire | enti con canale aperto a segnalanti esterni, stato `confirmed` |
| K3 supporto anonimato | % canale con segnalazione anonima | tenere | dichiarato dall'interfaccia o dalla policy; mai provato con un invio |
| K4 autenticazione forte | % con SPID/CIE obbligatori | tenere | come indicatore di ostacolo; la natura giuridica è da decidere |
| K5 software | distribuzione dei software | tenere | con versione e confidenza |
| K6 contatto RPCT | % con email/telefono del RPCT | ridefinire | presenza del RPCT e di un recapito funzionale |
| K7 canale email/telefono | % con email o telefono | ridefinire | censimento dei canali (§5) |
| K8 policy visibile | % con policy accessibile | tenere | |
| K9 policy archiviate | numero di PDF | ridefinire | conteggio di prove archiviate (sha256), non un KPI |
| T1-T4 attivazioni, disattivazioni, cambi di software, cambi di policy | differenza mensile | ridefinire | eventi del rilievo (apertura, chiusura, `reclassified`) e KPI longitudinali comuni (PERCORSI-PROBATORI §8.2) |
| «bucket netto» (sito indicato → DNS → connessione → HTTP 200) | denominatore delle percentuali | tenere | è la nostra copertura; gli stati di rete seguono la regola dei 3 giorni e la controprova |
| profondità in clic dalla home | 1 ottimale · 2 difendibile · 3 borderline · 4+ contestabile | tenere come **indicatore** | §6; non è una violazione senza una decisione |

Breakdown per regione, categoria e fascia: **tenere**, con la provincia e la piattaforma in più.

## 3. Rubrica del contenuto v1.3 (`src/wb_content.py`)

La rubrica decide se una pagina è davvero la sezione whistleblowing. Tre esiti:
- `confermata`: tema **e** canale reale;
- `informativa`: tema e almeno 2 segnali di rafforzamento, nessun canale;
- `falso_positivo`: altrimenti.

| # | elemento | tipo | criterio esatto (v1.3) | scelta |
|---|---|---|---|---|
| 1 | `has_tema` | CORE | il tema è il soggetto della pagina: regex `whistleblow | segnalazione (di) illeciti | segnalazione degli illeciti | tutela del segnalante | d.lgs. 24/2023 | decreto legislativo 24/2023` nel `<title>` o in un `h1-h3`, oppure almeno 2 occorrenze nel testo (v1.3: un solo link di menu o di piè di pagina non basta) | **tenere** |
| 2 | `has_canale` | CORE | link o iframe verso un dominio di piattaforma nota (`whistleblowing.it`, `globaleaks`, `segnalazioni.net`, `whistleblowersoftware.com`, `iusignal`, `integrityline`, `trusty.report`, `whistlelink`, `legality.it`, `transparency.it`); oppure `mailto:` con parte locale dedicata (`whistleblow`, `segnalazion`, `anticorruzione`, `rpct`, `odv`, `illecit`); oppure un `<form>` con il tema nel suo testo. v1.3: un mailto o un modulo generico non contano | **tenere**, con la lista di domini come tabella versionata |
| 3 | `has_canale_aperto` | supporto | piattaforma nota, oppure la pagina nomina segnalanti esterni (`collaborator`, `fornitor`, `consulent`, `lavoratori autonomi`, `tirocinant`, `volontari`, `liberi professionisti`, `soggetti terzi`, `anche … esterni`, `chiunque`, `stagista`, `ex dipendenti`, `candidat`, `appaltator`, `subappaltator`) senza segni di riserva interna (`riservato ai dipendenti`, `solo dipendenti`, `credenziali aziendali`, `area riservata`, `accesso riservato`, `intranet`). v1.2: sostituisce il «canale esterno ANAC» | **ridefinire**: è l'accessibilità d'uso (§9), con prova dall'apertura del canale, non solo dal testo |
| 4 | `has_rpct` | CORE nel testo pubblico; nel codice entra solo nel punteggio | `rpct`, `responsabile (della) prevenzione (della) corruzione`, `responsabile anticorruzione` | **ridefinire**: nella metodologia pubblica è CORE, nel codice non decide l'esito. Va scelto uno dei due |
| 5 | `has_tutele` | supporto | `riservatezza`, `ritorsion`, `tutela dell'identità`, `protezione dell'identità`, `confidenzial` | tenere |
| 6 | `has_presupposti` | supporto | `illeciti`, `violazion`, `irregolarit`, `condotte illecite`, `abusi` | tenere |
| 7 | `has_distinzione` | supporto | `segnalazione ordinaria`, `differenza tra`, `non costituisce una segnalazione`, `reclamo/i` (richiamo alla del. ANAC 311/2023 [R]) | tenere |
| 8 | `has_anonimato` | supporto | `anonim` | tenere |
| 9 | `has_procedura` | supporto | procedura descritta in pagina (`gestione delle segnalazioni`, `procedura per la segnalazione`, `come segnalare`, `iter della segnalazione`, `fasi della segnalazione`) o PDF con `procedura | regolamento | disciplina | policy | istruzion | linee guida` nel testo o nel nome | tenere |
| 10 | `has_privacy` | supporto | `informativa privacy`, `informativa sul trattamento`, `trattamento dei dati`, `protezione dei dati personali`, `GDPR`, `Reg. UE 2016/679`, `privacy policy` | tenere |
| 11 | `has_legge` | supporto | `d.lgs. 24/2023`, `decreto legislativo 24`, `art. 54-bis`, `l. 190/2012`, `legge 190`, `riferimenti normativi`, `direttiva (UE) 2019/1937` | tenere |

- **Punteggio** = numero di elementi presenti (0-11); i segnali negativi della metodologia pubblica («segnalazione
  disservizi», pagina contatti generica, solo un PDF) **non sono nel codice**: vanno scritti come regole.
- **Difetto trovato.** `_ANAC` (canale esterno ANAC) è definito ma non entra nei flag: la docstring cita ancora la
  v1.0. Nel nostro quadro il canale esterno ANAC mostrato o no è un elemento del censimento dei canali (§5), non della
  rubrica.
- **Scelta complessiva: ridefinire.** La rubrica diventa il livello deterministico di validazione della pagina
  d'arrivo (come la validazione AT dell'imbuto), versione `wb-content-0.1` = v1.3 più i segnali negativi, con
  fixture dagli errori noti; il residuo va al passaggio LLM con citazioni (PERCORSI-PROBATORI §5.3).

## 4. Censimento del software

Tabella del progetto (PROJECT_DOCUMENT §12) e rilevatori di `src/fingerprint.py`:

| software | segnali | confidenza (formula del codice) | scelta |
|---|---|---|---|
| GlobaLeaks | intestazione `X-GlobaLeaks`, URL con `/#/`, «globaleaks» nell'HTML, `ng-app`, classi `gl-`; **versione** da `GET /api/public` (`node.version`) o dal meta | 0,3 + 0,15 × segnali | **tenere**; `/api/public` è una richiesta in più per host, al ritmo del Pacer |
| Legality Whistleblowing | dominio `*.legality.it`, `*.legalitywhistleblowing.it`, titolo o piè di pagina | 0,4 + 0,2 × segnali | tenere |
| WhistleblowerSoftware.com | dominio, iframe | 0,5 + 0,2 × segnali | tenere |
| Segnalazioni.net | dominio, titolo | 0,5 + 0,2 × segnali | tenere |
| ISWEB | pattern nel piè di pagina o nei meta | 0,35 + 0,2 × segnali | tenere |
| Comunica WB | pattern specifici | 0,4 + 0,2 × segnali | tenere |
| Custom/Interno | modulo HTML senza firme note | 0,3 fissa | ridefinire: `custom_form`, con la prova del modulo |
| WhistleblowingPA | canale su `*.whistleblowing.it` (piattaforma basata su GlobaLeaks), definito dal registro | — | **tenere** come etichetta di gestore, distinta dal software |

- Nuove voci da verificare: `iusignal`, `integrityline`, `trusty.report`, `whistlelink`, `transparency.it` sono già
  nella lista dei domini della rubrica ma non hanno un rilevatore.
- **Ridefinire la confidenza**: una formula additiva non è una probabilità. Nel nostro quadro il software è un
  attributo con il segnale che lo prova (header, API, dominio), non un punteggio.

## 5. Canali e RPCT

| canale | come si riconosce | scelta |
|---|---|---|
| piattaforma digitale | link/iframe a piattaforma nota, modulo con il tema | tenere |
| email / PEC dedicata | `mailto:` con parte locale dedicata (rubrica, elemento 2) | tenere |
| telefono | `src/rpct.py` estrae numeri dalla pagina | ridefinire: solo se presentato come canale di segnalazione |
| orale / incontro diretto | non coperto | **nuovo**: testo della pagina o della policy (passaggio LLM) |
| canale esterno ANAC mostrato | `_ANAC` definito e non usato | **nuovo**: link a `anticorruzione.it` o menzione del canale esterno |

RPCT (`src/rpct.py`, `src/ingest_rpct.py`): contatti dalla pagina e dal dataset ANAC dei RPCT
(`data/rpct_anac.json`, 8.061 righe con nome, cognome, link all'atto di nomina, data, CF dell'ente), riconciliati per
codice fiscale. **Ridefinire**: si usa il dataset ANAC per sapere se il RPCT è nominato e dove è pubblicato l'atto;
nome e cognome sono dati personali di fonte pubblica: pubblicarli o no lo decide Fabio (come D12(ii) per l'accesso
civico).

## 6. Profondità in clic e base giuridica

Soglie del progetto WB (`documentazione.html` §2), dichiarate «pratiche», perché la norma non fissa un numero:

| clic dalla home | valutazione |
|---|---|
| 1 | ottimale |
| 2 | normalmente difendibile, se il percorso è intuitivo (home → AT → Whistleblowing) |
| 3 | potenzialmente conforme solo con percorso standard (home → AT → Altri contenuti → Prevenzione della corruzione) |
| 4+ o link occulto | fortemente contestabile (sepolto in PDF, piè di pagina generico, solo ricerca interna, diciture ambigue) |

Basi citate dal progetto, tutte **[R] da verificare** sulla fonte primaria:
- d.lgs. 24/2023, art. 5 c.1 lett. e): informazioni chiare su canale, procedure e presupposti, pubblicate «anche in
  una sezione dedicata» del sito;
- delibera ANAC 311/2023 (linee guida): distinzione fra segnalazione ordinaria e whistleblowing;
- Linee guida ANAC 1/2025 (canali interni): «la più ampia e capillare diffusione», sezione dedicata «facilmente
  raggiungibile».

**Scelta: tenere come indicatore**, misurato dalla ricetta dell'imbuto (percorso dei clic registrato per livello).
Nel progetto WB la profondità è stata misurata solo per 756 enti (713 a 1 clic, 43 a 2 clic) nel giro 20. Che la
profondità diventi una non conformità è una decisione di Fabio, dopo la verifica delle norme.

## 7. Policy e documenti

`src/policy.py` scarica i PDF della policy dalla pagina WB (5.487 cartelle in `data/policies/`); lo schema prevedeva
sha256 del PDF per vedere i cambi. **Ridefinire**: ogni documento è un record WARC con sha256 e ora, legato al
tentativo; il contenuto si valuta con la rubrica e con il passaggio LLM (§10). Il download non è archiviazione
probatoria finché non ha prova d'ora e custodia (PERCORSI-PROBATORI §5.5).

## 8. Validazione con modello «gold»

- **Che cosa faceva.** `runners/claude/wb_discover.py` e `wb_validate.py` chiamavano `claude -p` (Claude Code sul
  server, senza API) per etichettare la pagina WB e gli elementi della rubrica; il verdetto era «autorevole» e serviva
  a correggere le euristiche Python (134 validazioni in `wb_validation`). La v1.3 è tarata su quelle etichette.
- **Scelta: ridefinire.** Nel nostro quadro un modello non è mai «gold»: è un validatore con tasso d'errore misurato
  su un campione **umano** (soglia di D5(c): 95% su ≥ 200 casi). Ogni validazione, umana o del modello, va nel
  registro delle validazioni (chi o quale modello, quando, su quale prova, con quale versione del prompt). La
  taratura delle regole su etichette del modello resta utile come sviluppo, non come misura della precisione.

## 9. Accessibilità: due significati (Fabio deve confermare il perimetro)

1. **Accessibilità d'uso del canale**: raggiungibile da internet senza autenticazione né login da dipendente;
   anonimato supportato; SPID/CIE richiesti o no. Si legge dalla pagina del canale e dalla piattaforma (per
   GlobaLeaks dall'API pubblica), **senza mai inviare una segnalazione** né creare un account.
2. **Accessibilità web** (WCAG 2.1 AA / EN 301 549, legge 4/2004 e linee guida AgID [R]): controlli automatici
   (axe-core o simili) sulla pagina WB e sulla pagina d'ingresso della piattaforma, con il limite noto dei controlli
   automatici (coprono una parte dei criteri).

Proposta: (1) è nel perimetro del blocco; (2) è un indicatore, misurato solo sulle due pagine, finché Fabio non decide.

## 10. Requisiti nuovi (Fabio, 3/12)

| requisito | che cosa si verifica | come (proposta) | norme [R] |
|---|---|---|---|
| piano anticorruzione pubblicato e coerente | sezione «Rischi corruttivi e trasparenza» del PIAO, o PTPCT dove il PIAO non si applica; regole semplificate per gli enti piccoli | scoperta del documento in AT («Disposizioni generali» / «Altri contenuti – Prevenzione della corruzione»), archivio WARC, rubrica degli elementi richiesti dal PNA di ANAC valutata dal passaggio LLM con citazioni | d.l. 80/2021 art. 6; d.m. 132/2022 (PIAO e semplificazioni); PNA ANAC vigente; l. 190/2012 |
| censimento del software | §4, con versione dove rilevabile | rilevatori passivi più `/api/public` per GlobaLeaks | — |
| canali | §5, compreso il canale esterno ANAC mostrato o no | rubrica e passaggio LLM sulla pagina e sulla policy | d.lgs. 24/2023 artt. 4 e 5 |
| accessibilità | §9, nei due significati | d'uso: lettura passiva; web: controlli automatici | d.lgs. 24/2023; l. 4/2004; LG AgID |

## 11. Lezioni del progetto WB

- **Richiamo del rilevatore di software.** Nel giro 20 il software risulta riconosciuto per 1.282 enti (GlobaLeaks
  1.124), mentre il registro WhistleblowingPA ha 7.550 enti su piattaforma GlobaLeaks; dei 3.978 enti del registro
  riconciliati a un codice IPA, 3.454 non hanno un software riconosciuto. Il rilevatore guarda la pagina del canale,
  ma spesso la scoperta non arriva al link della piattaforma. Lezione: usare il registro come verità di controllo e
  misurare il richiamo per strato.
- **Falsi positivi della scoperta.** Sulle pagine pubbliche del registro, la rubrica dà `confermata` 3.939,
  `falso_positivo` 1.084, `informativa` 51: anche pagine indicate dagli enti stessi non passano. Lezione: la
  validazione della pagina d'arrivo serve, ma va tarata su un campione umano.
- **Bug della modalità browser** che corrompeva la scoperta (commit del 13/6) e perdite di descrittori di file con
  migliaia di enti in parallelo (14-15/6): servono test di invarianza e un processo ripartibile.
- **WAF e rete.** Il progetto ha aggiunto ritentativi con backoff, VPN e tracciamento dell'uscita
  (datacenter/residenziale/VPN): è lo stesso problema che noi risolviamo con la regola dei 3 giorni e la controprova
  da casa.
- **User-Agent.** Il progetto è passato a «Chrome impersonation (curl_cffi) + UA reale di Chrome» come motore HTTP
  di base. **Da non riprendere**: da noi il client di base dichiara il progetto, e un browser vero o stealth si usa
  solo per gradini, con la scelta registrata (AGENTS.md, METODO at-discovery-0.2, scala di client).
- **Giri interrotti.** Su 20 `scan_run`, diversi sono `crashed`, `aborted` o `running` mai chiusi: è il motivo per cui
  il nostro ciclo continuo registra tentativi, non giri.

## 12. Fonti di dati riusabili e licenze

| fonte | contenuto | stato della licenza | scelta |
|---|---|---|---|
| registro WhistleblowingPA | 7.550 enti (6.872 «Registrata», 432 «Cancellata», 228 «Non registrata»), link della piattaforma (`piat_link`) e della pagina pubblica (`piat_public_link`), CF; scaricato da un Google Sheet pubblico (`src/ingest_wbpa.py`) | **non trovata** | usare solo come verità di controllo interna fino a una licenza chiara; non ripubblicare |
| `rpct_anac.json` | 8.061 RPCT dal dataset ANAC (nome, cognome, atto di nomina, data, CF dell'ente) | open data ANAC: licenza da verificare sul portale | tenere come fonte, rileggendola da ANAC con la sua licenza e il suo sha256 |
| PDF delle policy (5.487 cartelle) | documenti degli enti | documenti pubblici, ma senza prova d'ora | non importare: si riscaricano con WARC |
| giro 20 (`pa_scan`, 22.878 enti) | esiti per ente | il progetto non ha un file di licenza | non ripubblicare; utile solo come confronto |

`LEGGIMI` dell'IndicePA arricchito dice già: «Whistleblowing Monitor escluso (licenza non trovata)». Resta vero.

## 13. Base storica di giugno 2026 (metodo diverso, non confrontabile come tendenza)

Numeri dell'ultimo giro completo del progetto WB (`scan_run` 20, 15/6 19:06Z → 16/6 23:05Z, uscita datacenter),
calcolati da `lavoro/archive/wbmonitor-2026-12-03/wbmonitor.db`. Servono come riferimento storico. **Non sono il
primo punto di una nostra serie**: scoperta, validazione, client (impersonazione di Chrome) e regole sono diversi,
nessuno stato è confermato e non ci sono prove d'ora.

| voce | valore |
|---|---:|
| enti in anagrafica (IndicePA, giugno 2026) | 23.708 |
| enti analizzati | 22.878 |
| sito raggiungibile | 21.104 |
| risposta HTTP 200 («bucket netto») | 19.208 |
| sezione WB trovata | 14.771 |
| canale digitale presente | 8.320 |
| canale digitale raggiungibile | 7.825 |
| anonimato dichiarato | 4.064 |
| autenticazione forte richiesta (euristica, da non usare senza verifica) | 2.917 |
| email del RPCT trovata | 674 |
| policy visibile | 10.799 |
| policy PDF scaricata | 5.418 |
| software riconosciuto: GlobaLeaks / Segnalazioni.net / WhistleblowerSoftware.com / nessuno | 1.124 / 150 / 8 / 21.596 |
| profondità in clic misurata: 1 clic / 2 clic | 713 / 43 |
| ritentativi (`retry_queue`): recuperati / esauriti | 1.578 / 1.764 |
| registro WhistleblowingPA: righe / riconciliate a un codice IPA | 7.550 / 3.978 |
| validazioni del modello (`wb_validation`): confermata / falso positivo / informativa | 63 / 61 / 10 (134) |
| etichette gold di scoperta (`gold_label`) | 0 (tabella vuota nella base dati) |
| RPCT dal dataset ANAC (`rpct_anac`) | 8.061 |

## 14. Che cosa vale la pena tenere del progetto WB (per la decisione sulla cancellazione)

**Da tenere (in questo documento o come dati di controllo):**
- le definizioni: obiettivi, KPI, rubrica v1.3 con i criteri esatti, tabella dei software, soglie di profondità e
  basi citate, canali, RPCT;
- la metodologia pubblica (`src/web/templates/documentazione.html`, nella storia git di `repo.bundle`) come testo
  storico;
- il registro WhistleblowingPA scaricato (come confronto interno, finché la licenza non è chiara);
- la lista dei domini di piattaforma e i rilevatori di `fingerprint.py` come specifica dei segnali;
- le 134 etichette del modello in `wb_validation` come materiale di sviluppo (non come verità).

**Da non tenere:**
- il codice applicativo (FastAPI, uvicorn su 443, certbot, scheduler e ritentativi propri, motore curl_cffi con
  impersonazione di Chrome): si rifà sul nostro nucleo;
- `data/logs/` e gli HTML di debug, i PDF senza prova d'ora (si riscaricano);
- la Fase 2 sulle società quotate, finché Fabio non la riapre;
- `data/priv_token.txt` e le variabili d'ambiente del runner Claude (segreti: da revocare alla cancellazione).

**Cancellazione.** È l'ultimo passo della roadmap (R11.5): «cancellazione del progetto Whistleblowing Monitor
separato e dei suoi dati, dopo l'import delle definizioni». Prima si verifica che l'archivio sopra si rilegga
(sha256, `git bundle verify`, apertura della base dati) e si revocano i segreti del progetto (`priv_token.txt`,
token del runner Claude). Questo documento non tocca nulla in `/home/wbmonitor`.
