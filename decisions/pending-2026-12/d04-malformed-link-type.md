# D4 — Link PVL malformati: serve solo il nome del tipo

- **Stato:** già deciso nel merito.
  - **Decisione.** Fabio, 1/12: un link PVL scritto male è una violazione con un tipo esplicito, usato ovunque
    (statistiche, dashboard, database, export, PEC ed esposti).
  - **Dove è scritta.** METODO legacy-govit-0.2.
  - **Che cosa resta.** Il nome del quarto tipo e il suo perimetro.
- **Gap:** PVL-M1, PVL-17. **Chi applica:** W1-3, W2-1.
- **Tipi esistenti** (`run.json`, `violation_type`): `invalid_link_internal_host`, `invalid_link_host_typo`,
  `invalid_link_legacy_govit`.

## Domanda

Il quarto tipo si chiama `invalid_link_malformed` (caratteristica C2) e ha un sottotipo `malformed_kind`?

Gli URL con soli spazi nel **percorso** restano fuori: il browser li codifica e li apre. Si rimisurano con la codifica
e diventano violazione solo se non aprono. Sì o no?

## Opzioni

- **A.** `invalid_link_malformed` con `malformed_kind` ∈ {`scheme_invalid`, `scheme_doubled`, `host_invalid_chars`,
  `host_missing`, `concatenated`}. Spazi nel percorso: rimisura con la codifica.
- **B.** Lo stesso nome, senza sottotipi, con dentro anche gli spazi nel percorso.
- **C.** Un altro nome, per esempio `invalid_link_syntax`.

## Proposta

**A.**
- **Perché il sottotipo.** Dice all'ente che cosa correggere (lo schema, l'host, la concatenazione), come
  `tls_subtype` per il TLS.
- **Perché fuori gli spazi nel percorso.** Lì il difetto è del nostro strumento: curl rifiuta l'URL, il browser del
  cittadino lo apre. Chiamarlo violazione sarebbe un falso positivo.

## Numeri

**Conteggio di controllo di W1-16** sul livello 1 di novembre.
- **Ingresso.** `lavoro/pvl-level1/2026-11-pvl/level1.csv`, export del 17/11, 597.420 URL.
- **Righe considerate.** Esiti `tool_error` (2.367), `dns_error` (9.430) e `invalid_url` (3).
- **Unità.** URL distinti, non CIG.
- **Natura.** È una classificazione euristica per dimensionare il tipo. Quella definitiva la fa W1-3 con test.

| `malformed_kind` proposto | URL | esempio |
|---|---:|---|
| `host_invalid_chars` (spazi o virgole nell'host) | 1.772 (tool_error 1.582, dns_error 190) | `http://www.comune di sinsicola.nu.it/`, `https://www.soresa,it/…` |
| `scheme_invalid` | 255 | `htps://…`, `hhtp://…`, `//https//…` |
| `scheme_doubled` | 231 | `http://https//www.tadino.it` |
| `host_missing` | 5 | `https://www/` |
| `concatenated` e altri tool_error (da rivedere a mano) | 54 | `…/garehttps://www.carabinieri.it/…` |
| **totale proposto** | **2.317** | il piano stimava circa 2.250 |
| escluso: spazi nel solo percorso (rimisura con la codifica) | 474 | `…/procedure/codice/2102_verifica ponte` |
| escluso: host senza punto (host interni, già `invalid_link_internal_host` o da tipizzare in W1-3) | 640 | `https://acquisirete/` |

**Altri numeri.**
- **Mirror.** Ci sono anche 477 URL non normalizzabili, pari a 2.981 CIG. Sono il dedup del 5/11, ROADMAP R3.1, già
  «esito C2». Prendono lo stesso tipo.
- **Monitor oggi.** Fonte: `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z.

| tipo | CIG |
|---|---:|
| host interno | 2.227 |
| refuso dell'host | 356 |
| .gov.it scaduto | 214 |
| malformati | nessuna classe |

## Se Fabio approva

- W1-3 tipizza e testa le cinque famiglie e rimisura i 474 URL con la codifica.
- W2-1 porta il tipo nel Monitor, in `run.json` e negli export.
- La riga di registro va in METODO nello stesso commit.
