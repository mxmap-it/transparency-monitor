# Accesso civico: pilota sperimentale (foia-pilot-0.1, 1/12/2026)

Richiesta di Fabio del 1/12/2026 (specifica: issue mxmap-it/analisi-spesa-ict#87). Lavoro **sperimentale e isolato**:
non cambia nessun numero del Transparency Monitor né le uscite di PVL e AT. Nessuna comunicazione a nessuno.

- **Base normativa:** `normativa/FOIA-ACCESSO-CIVICO.md`.
- **Codice:**
  - `visibilita_pa/products/foia/rules.py`: regole pure, con test;
  - `visibilita_pa/products/foia/crawl.py`: campione, misura, instradamento;
  - `visibilita_pa/dashboards/foia.py`: pagina «Accesso civico (sperimentale)», pubblica dal 1/12/2026 sera
    (`decisions/publication-2026-12-01.md`); una pagina di sfida anti-bot vale «non decidibile».
- **Dati:** `lavoro/foia/`, fuori da git.

## Che cosa si misura

Per ogni ente, partendo dalla sua sezione «Amministrazione trasparente» viva (mappa AT più misure aggiunte, enti
aggregati come nel Monitor: articolazioni nell'ente, enti autonomi a sé, siti sostitutivi dei `.gov.it` scaduti):

1. **Sottosezione «Accesso civico».** Si cerca un link per testo o per URL; se manca, si passa dalla radice della
   sezione AT e poi da «Altri contenuti».
2. **Pagina dell'accesso civico:**
   - ufficio indicato per le istanze (la menzione più vicina a «istanza», «richiesta», «presentare»…);
   - PEC ed email funzionali;
   - modulo o modalità;
   - titolare del potere sostitutivo;
   - link al registro degli accessi.
3. **Registro degli accessi:** formato (HTML, PDF, xlsx, ods, csv) e data dell'ultima voce leggibile.

**Ritmo e regole sono quelli della mappa AT:** `checks.curl` (UA del progetto, verifica TLS con completamento AIA),
`Pacer` (≥5 s per host). Il crawler è ripartibile.

## Esiti

Due assi separati: il registro non è mai una violazione.

| asse | esito | significato |
|---|---|---|
| obbligo di pubblicazione | `foia_compliant` | ufficio indicato e almeno un recapito (PEC o email istituzionale) |
| | `foia_office_missing` | pagina trovata senza ufficio o recapiti: omessa pubblicazione (art. 5 c.3 d.lgs. 33/2013; del. ANAC 1310/2016 all. 1) |
| | `foia_not_found` | sezione AT letta ma sottosezione non trovata: **non** è una violazione, perché spesso è un limite del crawler |
| | `foia_not_decidable` | sezione AT non misurabile (assente o irraggiungibile) |
| raccomandazione ANAC (LG 1309/2016 § 9) | `foia_register_present` / `missing` / `stale` (> 6 mesi) / `undated` | contata a parte, **mai** come violazione di legge |

- **Elementi mancanti.** Modulo o modalità e potere sostitutivo sono elencati in `missing_elements`.
- **Prove.** Ogni esito porta URL, sha256 e data della pagina.
- **Dati personali.** Si tengono solo caselle funzionali (le «nome.cognome» non PEC si scartano). Il nome
  dell'ufficio si taglia prima di titoli e nomi di persona. Del registro si tiene solo la data più recente.
- **Instradamento** (`lavoro/foia/routing-pilot-2026-12.csv`/`.json`, file non pubblicato; la pagina del pilota
  mostra per ente recapito e prova). Senza ufficio pubblicato il
  recapito è la PEC IPA dell'ente (`contact_source=ipa_pec`), ma l'esito resta `foia_office_missing`.

## Pilota del 1/12/2026

**Campione.** 200 enti stratificati con seme fisso (`lavoro/foia/pilot-sample-2026-12.json`):

| strato | enti |
|---|---:|
| comuni grandi, medi, piccoli (per numero di CIG) | 20 ciascuno |
| regioni | 12 |
| ministeri | 12 |
| ASL e ospedali | 15 |
| università | 12 |
| scuole | 20 |
| enti autonomi | 20 |
| trasparenza-pa.net | 15 |
| Halley | 12 |
| altri | 12 |
| enti senza sezione AT | 10 |

**Misura.** Dal server, 10 gruppi di host in parallelo, in 12 minuti, con 2,24 richieste per ente in media.

**Esiti:**

| esito | enti |
|---|---:|
| `foia_compliant` | 36 |
| `foia_office_missing` | 79 |
| `foia_not_found` | 57 |
| `foia_not_decidable` | 28 |

Registro, sui 143 enti con la pagina dell'accesso civico trovata:

| stato | enti |
|---|---:|
| aggiornato | 22 |
| fermo da più di sei mesi | 37 |
| data non leggibile | 14 |
| assente | 42 |

- **Formati** del registro trovato: HTML 62, PDF 7, xlsx 4.
- **Elementi mancanti** più frequenti: potere sostitutivo (94), ufficio (66), modulo o modalità (60), recapiti (37).

**Verifica a mano** di 30 esiti (10 per esito, `lavoro/foia/manual-review-2026-12.json`), con le pagine rese nel
Chrome condiviso (contesto proprio):

- **Esito «ufficio pubblicato».** Precisione **8/8** (2 pagine non verificabili per il controllo anti-bot di Seeweb
  sul browser). Richiamo **8/14, circa 57%**: 6 «ufficio non indicato» sono probabili errori del crawler.
- **«Non trovato».** Su 10, 7 sono limiti del crawler e 2 sono pagine d'errore della piattaforma.

**Principali errori dell'estrazione:**

1. trasparenza-pa.net (13 «non trovato» su 15) e altre pagine in JavaScript: la sottosezione si apre con
   `node=` e non c'è un link HTML;
2. contenuto in iframe (trasparenza-valutazione-merito.it);
3. partenza da una pagina della mappa AT che non è l'indice della sezione (portali dei contratti, schede bando:
   la mappa nasce dai link PVL);
4. formule dell'ufficio non riconosciute, per esempio solo la PEC dell'anticorruzione;
5. link «accesso civico» che porta alla pagina sbagliata;
6. PEC del piè di pagina presa come recapito;
7. controllo anti-bot sul browser dove il bot del progetto passa.

**Stima di un giro completo.**
- 10.352 enti hanno una sezione AT viva, su 6.495 host.
- Il tempo lo decide il gruppo più grande sullo stesso host: trasparenza-pa.net, 1.921 enti × 2,24 richieste × 5,5
  s, circa 6,6 ore. Il resto si fa in circa 2 ore in parallelo.
- In tutto circa **7 ore**, meno se trasparenza-pa.net si tratta con il suo indice per `node`.

## Prima di un giro completo (proposte)

- Lettore specifico per trasparenza-pa.net (indice dei `node`) e per le pagine in iframe.
- Partenza dalla radice della sezione AT dal sito istituzionale (link «Amministrazione trasparente» della home),
  non dalla pagina trovata dai link PVL.
- Escludere i recapiti del piè di pagina e allargare le formule dell'ufficio, con nuove fixture dagli errori della
  verifica.
- Nuova verifica a mano dopo le correzioni (obiettivo: richiamo ≥ 85% a precisione invariata).
