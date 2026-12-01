# D11 — Esenzioni pvl-0.2 e dossier per il giurista

- **Stato:** da decidere. Le proposte D1-D9 di `decisions/pvl-0.2.md` sono «nessuna applicata» dal 5/11.
- **Gap:** PVL-14 (archiviare gli artt. 32 e 59, leggere l'83, dossier per il giurista). **Chi applica:** W3-5.
  L'invio lo fa solo Fabio.
- **Fatto da W1-16 il 1/12 sera:**
  - archiviati da Normattiva gli artt. 32, 59, 88 e 111 d.lgs. 36/2023 (`normativa/prove/`, sha256 in `SHA256SUMS`;
    URL, ora e UA in `sources.csv`);
  - letto per intero l'art. 83, già archiviato dal 5/11;
  - effetti scritti in `normativa/PVL.md` §4, in `normativa/ESENZIONI-PVL.md` (E2, E15) e in fondo a
    `decisions/pvl-0.2.md`.

## Che cosa cambia con le letture

- **Accordi quadro.** Art. 111 c.3 [V]: per gli accordi quadro dell'art. 59 le stazioni appaltanti «sono esentate
  dall'obbligo di inviare un avviso sui risultati» di ciascun appalto basato sull'accordo, e raggruppano gli avvisi
  **per trimestre**.
  - L'esenzione di B1 per CIG ha quindi una base di legge per gli accordi quadro ex art. 59.
  - Resta [I] per le convenzioni Consip (art. 26 l. 488/1999) e per il sotto soglia (art. 48 c.4).
  - Nasce un controllo nuovo: l'avviso trimestrale c'è?
- **Sistemi dinamici.** Art. 32 c.6 e c.8 [V]: l'appalto specifico passa per invito, senza bando. Art. 111 c.4 [V]:
  l'avviso di aggiudicazione resta dovuto. La proposta B6 «candidata con A4» regge.
- **Indizione e documenti.** Art. 83 c.1 [V]: indizione con bando «salve le eccezioni di legge». Art. 88 c.1 [V]: il
  link nell'avviso di indizione, documenti «gratuiti, illimitati e diretti».

## Domanda

Tre punti, sì o no.

- **(a)** Si approva la scaletta del dossier qui sotto, nell'ordine D1-D9 di pvl-0.2 aggiornato con le letture?
- **(b)** Si approva l'invio del dossier al giurista? Lo invia Fabio: gli agenti non comunicano con terzi.
- **(c)** Fino alla risposta, B1 (contratti da accordo quadro o convenzione) e B2 (sola tracciabilità) si mostrano come
  «esenti [I]», fuori dai totali (D2)? Per B1 si aggiunge la nota «art. 111 c.3 [V] per gli accordi quadro ex art. 59».

## Opzioni

- **A.** Sì ad (a), (b) e (c).
- **B.** (a) e (b) sì; (c) no: B1 resta `not_decidable` fino al giurista.
- **C.** Si rinvia tutto alla fine delle analisi, come deciso il 5/11, senza dossier intermedio.

## Proposta

**A.**
- Le letture del 1/12 tolgono la parte più pesante del dubbio: B1 vale 468.980 CIG, il 72% dei C1-bis.
- Le domande restanti sono poche e scritte.
- Un dossier pronto accorcia R2.5 senza anticipare usi esterni.

## Dossier per il giurista: scaletta, in ordine di peso

| # | domanda | letture a confronto | fonti in `normativa/prove/` | CIG coinvolti (cubo del 5/11) |
|---|---|---|---|---:|
| G1 | I contratti attuativi di accordo quadro ex art. 59 sono esenti dall'avviso per CIG? L'avviso trimestrale raggruppato (art. 111 c.3) soddisfa anche il link dell'art. 85 c.4? | sì, per il c.3 / l'avviso raggruppato deve portare il link di ogni contratto | `dlgs36-art59.html`, `dlgs36-art111.html`, `dlgs36-art85.html` | B1: 468.980 |
| G2 | Le adesioni a convenzioni Consip (art. 26 l. 488/1999) seguono la stessa regola? E il sotto soglia (art. 48 c.4)? | analogia con l'art. 111 c.3 / nessuna esenzione scritta | `anac-delibera-2023-582.pdf`, comunicati del 28/6 e del 18/12/2024, `dlgs36-art48.html` | parte di B1 |
| G3 | «Fuori dall'Allegato I del. 263 = nessun avviso dovuto»: vale per P5, NAG e AD5? | elenco chiuso (artt. 3.5 e 4.4) / il codice «non prevede deroghe» (com. 10/1/2024) | `anac-delibera-2023-263.pdf`, `-allegato1.pdf`, `anac-comunicato-2024-01-10.pdf` | B2 5.101; L2 13.003; R5 277.934 |
| G4 | Senza aggiudicazione l'avviso di esito non è ancora dovuto: negoziata senza bando e procedure senza esito sono «non decidibili»? | art. 50 c.9 e art. 111 c.1 legano l'avviso alla conclusione / CIG abbandonati da segnalare | `dlgs36-art50.html`, `dlgs36-art111.html`, `dlgs36-art76.html` | B5 72.782; esito vuoto 165.097 |
| G5 | Negli appalti specifici di un sistema dinamico l'avviso di aggiudicazione (art. 111 c.4) va per ogni appalto o basta il raggruppamento trimestrale? | facoltà di raggruppare / obbligo per appalto | `dlgs36-art32.html`, `dlgs36-art111.html` | dentro B6 (46.626) |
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

## Se Fabio approva

- W3-5 applica (c) con una riga di registro in METODO.
- Il dossier, cioè questa scaletta più le fonti archiviate, è pronto per Fabio.
- Le risposte del giurista entrano in `normativa/` con il livello [V] o [I].
