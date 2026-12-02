# D1 — Vista pubblica e confidenza

- **Stato:** **deciso il 2/12: doppia statistica** (`decisions/fabio-answers-2026-12-02.md`), nessuna delle opzioni
  A/B/C da sola. Ogni numero di testa mostra «confermato» e «non conformità candidata», affiancati e mai sommati, con
  la spiegazione di come verificare la candidata. (b) adottata: «confermato» AT secondo METODO 1.2.0/1.3.0.
  Applicazione qui sotto.
- **Gap:** PUBLIC-04, AT-03. **Chi applica:** W3-4 (Monitor pubblico), W2-5 (builder pubblico).
- **Fonti:** `decisions/confidence-0.1.md` (proposta del 10/11, mai approvata: in `run.json` è
  `confidence-0.1 (proposta)`); METODO 1.2.0 (conferma a ≥ 60 min) e 1.3.0 (regola dei 3 giorni); SPECIFICA §5.4
  (soglie «≥ 3 misure, giorni diversi»); `docs/REVIEW-R1.4-2026-12.md` §7.1 (C2/C3 confermati solo da casa).

## Domanda

Due domande chiuse, sì o no:

- **(a)** Si approva confidence-0.1 con la regola «nei numeri pubblici di testa (riquadri, totali, articoli) solo
  `confirmed`»? `measured` e `candidate` restano visibili come righe separate, mai sommate al totale.
- **(b)** Per l'AT, «confermato» vuol dire:
  - per robots, noindex e WAF, una seconda misura a ≥ 60 minuti;
  - per gli esiti di rete e di IP, 3 giorni UTC diversi più la controprova da casa.

  È la regola di METODO 1.2.0/1.3.0. Si adotta al posto dei «≥ 3 misure in giorni diversi» di SPECIFICA §5.4?

## Opzioni

- **A.** Sì ad (a) e sì a (b).
- **B.** Sì ad (a), no a (b): per l'AT vale SPECIFICA §5.4 anche per robots e noindex, cioè ≥ 3 misure in giorni
  diversi. Si cambia METODO.
- **C.** No ad (a): i numeri pubblici sommano tutti i livelli con l'etichetta di livello, come oggi in `site-real`.

## Proposta

**A.**
- **Perché (a).** È la regola già scritta in confidence-0.1 (punti 1 e 2) e la stessa logica della decisione del 1/12
  su C2/C3. Un numero pubblico deve reggere a una contestazione.
- **Perché (b).** Con la regola di METODO il confermato arriva in un'ora per robots e noindex: sono esiti che non
  dipendono dalla rete.
- **(b) non blocca nulla.** Il ricontrollo di W1-2 fa le passate sulle 13.407 sezioni in 3 giorni UTC diversi. Così
  soddisfa sia METODO sia SPECIFICA §5.4, qualunque sia la risposta (correzione C del critico). (b) decide solo
  *quando* il dato diventa confermato.

## Numeri

Da `build/real/run.json`: run `2026-11-review`, generato il 2026-12-01T22:10:21Z, sha256 `16c1873b…7fd29b6c`. I numeri
sono identici a quelli della versione delle 21:01:43Z usata dal piano.

| | confirmed | measured | candidate | unknown | totale mostrato oggi |
|---|---:|---:|---:|---:|---:|
| AT, enti non in regola | 733 (bloccata ai datacenter) | 1.167 (1.156 non indicizzabili + 11 solo browser) | 0 | — | **1.900** |
| AT, tutti gli enti | 733 | 9.482 | 0 | 13.680 | 23.895 |
| PVL, CIG con violazione | 67.308 (C2/C3 confermati: da casa, salvo gli errori TLS, confermati senza controprova per l'eccezione scritta di REVIEW §7.1; `run.json` non separa la quota TLS) | 758.965 (C1-bis 619.241, C1 136.927, host interno 2.227, refuso 356, .gov.it scaduto 214) | 69.472 | 0 | **895.745** |

Con «solo confirmed» i numeri di testa diventano:
- AT: **733 enti su 1.900** (38,6%);
- PVL: **67.308 CIG su 895.745** (7,5%).

Le righe measured e candidate restano in pagina, separate.

**Insieme a D2.** C1-bis e C1 sono `measured`: con D1-A non entrano mai nella testa, e D2 decide solo che cosa mostra
la loro riga separata (756.168 grezzi oggi, 107.811 candidate con D2-A). Con «D1 A · D2 A» la pagina PVL ha
67.308 CIG in testa e 180.080 in righe separate (tabella in D2, «Effetto di A insieme a D1-A»).

## Già deciso

- C2/C3 «confermato» solo dopo la controprova da casa, ovunque. L'unica eccezione scritta è il TLS (Fabio, 1/12;
  REVIEW §7.1).
- Albo mai nel verdetto; catena TLS incompleta = avviso (1/12).

## Se Fabio approva

- W3-4 e W2-5 portano i riquadri e i totali di `site-real` ai soli confirmed, con le righe measured e candidate
  separate.
- confidence-0.1 passa da «proposta» ad approvata, con una riga nel registro di METODO.
- Con B si corregge METODO, con C SPECIFICA §2: entrambe nello stesso commit del codice.

## Applicazione (2/12)

- **Codice.** Commit 34917c4: `core/confidence.py` (`VERSION = "confidence-0.2"`, `split`, `public_figure`),
  `tools/make_real_data.py` (blocco `headline`, `confirmed`/`candidate` per classe, elenco dei casi
  `build/real/cases.csv.gz`), `dashboards/build.py` (riquadri a due cifre, tabelle per classe, regione e categoria,
  scheda ente, pagina `verifica.html`, `enti/<cf>-cig.csv`). METODO: sezione «Scala di confidenza e doppia
  statistica», righe confidence-0.1 (approvata) e confidence-0.2 nel registro. Fixture d'invarianza: 07560d6.
- **Numeri pubblicati** (`build/real/run.json` del 2/12 12:57Z, controprova del 2/12 mattina):
  - AT, enti con sezione non in regola: **733 confermati**, **1.167 non conformità candidate**;
  - PVL, CIG con violazione: **93.758 confermati**, **253.636 non conformità candidate**.

  I confermati PVL sono più dei 67.308 della scheda perché la controprova è andata avanti dal 1/12 sera (85.045 con la
  regola di allora) e perché D15 conferma anche gli esiti HTTP e di accesso visti KO da casa.
- **Verifica.** `https://visibilita.51-158-36-151.sslip.io/public/site-real/` e `…/verifica.html`.
