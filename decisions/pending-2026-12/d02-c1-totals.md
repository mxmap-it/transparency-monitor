# D2 — C1-bis e C1 nei totali

- **Stato:** da decidere.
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
- **La base di legge si rafforza.** Le letture del 1/12 sera danno base [V] all'esenzione per CIG dei contratti
  attuativi di accordo quadro ex art. 59: art. 111 c.3 d.lgs. 36/2023 (`normativa/PVL.md` §4).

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

**Effetto di A sul totale PVL di oggi.** Il totale scende da 895.745 a **≤ 253.881**, cioè 895.745 − 756.168 +
114.304.
- È un tetto, non il numero esatto: le 114.304 candidate contano tutto il mirror, compresi 40.658 CIG di stazioni
  appaltanti fuori dal perimetro.
- Il numero esatto per il perimetro richiede `cig_status.parquet` con `entity_id`, lavoro di W1-4.

## Già deciso

- Gli stati restano «proposti» fino al giurista (5/11).
- Le pagine pubbliche li mostrano come tali (18/11; REVIEW §7.3, «Non validato: stati proposti»).

## Se Fabio approva

- W1-4 produce lo stato per CIG.
- W2-1 cambia il totale del Monitor e aggiunge la riga informativa con esenti, non decidibili e difetto di sistema.
- W3-5 aggiunge la riga di registro in METODO e ricalcola i numeri.
