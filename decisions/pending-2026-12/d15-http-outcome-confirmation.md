# D15 — Esiti HTTP «indipendenti dall'origine»: confermati dal server o solo da casa?

- **Stato:** da decidere. È una domanda nuova, aggiunta dal critico del piano, correzione A.
- **Il conflitto.** Il piano (PVL-01, W1-3, W2-1) rendeva «confirmed» questi URL con un secondo passaggio dal server.
  Questo contraddice la decisione di Fabio del 1/12: «confermato solo dopo la controprova da casa, ovunque»,
  con l'unica eccezione scritta per il TLS (REVIEW §7.1).
- **Finché Fabio non decide**, gli URL restano «candidato».
- **Gap:** PVL-01, PUBLIC-14, PVL-16, PVL-M2. **Chi applica:** W1-3, W2-1, W1-1 (controprova).

## Domanda

Gli URL PVL con un esito HTTP che non dipende dall'origine diventano «confirmed» con un secondo passaggio dal server in
≥ 3 giorni UTC, come eccezione scritta accanto al TLS? Sono esiti come 404, login richiesto, redirect e soft-404.
Oppure entrano nella controprova da casa come tutti gli altri KO?

## Opzioni

- **A.** Nessuna eccezione. Entrano nella controprova da casa:
  - con una fonte propria `pvl-level1-http`;
  - con il campione già approvato da Fabio il 24/11, 2 URL per host;
  - l'esito del campione vale per l'host, con la stessa regola di oggi.
- **B.** Eccezione scritta, come il TLS: un 404 o un login sono uguali da ogni IP. Basta il secondo passaggio dal
  server.

## Proposta

**A.**
- **Coerenza.** Tiene una sola regola per tutti i C2/C3, quella del 1/12.
- **Costo contenuto.** Il campione per host limita le richieste da casa ai 2 URL per host già approvati.
- **Perché B è rischiosa.** Alcuni «404» e «login» sono risposte del WAF al datacenter, non della pagina: si è visto
  con la Difesa e con Seeweb. Se Fabio sceglie B, va scritta come eccezione in METODO, con la lista degli esiti ammessi.

## Numeri

**Monitor.** Fonte: `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z.

| voce | valore |
|---|---:|
| CIG `unreachable_pending`, fuori dai totali (KO HTTP o di accesso mai confermati) | 115.228 |
| CIG C2/C3 confermati | 67.308 |
| CIG candidati | 69.472 |

**Analisi dei gap del 1/12**, verificata (piano §2, dettaglio di PVL-01):
- 32.111 URL HTTP o di accesso mai confermati;
- di questi, 24.155 hanno un esito indipendente dall'origine e 6.450 un esito di accesso;
- 1.534 sono KO anche da casa e possono diventare confirmed;
- circa 750 URL `not_reproduced` sono contati «ok» nonostante un esito finale KO.

## Se Fabio approva

- W1-1 mette i 24.155 URL in coda alla controprova con la fonte `pvl-level1-http`, dopo la coda attuale e nel tetto
  notturno di D8(g).
- W1-3 e W2-1 li contano come candidate fino al verdetto.
- Con B, la riga di eccezione va in METODO nello stesso commit del codice.
