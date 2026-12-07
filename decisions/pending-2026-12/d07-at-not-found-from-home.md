# D7 — «Sezione AT non trovata dalla home»: dato o violazione, e con quale persistenza

- **Stato:** deciso il 7/12: violazione dopo un imbuto di conferma sui negativi (`decisions/fabio-answers-2026-12-07.md`). Questa scheda prepara AT-14. Prima della decisione la classe `at_missing` restava «non misurata» finché Fabio non
  decide (`decisions/at-discovery-funnel-2026-12-01.md`, «Mai una violazione»).
- **Gap:** AT-14. **Chi applica:** W2-3 (ricontrollo a 3 giorni), W2-2 (Monitor), W3-5 (regole).
- **Fonti:**
  - METODO at-discovery-0.2 e regola dei 3 giorni (1.3.0);
  - analisi-spesa-ict #85, pagina «Indisponibilità persistente» v0.5, §3: ≥ 3 prove negative, prima e ultima a ≥ 7
    giorni, due origini, almeno una in orario d'ufficio, tutte le identità oneste, sia l'URL ANAC sia la home IPA.

## Domanda

Due punti.

- **(a)** Dopo L0-L5 e il ricontrollo, «sezione AT non trovata dalla home» resta un **dato** di navigabilità e non una
  violazione, fino a fine giro, quando si decide sui conteggi? Sì o no?
- **(b)** Per «home irraggiungibile» quale soglia di persistenza vale?
  - La regola dei 3 giorni UTC di METODO 1.3.0.
  - La soglia di #85: 3 prove in ≥ 7 giorni, due origini, una in orario d'ufficio.

## Opzioni

- **A.** (a) sì; (b) regola dei 3 giorni, con la differenza da #85 dichiarata in METODO.
- **B.** (a) sì; (b) soglia di #85 per «home irraggiungibile», regola dei 3 giorni per gli altri esiti di rete.
- **C.** (a) no: «non trovata dopo L5» è subito una violazione (artt. 9 e 10 d.lgs. 33/2013).

## Proposta

**B.**
- **Perché (a).** Il pilota mostra che una parte dei «non trovati» sono limiti del crawler: tedesco, iframe, pagine
  segnaposto (METODO at-discovery-0.2, precisione «non raggiungibile» 3 su 7 certi).
- **Perché la soglia di #85 in (b).** È più severa, è già pubblica come proposta in analisi-spesa-ict, e un solo
  progetto non deve avere due regole diverse per lo stesso fatto. La differenza va comunque scritta in METODO
  (correzione B del critico).

## Numeri

**Monitor.** Fonte: `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z.

| | valore |
|---|---:|
| classe `at_missing` | `count: null`, «non misurata» |
| enti con verdetto `no_live_section` (nessuna sezione viva nella mappa di novembre) | 556 |
| enti AT non misurati | 13.680 |

**Imbuto `full-2026-12`, in corso.**
- **Fonte.** Log `lavoro/at-discovery/full-2026-12.log`, alle 2026-12-01T22:10:44Z.
- **Avanzamento.** 2.286 enti su 23.813.

| esito | enti |
|---|---:|
| trovata dalla home | 1.146 |
| senza URL della home | 1.110 |
| non trovata dalla home | 15 |
| home irraggiungibile | 9 |
| trovata ma non collegata | 6 |

**Pilota 0.2** (180 enti).

| esito | enti |
|---|---:|
| trovata dalla home | 154 |
| home irraggiungibile | 16 |
| non raggiungibile dalla home | 7 |
| CAPTCHA | 2 |
| non collegata | 1 |
| coda L5 | 18 |

## Se Fabio approva

- W2-3 ricontrolla `home_unreachable` e `not_found_from_home` con la soglia scelta, in giorni diversi.
- W2-2 mostra il dato nella scheda dell'ente senza contarlo tra le violazioni.
- La decisione sui conteggi si prende a fine giro, con i numeri.
