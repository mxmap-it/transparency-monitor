# Risposte di Fabio del 7/12/2026: T-002, D6, D7, modello linguistico, marca temporale

- **Fonte.** Messaggio di Fabio nella sessione di lavoro del 7/12/2026, mattina (Roma).
- **Schede.** In `decisions/pending-2026-12/` e `docs/tickets/`.

## Testo di Fabio

> T002: si, ricorda che dobbiamo sempre riportare quel metodo di rilevabilità come funzionalità del software, e solo
> alla fine della pipeline completa avremo il recheck di tutti i negativi con molteplici LLM, e sempre dovrà esserci
> un feedback loop di miglioramento del software per quei rilevamenti particolari come bug del software. d6 bella idea
> si. D7 è una violazione, ma consideriamo che dovremo avere solo sui negativi in violazione, imbuto con ricontrollo di
> tutti i menu, tutti link, fatto in JavaScript, e ultima istanza uno screenshot della pagina completa con analisi del
> testo visibile per vedere se abbiamo avuto problemi nel rilevamento, e anche in quel caso dovremo aprire un bug per
> migliorare il software per rilevare quel caso. D10 non ho capito d11 […] Spiega meglio d14 non ho capito. Modello
> LLM: oggi usiamo sonnet e opus, ma a regime dovremo usare modelli openweight su regolo.ai e li sceglieremo. marca
> temporale: non serve

## Come si legge

| voce | decisione | note |
|---|---|---|
| T-002 | **sì, si parte** | ogni via di rilevamento trovata (dalle LLM o a mano) diventa una **funzionalità del software**, con test e riga in METODO: non un'eccezione per ente. La contro-ricerca con più LLM su **tutti** i negativi si fa **solo alla fine della pipeline completa**. Ogni caso che le LLM trovano e il software no è un **bug del software** e apre un ticket di miglioramento (ciclo di retroazione permanente) |
| D6 | **A**: ricerca interna ammessa | alle condizioni della scheda (una GET per ente, niente login né CAPTCHA, solo pagine accettate, via a sé) |
| D7 | **C, con un imbuto di conferma** | «sezione AT non trovata dalla home» è una **violazione**, ma solo dopo un imbuto sui negativi: (1) ricontrollo in JavaScript di tutti i menu e di tutti i link della home; (2) in ultima istanza screenshot della pagina intera e analisi del testo visibile, per scoprire un difetto di rilevamento. Se l'analisi trova la sezione, il caso è un bug del software e apre un ticket. La soglia di persistenza (b) resta quella della proposta (3 giorni UTC; #85 per «home irraggiungibile») finché Fabio non dice altro |
| modello linguistico | oggi Sonnet e Opus; **a regime modelli open-weight su regolo.ai**, scelti da Fabio | nessuna chiamata API nuova senza la scelta del modello e del budget |
| marca temporale RFC 3161 | **non serve** | si chiude la voce; restano sha256 e manifest |
| D10, D11, D14 | da rispiegare | spiegazione più semplice data in sessione il 7/12 |

## Non decise

D3, D12 (tutti i punti salvo la pagina pubblica), D13. D11: le domande escono come articolo pubblico (sotto).

## Seconda risposta, 7/12 mattina: D10, D14, D11

> D10 tutto ok ma pubblica sempre tutto, seppur aggiornando che ci sono ancora work in progress significativi di
> analisi e che i dati sono assolutamente provvisori d14 spezza il file, scrivi le routine di import e documentale e
> si a tutti, ma togli Tor, e no user agent deve sembrare un chrome normalissimo altrimenti gli enti potrebbero
> cercare di dare risultati diversi a transparency monitor. D14 scrivi un arricoletto online spiegando il problema,
> fornendo qualche dato e le domande espliciti di cui serve una risposta

| voce | decisione | note |
|---|---|---|
| D10 | **A, ma tutto resta pubblicato** | (i) riquadro «superata» sulla sintesi del 7/11, che **resta** nell'indice; (ii) PVL L1, Mappa AT e accesso civico diventano sezioni del Monitor; (iii) gli articoli si pubblicano **tutti**, senza attendere un'approvazione per articolo, con link alle misure. Ogni pagina pubblica porta un avviso ben visibile: **analisi in corso, dati assolutamente provvisori** |
| D14 (i) | **B**: niente token, file divisi | file dei run divisi in parti sotto i 50 MB (anche il parquet), in git; `tools/release/import_run.py` (verify, join, sqlite) e istruzioni in `data/README.md` (commit 1552d89) |
| D14 (ii) | sì | backup notturno di `lavoro/` e `archivio/` su secondario, 14 slot a rotazione con hard link, utente `vpabackup` limitato a rrsync (`scripts/backup_secondario.sh`) |
| D14 (iii) | **no al nuovo UA dichiarato** | lo User-Agent deve essere quello di un **Chrome normalissimo**, senza il nome del progetto: un ente non deve poter riconoscere Transparency Monitor e servirgli risposte diverse. Si applica all'inizio del prossimo ciclo (i ricontrolli di dicembre restano con il client della prima misura, per confrontabilità); riga in METODO |
| D14 (iv) | sì | azione di Fabio sul PC vecchio |
| D14 (v) | **niente VPNGate e niente Tor**, nemmeno per la diagnosi | origine Tor tolta dal codice (commit 1552d89) |
| D14 (vi) | sì | serve sbloccare per poco l'archiviazione del repository; le credenziali GitHub di mxmap.it non lo permettono: lo fa Fabio o si rinvia |
| D11 | **articolo pubblico** | «D14 scrivi un articoletto» si riferisce alle esenzioni PVL (D11): articolo online che spiega il problema, con alcuni dati e le domande esplicite a cui serve una risposta (il dossier per il giurista, in forma pubblica) |

## Terza risposta, 7/12 sera: enti senza sito e TLS

> 725 senza sito chiedilo alle LLM nei browser . Si, se tls non va dobbiamo segnarlo ma dobbiamo comunque vedere se
> la sezione AT ci sia

| voce | decisione | applicazione |
|---|---|---|
| enti senza sito in IndicePA (725 non misurati) | **chiedere il sito alle LLM nel browser** | METODO llm-site-0.1: una LLM per ente a rotazione nel Chrome condiviso (regole della cronologia del 5/12); il sito proposto è solo un ingresso dell'imbuto (`llm_site`), la sezione vale se passa la validazione |
| sezioni AT con certificato TLS non valido (218 + 7 non misurate) | **si segnala il difetto e si guarda comunque se la sezione c'è** | METODO at-tls-0.1: lettura oltre il certificato, validazione, robots e noindex; stato `at_tls_invalid` («presente, ma con certificato TLS non valido»); catena incompleta resta avviso tecnico (decisione del 1/12). Norma indicata in via provvisoria, da confermare |

## 8/12 mattina: pagina AT senza struttura

| voce | decisione | applicazione |
|---|---|---|
| pagina intitolata «Amministrazione/Società trasparente», collegata dalla home, senza le sottosezioni obbligatorie (solo un elenco di documenti) | **stato a sé** | nuovo esito «sezione presente ma senza la struttura obbligatoria» (d.lgs. 33/2013, all. A): non è «non trovata» (D7); se ne misura comunque l'indicizzabilità; non conformità distinta. Casi dall'imbuto di conferma (at-confirm), es. Trieste Airport, Ordine dei Veterinari di Messina |
