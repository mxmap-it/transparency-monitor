# D2 — C1-bis e C1 nei totali

- **Stato:** **deciso il 2/12: doppia statistica con la proposta A** (`decisions/fabio-answers-2026-12-02.md`): C1-bis e
  C1 contano solo come non conformità candidate dello stato per CIG; esenti, non decidibili e difetto di sistema sono
  una riga informativa. Applicazione qui sotto.
- **Gap:** PVL-02, PUBLIC-01. **Chi applica:** W1-4 (stato per CIG), W2-1 (Monitor), W3-5 (regole).
- **Fonti:**
  - `decisions/pvl-0.2.md`: stati di esenzione proposti, nessuno applicato;
  - `normativa/ESENZIONI-PVL.md`;
  - decisione del 5/11: validazione giuridica a fine analisi, R2.5;
  - decisione del 18/11: pagine pubbliche con stati «proposti».

## Domanda

Nel totale «CIG con violazione» entrano **solo** le `candidate_non_compliance` del cubo esenzioni? Esenti per
interpretazione, non decidibili e difetto di sistema restano righe informative, fuori dal totale, fino alla validazione
R2.5. Sì o no?

## Opzioni

- **A.** Sì. Nel totale vanno solo le candidate. Prima di ogni uso verso un ente serve la verifica a campione A4 (W1-4).
- **B.** No. C1-bis e C1 grezzi restano nel totale, come oggi, marcati «proposti».
- **C.** C1-bis e C1 escono da ogni totale fino alla validazione R2.5 e si mostrano solo nella pagina Esenzioni.

## Proposta

**A.**
- **Il problema di oggi.** Il totale pubblico somma 756.168 CIG che le nostre stesse analisi spiegano in gran parte
  come esenti o non decidibili.
- **Chi contesta avrebbe ragione.** Basta rispondere «è un ordinativo da convenzione Consip» per smontare il dato
  (pvl-0.2, D1).
- **La base di legge si rafforza, ma solo per una parte di B1.** L'art. 111 c.3 d.lgs. 36/2023 (`normativa/PVL.md`
  §4) esenta dall'avviso per singolo appalto solo gli appalti basati su un accordo quadro concluso ai sensi
  dell'art. 59, nel regime degli avvisi degli artt. 84-85 richiamato dal c.1. Anche per loro resta dovuto l'avviso
  trimestrale raggruppato, che il mirror per CIG non mostra.
  - Nel mirror questa quota vale circa **111.310 CIG di B1 su 468.980** (23,7%; 106.521 nel perimetro): padre
    classificato accordo quadro, del nuovo codice, con lotto ≥ 140.000 €. La soglia è approssimata per eccesso; una
    parte dei 115.763 CIG con padre non determinabile può aggiungersi. Fonte: `d11-b1-parent-split.csv` (D11).
  - L'ordinativo da convenzione Consip, cioè l'esempio sopra, **non** rientra: le convenzioni (art. 26 l. 488/1999,
    113.878 CIG di B1) restano [I], come il sotto soglia e gli accordi quadro del codice precedente.

## Numeri

**Monitor.** Fonte: `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z. Perimetro di
23.895 enti, 3.555.257 CIG.

| voce | CIG |
|---|---:|
| C1-bis grezzi (`c1bis_missing`) | 619.241 |
| C1 grezzi (`c1_missing`) | 136.927 |
| **somma nei totali di oggi** | **756.168 su 895.745 (84,4%)** |

**Cubo esenzioni.** Fonte: `products/pvl/exemptions.py`, uscite del 5/11. Copre tutto il mirror: 796.826 CIG C1-bis
più C1.

| stato proposto | CIG | quota |
|---|---:|---:|
| esente per interpretazione [I] | 487.084 | 61,1% |
| non decidibile | 119.374 | 15,0% |
| difetto di sistema (avvio PCP) | 76.064 | 9,5% |
| **non conformità candidata** | **114.304** | 14,3% |

**Cubo esenzioni nel perimetro del Monitor.** Fonte: `esiti/pvl-exemptions/2026-12-01/` (W1-4, 1/12 sera,
`cig_status.parquet` con `entity_id`). Nel perimetro ci sono 756.168 CIG C1-bis più C1, gli stessi del Monitor.

| stato proposto | tutto il mirror | nel perimetro | fuori dal perimetro |
|---|---:|---:|---:|
| esente per interpretazione [I] | 487.084 | 467.287 | 19.797 |
| non decidibile | 119.374 | 109.051 | 10.323 |
| difetto di sistema | 76.064 | 72.019 | 4.045 |
| **non conformità candidata** | **114.304** | **107.811** | 6.493 |
| totale | 796.826 | 756.168 | 40.658 |

I 40.658 CIG fuori dal perimetro riguardano tutti i C1-bis e C1 del mirror, non le sole candidate: delle candidate,
fuori dal perimetro ce ne sono 6.493.

**Effetto di A da sola sul totale PVL di oggi.** Il totale scende da 895.745 a **247.388**, cioè
895.745 − 756.168 + 107.811. Il numero è esatto per il perimetro, non più un tetto. Comprende livelli di confidenza
diversi:
- 67.308 C2/C3 `confirmed`;
- 69.472 C2/C3 `candidate`, con la controprova da casa in corso;
- 107.811 C1-bis e C1 candidate e 2.797 link scritti male (host interno 2.227, refuso 356, .gov.it scaduto 214),
  tutti `measured`.

**Effetto di A insieme a D1-A.** Con D1-A nei numeri di testa vanno solo i `confirmed`. C1-bis e C1 sono `measured`,
quindi D2 non cambia la testa: cambia la riga separata dei `measured`.

| riga in pagina | oggi | con D1-A e D2-A |
|---|---:|---:|
| **testa: CIG con violazione confermata** | 895.745 (tutti i livelli sommati) | **67.308** |
| riga `measured`: C1-bis e C1 | 756.168 grezzi | **107.811** candidate |
| riga `measured`: link scritti male | 2.797 | 2.797 |
| riga `candidate`: C2/C3 in attesa della controprova | 69.472 | 69.472 |
| riga informativa: esenti, non decidibili, difetto di sistema (non sono violazioni) | — | 648.357 |
| somma delle righe di violazione | 895.745 | 247.388 |

Delle 107.811 candidate nel perimetro, 45.702 sono B6 (procedura con bando). La verifica A4 di W1-4 (rifatta il 2/12,
`exemptions-0.2.1`) non trova spiegazioni nel solo mirror per 1 B6 su 31; altri 21 sono senza esito e il mirror non li
decide (limite alto 22 su 31), quindi la riga può ancora cambiare con D5. Sull'universo delle 114.304 candidate la
quota senza spiegazione è fra il 54,6% e l'82,2% (stima stratificata), non il 64,9% grezzo del 1/12.

La risposta rapida «D1 A · D2 A» dà quindi questa pagina: 67.308 in testa, 180.080 (107.811 + 2.797 + 69.472) in
righe separate, mai sommate alla testa.

## Già deciso

- Gli stati restano «proposti» fino al giurista (5/11).
- Le pagine pubbliche li mostrano come tali (18/11; REVIEW §7.3, «Non validato: stati proposti»).

## Se Fabio approva

- Lo stato per CIG c'è già: W1-4 l'ha prodotto il 1/12 sera (`esiti/pvl-exemptions/2026-12-01/cig_status.parquet`).
  **È già pubblico**: è nel repository pubblico dal commit `b14e48c`, con il CF dell'ente, lo stato proposto e
  `in_perimeter` di 796.826 CIG; lo stesso vale per `a4_sample.csv`. STATE del 6/11 voleva i dati per ente e per CIG
  solo sul server fino alla validazione di R1-R8; la decisione del 1/12 sera riguarda le pagine di `build/`. La storia
  non è stata riscritta. Con D2 va deciso anche se tenerli nel repository o toglierli dal ramo.
- W2-1 cambia il totale del Monitor e aggiunge la riga informativa con esenti, non decidibili e difetto di sistema.
- W3-5 aggiunge la riga di registro in METODO e ricalcola i numeri.

## Applicazione (2/12)

- **Codice.** Commit 34917c4, `tools/make_real_data.py` (`load_exemptions`, `c1_info`), ingresso
  `esiti/pvl-exemptions/2026-12-01/cig_status.parquet`. METODO, sezione «Scala di confidenza e doppia statistica».
- **Numeri nel Monitor.** 107.811 candidate (C1-bis 59.114, C1 48.697) su 756.168 letture; 648.357 esenti per
  interpretazione (467.287), non decidibili (109.051) o difetto di sistema (72.019), mostrati come righe informative.
  Esattamente i numeri della scheda.
- **Ancora aperto.** Se tenere `cig_status.parquet` e `a4_sample.csv` nel repository (sezione «Se Fabio approva»): non
  toccato.
