# Decisioni pendenti per Fabio, dicembre 2026 (D1-D15)

- **Cos'è.** Schede di decisione del piano `docs/MEASUREMENT-GOAL-2026-12.md` (§4), corrette secondo il critico di
  completezza (§5). Le ha preparate il pacchetto W1-16 il 1/12/2026 sera.
- **Formato.** Ogni scheda ha:
  - una domanda chiusa;
  - le opzioni;
  - una proposta;
  - i numeri, con la data e la fonte;
  - che cosa è già deciso;
  - chi applica la scelta.
- **Fonte dei numeri.** `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z, sha256
  `16c1873bf5d5ad5d9a2e6afc4325721ee7c2bc10003646c44c5c666e7fd29b6c`. Sono gli stessi numeri della versione delle
  21:01:43Z su cui è scritto il piano.
- **Nessuna scelta è applicata.** Le schede non cambiano nessun esito. Quando Fabio decide, il pacchetto indicato
  applica la scelta e scrive METODO nello stesso commit.

## Risposta rapida

Basta una riga, per esempio: `D1 A · D2 A · D3 A · D4 A · D5 A · D6 A · D7 B · D8 A · D9 A · D10 A · D11 A · D12 A ·
D13 C · D14 A · D15 A`. È la riga delle proposte.

Per i punti con sotto-domande si può rispondere punto per punto, per esempio `D8 (a) sì, (g) no`.

## Elenco

| scheda | tema | stato | proposta | sblocca |
|---|---|---|---|---|
| [D1](d01-public-confidence.md) | vista pubblica: solo `confirmed` nei numeri di testa; definizione di «confermato» AT | da decidere, **urgente** (site-real è pubblico) | A: sì e sì | W3-4, W2-5 |
| [D2](d02-c1-totals.md) | C1-bis e C1 nei totali: solo le candidate (107.811 nel perimetro); con D1-A la testa PVL è 67.308 | da decidere, **urgente** | A | W1-4, W2-1 |
| [D3](d03-partial-access.md) | accesso parziale: già violazione (6/11); resta la prova d'esito per l'art. 9 | in parte deciso | A (+ C come stima) | W2-2 |
| [D4](d04-malformed-link-type.md) | link malformati: nome del tipo `invalid_link_malformed` e sottotipi | deciso nel merito (1/12); manca il nome | A | W1-3 |
| [D5](d05-pvl-level2.md) | livello 2 PVL: C5 statica, LLM sul residuo, soglia 95% | da decidere | A | W1-6, W3-5 |
| [D6](d06-at-internal-search.md) | ricerca interna AT con una GET | da decidere | A | W3-5 |
| [D7](d07-at-not-found-from-home.md) | «non trovata dalla home» come dato; persistenza come #85 | da decidere | B | W2-3 |
| [D8](d08-runs-and-night-work.md) | giri completi (ratifica di `full-2026-12`), lavori via casa: P1 del 6/11 o LEGGIMI, tetto come deroga; watchdog | da decidere, **urgente**: `full-2026-12` gira senza via | A | ondata 3 |
| [D9](d09-public-monitor.md) | Monitor pubblico: «rendi tutto senza password» e «pubblica site-real» registrati (`publication-2026-12-01.md`, 80cdfc4) e applicati, radice 200; resta il noindex | deciso e applicato in gran parte | A: noindex tolto dopo D1 e D2 | W3-4 |
| [D10](d10-accessory-pages.md) | sintesi del 7/11 (premessa falsa corretta), sezioni del Monitor, articoli | da decidere | A | W1-15, W2-5, W3-4 |
| [D11](d11-pvl-exemptions-dossier.md) | esenzioni pvl-0.2 e dossier per il giurista (artt. 32, 59, 83, 88, 111 letti); art. 111 c.3 [V] solo per circa 111.310 CIG di B1 su 468.980 | da decidere | A | W3-5 |
| [D12](d12-civic-access.md) | accesso civico, riscritta rispetto alla specifica pubblica 0.1 e ad Accesso Civico Online | sede già decisa (1/12); restano sei punti | A per tutti | W1-8, W1-9, W3-3 |
| [D13](d13-perimeter-and-offices.md) | (i) controllo pubblico (già deciso l'11/11); (ii) 49 sezioni di uffici su altri domini | (i) presa d'atto, (ii) da decidere | (ii) C | W2-3, W3-5 |
| [D14](d14-operations.md) | token per le release (blocca W2-7), backup, UA solo a gennaio, tunnel vecchio | da decidere | A | W2-7, W3-6 |
| [D15](d15-http-outcome-confirmation.md) | esiti HTTP indipendenti dall'origine: solo da casa (nuova, dal critico) | da decidere | A | W1-3, W2-1 |

## Correzioni del critico recepite

| punto del piano | correzione |
|---|---|
| D3 | già deciso il 6/11, accesso parziale = violazione con `access_scope`: resta solo la prova d'esito di ANALISI A2 |
| D4 | già deciso il 1/12, link scritto male = violazione tipizzata: resta solo il nome del tipo. Il conteggio di controllo separa 474 URL con spazi nel percorso, un difetto del nostro strumento |
| D8 | domande separate per ciascun giro, ratifica o stop di `full-2026-12`, lavori via casa con una tabella della domanda notturna e un tetto, righe del watchdog |
| D9 | registrate le frasi di Fabio del 1/12 sera, «rendi tutto senza password» e «pubblica site-real», con lo stato dell'applicazione |
| D10(i) | partiva da un fatto falso: il riquadro «superata» non c'è (0 occorrenze) |
| D12 | riscritta rispetto alla specifica pubblica: potere sostitutivo, campi `*_nome`, sede già decisa, confidenza 0-1, modello linguistico. In più la lettura dell'art. 2 c.9-bis l. 241/90 |
| D13(i) | già deciso l'11/11 (`decisions/perimetro-2026-11-11.md`): presa d'atto |
| D14(i) | il token **blocca**: `level1.csv.gz` pesa 89,5 MB e supererà i 100 MB; mxmap.it non ha `gh`; mai il `gh` dell'utente ubuntu |
| PVL-01 | nuova domanda D15 |

## Correzioni dopo la verifica (2/12 notte)

| scheda | correzione |
|---|---|
| D2, D11 | l'art. 111 c.3 dà base [V] solo agli appalti basati su accordi quadro dell'art. 59, nel regime degli artt. 84-85: circa 111.310 CIG di B1 su 468.980 (`d11-b1-parent-split.csv`, `tools/pvl/b1_parent_split.py`); convenzioni Consip, sotto soglia e codice precedente restano [I]; l'avviso trimestrale resta dovuto. Nuova domanda D11(d) |
| D1, D2 | effetto combinato: con «D1 A · D2 A» 67.308 CIG in testa e 180.080 in righe separate; 107.811 candidate esatte nel perimetro (W1-4) al posto del tetto di 114.304; i 40.658 fuori perimetro sono di tutti i C1-bis e C1 (delle candidate 6.493); «confermati da casa, salvo TLS» |
| D8 | sezione «Già deciso» con P1 del 6/11 (nessun tetto), «anche di giorno», LEGGIMI («decine, mai migliaia»); il tetto di 2.800 URL è una deroga esplicita (g1) con le alternative (g2) e (g3); riga per la seconda origine di D7(b) |
| D9 | stato aggiornato: password tolta (radice 200), decisione in `publication-2026-12-01.md` (80cdfc4); resta il noindex |

## Normativa collegata (W1-16)

- **Artt. 32, 59, 88 e 111 d.lgs. 36/2023.** Archiviati da Normattiva il 1/12 sera in `normativa/prove/`, con sha256 in
  `SHA256SUMS` e URL, ora e UA in `sources.csv`.
- **Art. 83.** Era già archiviato; ora è letto per intero.
- **Art. 2 l. 241/1990.** Archiviato in `normativa/prove/foia/`.
- **Prove FOIA [V].** Spostate da `lavoro/normativa/foia/`, fuori da git, a `normativa/prove/foia/`, con gli stessi
  sha256.
- **Letture.** In `normativa/PVL.md` §4, `normativa/ESENZIONI-PVL.md` (E2, E15), `normativa/FOIA-ACCESSO-CIVICO.md` e
  in fondo a `decisions/pvl-0.2.md`.
- **Strumento.** `tools/norms/archive_norm.py` scarica una pagina con il ritmo condiviso e lo UA dichiarato, la salva,
  aggiorna `SHA256SUMS` e `sources.csv`.
