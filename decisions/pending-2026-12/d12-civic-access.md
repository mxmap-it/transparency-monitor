# D12 — Accesso civico: scelte da allineare alla specifica pubblica già esistente

- **Stato:** da decidere, ma **riscritta**. La versione del piano (§4, D12 i-vi) chiedeva come nuove alcune scelte già
  fissate altrove, in senso opposto (correzione B del critico). In particolare:
  - la specifica pubblica dell'open data, analisi-spesa-ict `sito/content/progetto/opendata-accesso-civico.md`,
    versione 0.1 del 1/12, #87;
  - la specifica di Accesso Civico Online, `accessociviconline/docs/spec/06-mappatura-enti.md` v0.2.

  Ogni punto qui sotto dice che cosa è già scritto e dove, e chiede solo la scelta che resta.
- **Gap:** FOIA-15, FOIA-16, FOIA-12, PUBLIC-25. **Chi applica:** W1-8, W1-9, W3-3.
  - Le modifiche alle due specifiche toccano altri repository: servono l'ok di Fabio e un commit là.
- **Fonti:**
  - letture del 1/12 sera in `normativa/FOIA-ACCESSO-CIVICO.md`: art. 2 c.9-bis l. 241/90 [V], testo della del. 1310
    all. 1 riscontrato;
  - prove in `normativa/prove/foia/`, spostate da `lavoro/` con SHA256SUMS.

## Che cosa è già deciso e non si chiede

- **Sede dell'open data.** `https://analisi-spesa-ict.mxmap.it/dati/accesso-civico/`, con:
  - `ultimo/enti.json`, `moduli/<sha256>`, `giri/`, `cambiamenti.csv`;
  - decisione di Fabio del 1/12, DECISIONI di analisi-spesa-ict;
  - letta da Accesso Civico Online (ENT-R51).

  Il «D12(vi)» del piano, cioè l'open data in `data/runs/foia-<mese>` di transparency-monitor, sarebbe un **cambio**.
  Qui non lo si propone.
- **Natura degli elementi.** Ufficio e recapiti non pubblicati = violazione; registro assente = raccomandazione non
  seguita, contata a parte (stessa decisione).
- **Confidenza per campo.** Accesso Civico Online usa un campo solo con confidenza ≥ 0,7 e un dato di meno di 90
  giorni (ENT-R52). È un vincolo del contratto, non una scelta: W1-10 la ricava dal gold set.

## Domanda

Sei punti chiusi, ciascuno con le sue opzioni qui sotto:
- (i) potere sostitutivo;
- (ii) nomi di persona;
- (iii) recapiti;
- (iv) enti dell'art. 2-bis;
- (v) pagine condivise;
- (vi) modello linguistico.

## Opzioni

### (i) Potere sostitutivo assente nella pagina dell'accesso civico

- **Che cosa dicono le fonti.**
  - La specifica pubblica 0.1 (§2) dice «**violazione**».
  - La scheda normativa e la misura lo trattano come elemento mancante (`missing_elements`).
  - La lettura del 1/12 sera dell'art. 2 c.9-bis l. 241/90 [V] dice che l'obbligo è **di legge**, che riguarda «il
    soggetto o l'unità organizzativa» e che sta in una tabella per procedimento collegata dalla home, non
    necessariamente nella pagina dell'accesso civico.
- **Opzioni.**
  - **A.** Violazione solo se il potere sostitutivo manca **sia** nella pagina dell'accesso civico **sia** nel
    collegamento dalla home o nella tabella dei procedimenti. Finché la misura legge solo la prima pagina resta
    elemento mancante, contato a parte. La specifica pubblica 0.2 si corregge così.
  - **B.** Violazione se manca nella pagina dell'accesso civico, come dice la specifica 0.1: la misura cambia.
  - **C.** Mai violazione.
- **Proposta:** A. È l'unica lettura che non accusa un ente che pubblica il dato dove la legge lo colloca.

### (ii) Nomi di persona nell'open data

- **Che cosa dicono le fonti.**
  - Lo schema 1.0 della specifica pubblica ha `rpct_nome` e `potere_sostitutivo_nome`.
  - Accesso Civico Online ENT-R41 vuole **solo ruolo e recapito istituzionale**, senza colonne `*_nome`.
  - Lo schema interno `schemas/civic_access/1.0` di W1-9 e l'export `civic_access_aco/1.0` non hanno nomi.
  - La regola del progetto del 1/12 sera (`core/privacy.py`) dice: in pubblico solo aggregati, o nome e iniziale del
    cognome.
  - La legge basta con l'unità organizzativa.
- **Opzioni.**
  - **A.** Nessun nome: solo ruolo e recapito istituzionale. Specifica pubblica 0.2 senza `*_nome`.
  - **B.** Nome come pubblicato dall'ente.
  - **C.** Nome e iniziale del cognome.
- **Proposta:** A.

### (iii) Recapiti richiesti per dire «conforme»

- **Che cosa dicono le fonti.** La del. 1310 all. 1 [V] chiede «recapiti telefonici **e** caselle di posta
  elettronica istituzionale».
- **Opzioni.**
  - **A.** Bastano PEC o email: il telefono si registra e, se manca, è un elemento mancante. È una lettura indulgente,
    dichiarata, e il conteggio è per difetto.
  - **B.** Servono sia il telefono sia la posta, alla lettera.
- **Proposta:** A.

### (iv) Enti dell'art. 2-bis d.lgs. 33/2013 (società e enti di diritto privato in controllo pubblico)

- **Opzioni.**
  - **A.** Inclusi come strato a parte, con esito «non verificabile» finché la del. ANAC 1134/2017 («in quanto
    compatibile») non è archiviata e letta.
  - **B.** Esclusi.
- **Proposta:** A.

### (v) Pagine condivise (Difesa ×3, MiC ×5, FOIA-16)

- **Opzioni.**
  - **A.** Se un istituto rinvia alla pagina del ministero, l'eventuale omissione si attribuisce al **titolare** della
    pagina, e l'istituto è «rinvio al titolare».
  - **B.** L'omissione si conta su ciascun ente.
- **Proposta:** A, coerente con l'aggregazione degli uffici del 1/12.

### (vi) Estrazione con modello linguistico promessa dalla specifica pubblica (§5.2)

- **Che cosa dicono le fonti.** Nessun pacchetto la fa.
- **Opzioni.**
  - **A.** Si fa un pacchetto W1-8b, con queste regole:
    - solo pagine salvate;
    - modello e prompt registrati;
    - origine `llm` per campo;
    - confidenza al massimo 0,6, sotto la soglia 0,7 di Accesso Civico Online, finché il gold set non la misura. Così
      un valore trovato solo dal modello non instrada mai da solo (ENT-R31).
  - **B.** La specifica 0.2 toglie il modello linguistico: solo regole.
- **Proposta:** A.

## Proposta

**A per tutti i punti.**
- **Con le specifiche.** Le specifiche pubbliche si aggiornano alla 0.2 con le stesse scelte, nello stesso giro:
  - togliere `*_nome`;
  - potere sostitutivo come al punto (i);
  - togliere la nota «[da verificare] il testo esatto delle righe dell'allegato 1»: il testo è riscontrato il 1/12
    sera.
- **Con la pubblicazione.** L'open data si pubblica solo con precisione della «violazione» ≥ 95% sul gold set e richiamo
  sull'«ufficio pubblicato» ≥ 85% (criteri di chiusura di W3-3).

## Numeri

**Pilota del 1/12** (200 enti, `docs/FOIA-PILOT.md`).

| esito | enti |
|---|---:|
| conformi | 36 |
| ufficio non indicato | 79 |
| non trovato | 57 |
| non decidibile | 28 |

- **Elemento mancante più frequente:** potere sostitutivo, 94 enti. È il numero che (i) sposta.
- **Verifica a mano.** Precisione della «violazione» circa 4 su 10 nell'analisi dei gap. Richiamo sull'«ufficio
  pubblicato» 8 su 14.

**Universo.** Fonte: `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z.
- 10.215 enti con sezione AT misurata, cioè 23.895 − 13.680 non misurati.
- Sono la base di un giro completo.
- Il FOIA non entra in `run.json`: è isolato dal Monitor.

## Se Fabio approva

- W1-8 e W1-9 adeguano regole ed export.
- Con l'ok di Fabio, un commit in analisi-spesa-ict porta la specifica alla 0.2.
- Accesso Civico Online non cambia: è già allineato su (ii).
