# D9 — Monitor pubblico

- **Stato:** già deciso in gran parte.
- **Decisione da registrare.** Fabio, 1/12 sera:
  - **«rendi tutto senza password»**;
  - **«pubblica site-real»**.
- **Che cosa supera.** Questa decisione supera la regola del 18/11 (`decisions/publication-2026-11-18.md`): «il resto
  del cruscotto resta protetto da password». Il Transparency Monitor sui dati veri diventa pubblico.
- **Che cosa resta da decidere.** Il noindex, il nome e il dominio, il sito con dati finti.
- **Gap:** AT-11, PUBLIC-03, PUBLIC-26, PUBLIC-28. **Chi applica:** il pacchetto della pubblicazione (in corso) e W3-4.

## Stato dell'applicazione alle 23:19 del 1/12

È lavoro di un altro pacchetto: qui si registra, non si tocca.

- **Commit e03908b** (1/12, 23:09), «pubblicazione senza password, codice»:
  - `core/privacy.py`: niente nomi di persona né IP di casa;
  - indice `/public/` con `site-real` come prima voce;
  - diciture «interna» tolte.
- **Documento della decisione.** `decisions/publication-2026-12-01.md` è citato dal codice (`tools/build_hub.py`,
  `core/privacy.py`) ma non è ancora nel repository.
- **Server.**
  - `/public/site-real/index.html` risponde **200**: alle 23:05 rispondeva 404, poi l'hub è stato rigenerato.
  - La radice `https://visibilita.51-158-36-151.sslip.io/` risponde ancora **401**: Caddy ha ancora il
    `basicauth`, quindi «tutto senza password» non è ancora applicato sul server.
- **Noindex.** Le pagine hanno ancora l'header `X-Robots-Tag: noindex, nofollow` (Caddy) e
  `<meta name="robots" content="noindex">` (`dashboards/build.py`).

## Domanda

Tre punti, sì o no.

- **(a)** Si toglie il noindex (header Caddy e meta) dalle pagine pubbliche **dopo** che D1 e D2 sono applicate ai
  numeri di testa?
- **(b)** Il nome resta «Transparency Monitor» e il dominio provvisorio resta
  `visibilita.51-158-36-151.sslip.io` fino a nuova decisione?
- **(c)** `/public/site`, il disegno con dati finti, resta pubblico con l'etichetta «dati finti» ma fuori
  dall'indicizzazione?

## Opzioni

- **A.** Sì a tutti e tre, nell'ordine D1 → D2 → noindex tolto.
- **B.** Noindex tolto subito, prima di D1 e D2.
- **C.** Noindex sempre: il Monitor è pubblico ma non indicizzato finché non c'è un dominio definitivo.

## Proposta

**A.**
- **Il problema.** Oggi le pagine pubbliche mostrano come totali 895.745 CIG e 1.900 enti, che sommano measured,
  candidate e C1-bis/C1 grezzi (D1, D2).
- **Il rischio.** Indicizzare quei numeri li fa circolare senza il contesto delle righe separate.
- **La conseguenza.** Il noindex va tolto quando i numeri di testa sono quelli confermati.

## Numeri

Fonte: `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z. È l'ingresso di `site-real`.

| numero di testa | oggi | con D1 e D2 |
|---|---:|---:|
| CIG con violazione PVL | 895.745 | 67.308 confermati, più la riga delle candidate C1-bis/C1 (≤ 114.304, W1-4) |
| enti AT non in regola | 1.900 | 733 confermati |
| enti nel Monitor | 23.895 | 23.895 |

## Se Fabio approva

- Il pacchetto della pubblicazione completa Caddy e hub.
- W3-4 toglie il noindex dopo D1 e D2, con la verifica a 390 e 1440 px.
- Il registro della decisione sta in `decisions/publication-2026-12-01.md`, a cura di quel pacchetto. Questa scheda ne
  tiene traccia fra le decisioni pendenti.
