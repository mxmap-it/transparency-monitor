# D6 — Ricerca interna AT: si può usare il modulo di ricerca del sito?

- **Stato:** deciso il 7/12: A (`decisions/fabio-answers-2026-12-07.md`).
- **Gap:** AT-20. **Chi applica:** W3-5.
- **Fonti:**
  - SPECIFICA §5.3: tre accessi per ogni sezione (home, ricerca interna, URL diretti); il confronto delle vie è un esito.
  - METODO 1.2.1: «ricerca interna valutata solo su pagine accettate», usata nel pilota della 1.2.x.
  - `decisions/at-discovery-funnel-2026-12-01.md`, scelta 2: «Niente ricerca interna nell'imbuto», perché invia un
    modulo.
  - AGENTS.md: niente CAPTCHA, niente login.

## Domanda

La ricerca interna del sito è ammessa? Le condizioni sono:
- un solo invio del modulo di ricerca per ente, in GET, senza login e senza CAPTCHA;
- la query è un CIG reale dell'ente;
- solo su pagine già accettate;
- è una via a sé, separata dai livelli dell'imbuto.

Sì o no?

## Opzioni

- **A.** Ammessa alle condizioni sopra. Il risultato è un esito (la ricerca c'è, funziona, trova il CIG) e alimenta
  `paths_agree`.
- **B.** Non ammessa. Si toglie il secondo accesso da SPECIFICA §5.3 e `paths_agree` confronta solo la home e gli URL
  L.190/ANAC.

## Proposta

**A.**
- **Che cosa fa.** Una GET con una parola di ricerca è ciò che fa un cittadino. Non è un login né un modulo che crea
  qualcosa.
- **Precedente.** La 1.2.x lo faceva già, solo su pagine accettate.
- **Costo.** Al più una richiesta per ente, con il ritmo condiviso di ≥ 5 s per IP.
- **Con B.** La promessa della SPECIFICA (tre accessi confrontati) cade e va riscritta.

## Numeri

Fonte: `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z.

| | enti |
|---|---:|
| `at.search` = «non misurata» | 23.895 su 23.895 |
| `at.paths_agree` = «non misurate» | 23.895 su 23.895 |
| enti con almeno una sezione AT misurata (dove la ricerca si potrebbe provare) | 10.215 (23.895 − 13.680 non misurati) |
| sezioni AT nella mappa, per via di scoperta | 13.407: link PVL 13.321, home 82, redirect 2, L.190 2 |

Costo stimato di A: circa 10.215 richieste GET dal server, una per ente, nel ritmo condiviso. Niente tunnel di casa.

## Se Fabio approva

- W3-5 aggiunge la via `internal_search` con test su fixture salvate e popola `search` e `paths_agree`.
- La riga di registro va in METODO.
- Con B, SPECIFICA §5.3 si corregge nello stesso commit.
