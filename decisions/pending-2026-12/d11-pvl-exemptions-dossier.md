# D11 — Esenzioni pvl-0.2 e dossier per il giurista

- **Stato:** deciso il 7/12 (`decisions/fabio-answers-2026-12-07.md`, seconda risposta). Le proposte D1-D9 di `decisions/pvl-0.2.md` sono «nessuna applicata» dal 5/11.
- **Gap:** PVL-14 (archiviare gli artt. 32 e 59, leggere l'83, dossier per il giurista). **Chi applica:** W3-5.
  L'invio lo fa solo Fabio.
- **Fatto da W1-16 il 1/12 sera:**
  - archiviati da Normattiva gli artt. 32, 59, 88 e 111 d.lgs. 36/2023 (`normativa/prove/`, sha256 in `SHA256SUMS`;
    URL, ora e UA in `sources.csv`);
  - letto per intero l'art. 83, già archiviato dal 5/11;
  - effetti scritti in `normativa/PVL.md` §4, in `normativa/ESENZIONI-PVL.md` (E2, E15) e in fondo a
    `decisions/pvl-0.2.md`.

## Che cosa cambia con le letture

- **Accordi quadro.** Art. 111 c.3 [V]: per gli accordi quadro **conclusi ai sensi dell'art. 59** le stazioni
  appaltanti «sono esentate dall'obbligo di inviare un avviso sui risultati» di ciascun appalto basato sull'accordo, e
  raggruppano gli avvisi **per trimestre**. L'obbligo da cui esenta è quello del c.1: l'avviso sui risultati dei
  contratti relativi a un bando pubblicato ai sensi degli artt. 84-85, cioè il regime sopra soglia.
  - **La base [V] copre solo una parte di B1.** Conteggio del 1/12 notte sul mirror (`d11-b1-parent-split.csv`, tabella
    sotto): circa **111.310 CIG su 468.980** (23,7%) hanno un padre accordo quadro del nuovo codice con lotto
    ≥ 140.000 €.
  - Resta [I] tutto il resto: le convenzioni (art. 26 l. 488/1999), il sotto soglia (art. 48 c.4), gli accordi
    quadro del codice precedente (l'art. 111 c.3 nomina l'art. 59), i contratti con padre appalto specifico di un
    sistema dinamico, i CIG con padre non determinabile.
  - **Non è un'esenzione dalla pubblicità.** Anche per la quota [V] resta dovuto l'avviso trimestrale raggruppato,
    che il mirror per CIG non mostra. È un controllo nuovo, sull'accordo quadro e non sul singolo CIG.
- **Sistemi dinamici.** Art. 32 c.6 e c.8 [V]: l'appalto specifico passa per invito, senza bando. Art. 111 c.4 [V]:
  l'avviso di aggiudicazione resta dovuto. La proposta B6 «candidata con A4» regge in diritto; la verifica A4 di
  W1-4 (rifatta il 2/12) però non decide B6 dal solo mirror: 1 caso su 31 senza spiegazione, 9 SDA e 21 senza esito
  (limite alto 22 su 31), e la scelta passa a D5 (`decisions/pvl-0.2.md`, verifica A4).
- **Indizione e documenti.** Art. 83 c.1 [V]: indizione con bando «salve le eccezioni di legge». Art. 88 c.1 [V]: il
  link nell'avviso di indizione, documenti «gratuiti, illimitati e diretti».

## Domanda

Quattro punti: (a)-(c) sì o no, (d) una delle due varianti.

- **(a)** Si approva la scaletta del dossier qui sotto, nell'ordine D1-D9 di pvl-0.2 aggiornato con le letture?
- **(b)** Si approva l'invio del dossier al giurista? Lo invia Fabio: gli agenti non comunicano con terzi.
- **(c)** Fino alla risposta, B1 (contratti da accordo quadro o convenzione) e B2 (sola tracciabilità) si mostrano come
  «esenti [I]», fuori dai totali (D2)? Per B1 si aggiunge la nota «art. 111 c.3 [V] solo per gli accordi quadro ex
  art. 59 sopra soglia, circa 111.310 CIG su 468.980».
- **(d)** Per la quota con base [V], l'avviso trimestrale raggruppato è dovuto ma non verificabile dal mirror. Come si
  mostra?
  - **(d1)** «esente dall'avviso per CIG [V]; avviso trimestrale non verificato». Il controllo dell'avviso
    trimestrale si apre a parte, sull'accordo quadro, quando si trova la fonte negli open data ANAC
    (`normativa/PVL.md` §5).
  - **(d2)** «non decidibile finché non si trova l'avviso trimestrale».

## Opzioni

- **A.** Sì ad (a), (b) e (c); (d1).
- **B.** (a) e (b) sì; (c) no: B1 resta `not_decidable` fino al giurista; (d2) per la quota [V].
- **C.** Si rinvia tutto alla fine delle analisi, come deciso il 5/11, senza dossier intermedio.

## Proposta

**A.**
- **Le letture del 1/12 tolgono il dubbio solo per una parte di B1.** Circa 111.310 CIG su 468.980 hanno base [V]
  nell'art. 111 c.3. Il resto resta [I]: convenzioni 113.878, accordi quadro sotto soglia o del codice precedente
  103.377, padre appalto specifico di SDA 24.652, padre non determinabile 115.763. Per questo G1 e G2 restano le
  domande più pesanti del dossier.
- **Perché (d1).** L'esenzione dall'avviso per CIG è scritta nella legge: il CIG in sé non viola nulla. L'avviso
  trimestrale mancante sarebbe una violazione della stazione appaltante per il trimestre, non del singolo CIG.
  Mostrarlo come «non decidibile» confonderebbe le due cose.
- Le domande restanti sono poche e scritte. Un dossier pronto accorcia R2.5 senza anticipare usi esterni.

## Dossier per il giurista: scaletta, in ordine di peso

| # | domanda | letture a confronto | fonti in `normativa/prove/` | CIG coinvolti (cubo del 5/11; B1 per padre dal conteggio del 1/12) |
|---|---|---|---|---:|
| G1 | I contratti attuativi di accordo quadro ex art. 59 sono esenti dall'avviso per CIG? L'avviso trimestrale raggruppato (art. 111 c.3) soddisfa anche il link dell'art. 85 c.4? E gli accordi quadro sotto soglia (art. 48 c.4) o del codice precedente? | sì, per il c.3 / l'avviso raggruppato deve portare il link di ogni contratto | `dlgs36-art59.html`, `dlgs36-art111.html`, `dlgs36-art85.html`, `dlgs36-art48.html` | B1 con padre accordo quadro: 214.687, di cui sopra soglia del nuovo codice circa 111.310 |
| G2 | Le adesioni a convenzioni Consip (art. 26 l. 488/1999) seguono la stessa regola? E il sotto soglia (art. 48 c.4)? | analogia con l'art. 111 c.3 / nessuna esenzione scritta | `anac-delibera-2023-582.pdf`, comunicati del 28/6 e del 18/12/2024, `dlgs36-art48.html` | B1 con padre convenzione: 113.878; padre non determinabile: 115.763 |
| G3 | «Fuori dall'Allegato I del. 263 = nessun avviso dovuto»: vale per P5, NAG e AD5? | elenco chiuso (artt. 3.5 e 4.4) / il codice «non prevede deroghe» (com. 10/1/2024) | `anac-delibera-2023-263.pdf`, `-allegato1.pdf`, `anac-comunicato-2024-01-10.pdf` | B2 5.101; L2 13.003; R5 277.934 |
| G4 | Senza aggiudicazione l'avviso di esito non è ancora dovuto: negoziata senza bando e procedure senza esito sono «non decidibili»? | art. 50 c.9 e art. 111 c.1 legano l'avviso alla conclusione / CIG abbandonati da segnalare | `dlgs36-art50.html`, `dlgs36-art111.html`, `dlgs36-art76.html` | B5 72.782; esito vuoto 165.097 |
| G5 | Negli appalti specifici di un sistema dinamico l'avviso di aggiudicazione (art. 111 c.4) va per ogni appalto o basta il raggruppamento trimestrale? | facoltà di raggruppare / obbligo per appalto | `dlgs36-art32.html`, `dlgs36-art111.html` | dentro B6 (46.626); in B1, 24.652 CIG con padre appalto specifico di SDA |
| G6 | Settori speciali sotto soglia: l'art. 141 c.3 non richiama l'art. 50, ma l'Allegato I ha schede SS | nessun obbligo / obbligo dalle schede | `dlgs36-art141.html`, `anac-delibera-2023-263-allegato1.pdf` | B3 4.227 |
| G7 | Contratti esclusi (art. 56; artt. 136, 139): nessuna scheda di pubblicità e CIG sì | esenti / da verificare caso per caso | `dlgs36-art56.html`, `dlgs36-art136.html`, `dlgs36-art139.html`, `anac-delibera-2023-584.pdf` | B7 38.050 (tetto) |
| G8 | Le caratteristiche del link [I]: C1 per gli AD (art. 50 c.9 + art. 85 c.4); C2 «accesso» senza credenziali (art. 88 c.1 «gratuito, illimitato e diretto», per i bandi [V]); C5 link generico; C8 solo indicatore | `normativa/PVL.md` §2-§4 | `dlgs36-art85.html`, `dlgs36-art88.html`, `dlgs36-art50.html` | — |
| G9 | Accesso civico: il potere sostitutivo (art. 2 c.9-bis l. 241/90, «soggetto o unità organizzativa», tabella collegata dalla home) va cercato nella pagina dell'accesso civico, come fa la del. 1310 all. 1, o nella tabella dei procedimenti? | D12 | `foia/l241-1990-art2.html`, `foia/anac-del-1310-2016-allegato1.pdf` | — |

## Numeri

**Monitor, perimetro.** Fonte: `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z. Esiti
delle regole del livello 0.

| esito | CIG |
|---|---:|
| C1-bis | 619.241 |
| C1 | 136.927 |
| non decidibili | 385.045 |
| da verificare, AD sotto i 5.000 € (R5) | 267.162 |
| non applicabili | 26.860 |

**Cubo esenzioni, tutto il mirror** (5/11):

| stato | CIG |
|---|---:|
| esente [I] | 487.084 |
| non decidibile | 119.374 |
| difetto di sistema | 76.064 |
| candidata | 114.304 |

**B1 per tipo di padre, tutto il mirror.** Fonte: `d11-b1-parent-split.csv` e `.json`, generati il
2026-12-01T22:59:13Z da `tools/pvl/b1_parent_split.py`, senza rete.
Ingressi: `cig_status.parquet` di W1-4 (sha256 `e6d861bf…3505`) e i 235 file CIG del mirror di analisi-spesa-ict.
Il padre è il CIG in `cig_accordo_quadro`; il tipo viene dalla sua `modalita_realizzazione` («ACCORDO QUADRO»,
«CONVENZIONE») o, se la modalità non lo dice, dall'oggetto della gara o del lotto. Il codice è quello della data di
pubblicazione del padre (dal 1/7/2023 il d.lgs. 36/2023).

| padre | CIG | nel perimetro | base dell'esenzione per CIG |
|---|---:|---:|---|
| accordo quadro, nuovo codice, lotto ≥ 140.000 € | **111.310** | 106.521 | **[V]** art. 111 c.3, per eccesso sulla soglia |
| accordo quadro, nuovo codice, lotto < 140.000 € | 24.433 | 23.457 | [I] sotto soglia, art. 48 c.4 |
| accordo quadro, codice precedente | 78.944 | 75.061 | [I] l'art. 111 c.3 nomina l'art. 59 |
| convenzione (art. 26 l. 488/1999 o soggetto aggregatore) | 113.878 | 109.454 | [I] |
| appalto specifico di un sistema dinamico | 24.652 | 24.620 | [I] |
| non determinabile: modalità generica e oggetto muto | 83.316 | 80.104 | [I] |
| padre non trovato nel mirror | 26.854 | 25.661 | [I] |
| nessun padre (`cig_accordo_quadro` vuoto) | 5.593 | 5.327 | [I] |
| **totale B1** | **468.980** | **450.205** | |

- **Limiti.** La classificazione per oggetto è euristica: un campione di 8 padri per classe, letto a mano il 1/12 notte, è
  coerente. Fra i non determinabili ci sono convenzioni Consip note («Carburanti extrarete 13») e lotti di gare di
  farmaci regionali. Il confine dei 140.000 € approssima il regime degli artt. 84-85: la soglia vera dipende da tipo
  di appalto, amministrazione e anno.
- **Pagina pubblica.** `/public/exemptions.html` (`dashboards/exemptions.py`, di W2-5) mostra ancora E2 «[I]» senza
  la nota e, per E15, «art. 32: fonte non ancora archiviata e letta». La pagina è pubblica dal 1/12 sera: passaggio a
  W2-5 in STATE.

## Se Fabio approva

- W3-5 applica (c) e (d) con una riga di registro in METODO.
- Il dossier, cioè questa scaletta più le fonti archiviate, è pronto per Fabio.
- Le risposte del giurista entrano in `normativa/` con il livello [V] o [I].
