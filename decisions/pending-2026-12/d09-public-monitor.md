# D9 — Monitor pubblico

- **Stato:** **deciso il 2/12: noindex tolto, tutte le pagine pubbliche** (`decisions/fabio-answers-2026-12-02.md`).
  Header Caddy tolto il 2/12 (backup `/etc/caddy/Caddyfile.bak-20261202-index`); meta dei generatori tolti nel commit
  34917c4. (b) nome e dominio restano quelli provvisori finché Fabio non dice altro; (c) `/public/site` resta pubblico
  con l'etichetta «dati finti». Applicazione qui sotto.
- **Decisione registrata.** Fabio, 1/12 sera: **«rendi tutto senza password»** e **«pubblica site-real»**. Il
  registro è `decisions/publication-2026-12-01.md` (commit 80cdfc4, 1/12 23:28), a cura del pacchetto della
  pubblicazione. Questa scheda ne tiene traccia fra le decisioni pendenti per i punti che restano aperti.
- **Che cosa supera.** Questa decisione supera la regola del 18/11 (`decisions/publication-2026-11-18.md`): «il resto
  del cruscotto resta protetto da password». Il Transparency Monitor sui dati veri diventa pubblico.
- **Che cosa resta da decidere.** Il noindex, il nome e il dominio, il sito con dati finti.
- **Gap:** AT-11, PUBLIC-03, PUBLIC-26, PUBLIC-28. **Chi applica:** il pacchetto della pubblicazione (Caddy e hub
  fatti il 1/12 sera) e W3-4.

## Stato dell'applicazione (verificato il 2/12 alle 00:05)

È lavoro di un altro pacchetto: qui si registra, non si tocca.

- **Codice.** Commit e03908b (1/12, 23:09), «pubblicazione senza password, codice»:
  - `core/privacy.py`: niente nomi di persona né IP di casa (la regola sulle denominazioni è revocata da Fabio il
    2/12: le denominazioni degli enti restano quelle delle fonti; resta l'IP di casa mascherato);
  - indice `/public/` con `site-real` come prima voce;
  - diciture «interna» tolte.
- **Decisione.** `decisions/publication-2026-12-01.md` è nel repository dal commit 80cdfc4 (1/12, 23:28). Alle 23:19
  questa scheda lo dava ancora mancante.
- **Server.** La password è tolta:
  - la radice `https://visibilita.51-158-36-151.sslip.io/` risponde **200** (alle 23:19 rispondeva 401);
  - `/public/site-real/` e `/public/exemptions.html` rispondono **200**.
- **Noindex: resta**, come vuole la decisione del 1/12 («finché Fabio non decide sull'indicizzazione»):
  - header `X-Robots-Tag: noindex, nofollow` (Caddy);
  - `<meta name="robots" content="noindex">` nelle pagine (`dashboards/build.py`).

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
| CIG con violazione PVL | 895.745 | 67.308 confermati in testa; 180.080 in righe separate: 107.811 C1-bis/C1 candidate, 2.797 link scritti male, 69.472 C2/C3 in attesa della controprova (D2) |
| enti AT non in regola | 1.900 | 733 confermati |
| enti nel Monitor | 23.895 | 23.895 |

## Se Fabio approva

- Caddy e hub sono già completi (pacchetto della pubblicazione, 1/12 sera).
- W3-4 toglie il noindex dopo D1 e D2, con la verifica a 390 e 1440 px.
- Il registro della decisione sta in `decisions/publication-2026-12-01.md`, a cura di quel pacchetto.

## Applicazione (2/12)

- **Generatori senza `<meta name="robots" content="noindex">`:** `dashboards/build.py`, `tools/build_hub.py`,
  `dashboards/pvl_level1.py`, `dashboards/foia.py`, `tools/residential/countercheck.py` (report),
  `tools/indicepa_expand/build_dashboard.py` e il rapporto statico `docs/web/monitoraggio-2026-11-07.html`.
- **build/ ricostruita:** `site-real` (da zero), `site`, `pvl-level1`, `foia`, `residential`, `indicepa-expand`,
  hub. Nessuna pagina di `build/` porta più il meta noindex (controllo con `grep -rl` dopo il build).
- **Ordine.** D1 e D2 applicati prima, nello stesso giro: i numeri di testa sono quelli a due cifre.
