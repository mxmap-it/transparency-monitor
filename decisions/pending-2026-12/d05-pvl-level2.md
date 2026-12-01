# D5 — Livello 2 PVL: C5 (link generico) e C6 (documenti presenti)

- **Stato:** da decidere.
- **Gap:** PVL-07. **Chi applica:** W1-6 (preparazione), W3-5 (C5 statica e giro L2).
- **Fonti:**
  - ROADMAP R3.1: scoperta del dedup del 5/11, regola «C5 statica» ⛔ da validare;
  - `normativa/PVL.md` §3: C5 [I], C6 [V];
  - `normativa/PVL.md` §4, art. 88 c.1 letto il 1/12 sera;
  - SPECIFICA §3: prova WARC di C6.

## Domanda

Tre punti, sì o no:

- **(a)** Si approva la regola «C5 statica»? Un link condiviso da gare diverse verso la dashboard generica di ANAC è un
  link generico: C5 [I].
- **(b)** Si approva un passaggio con un modello linguistico sul residuo che le regole non decidono?
  - Lavora solo su pagine già salvate.
  - Modello e prompt sono registrati con la versione del metodo.
  - Un campione umano dichiara il tasso d'errore.
- **(c)** Si approva una soglia per la pubblicazione: nessun C5 o C6 in pubblico sotto il 95% di precisione su un
  campione umano stratificato di almeno 200 casi? Oggi la chiusura di W1-6 non ha una soglia (correzione D del
  critico).

## Opzioni

- **A.** Sì ad (a), (b) e (c).
- **B.** Solo (a) e (c): niente modello linguistico, il residuo resta «non decidibile».
- **C.** Il livello 2 si rinvia al ciclo di gennaio.

## Proposta

**A.**
- **(a) ha base testuale.** Per i bandi l'art. 88 c.1 d.lgs. 36/2023 [V] chiede che l'avviso indichi «il collegamento
  ipertestuale presso il quale i documenti di gara sono accessibili». Una dashboard comune a 63.885 gare non è quel
  collegamento.
- **Resta [I] per esiti e AD.** Per gli avvisi di esito e gli affidamenti diretti l'art. 88 non parla, quindi C5 resta
  [I] e si presenta come «rilievo» (`PVL.md` §3, «Conseguenza di metodo»).
- **(b) è il modo di finire il residuo**, purché misurato.
- **(c) protegge la pagina pubblica.**

## Numeri

| voce | valore | fonte |
|---|---:|---|
| CIG con lo stesso link alla dashboard generica ANAC (anche col segnaposto `?cig=CODICECIG`) | 63.885 | dedup del 5/11, `esiti/pvl-dedup/2026-11-05/`, ROADMAP R3.1 |
| URL distinti con link | 790.436 (790.235 nel perimetro del piano) | dedup del 5/11 |
| classe C5 nel Monitor (`generic`) | `count: null`, «non ancora misurato (livello 2 PVL)» | `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z |
| CIG misurati al livello 2 o 3 | 0 | idem |

Il sito con dati finti mostra C5 e C6 con numeri inventati (PVL-07, PUBLIC-M2). Lo corregge W1-13.

## Se Fabio approva

- W1-6 prepara il livello 2 con la regola statica, il WARC di C6 e il campione umano.
- W3-5 lancia il giro L2 (con D8) e pubblica solo sopra la soglia.
- La riga di registro va in METODO.
