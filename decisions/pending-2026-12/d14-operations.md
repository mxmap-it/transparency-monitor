# D14 — Operatività: token per le release, backup, User-Agent, tunnel vecchio, seconda origine

- **Stato:** deciso il 7/12 (`decisions/fabio-answers-2026-12-07.md`, seconda risposta).
- **Correzione del piano.** Il punto (i) del piano diceva «non blocca»: è falso (correzione C del critico), vedi sotto.
- **Gap:** PUBLIC-08, OPS-19, OPS-24, OPS-25, OPS-21 (VPNGate), PUBLIC-10. **Chi applica:** W3-6, W2-7, W1-11.

## Domanda

Sei punti, sì o no.

- **(i)** Un **token GitHub fine-grained** con solo `contents: write` su `mxmap-it/transparency-monitor`, per creare
  le release con gli allegati dei run. Va conservato per l'utente mxmap.it, non in git.
- **(ii)** Un **backup notturno di `lavoro/`** su `secondario`, con 14 giorni di conservazione.
  - Contenuto: copie `.backup` degli sqlite più le prove.
  - Va detto che contiene l'IP di casa.
  - Va lanciato a mano o con una riga cron, da decidere qui.
- **(iii)** Il **nuovo User-Agent** `transparency-monitor/1.3 (+https://github.com/mxmap-it/transparency-monitor)` si
  adotta **solo all'inizio del ciclo di gennaio (W3)**. Le passate di conferma di W1-2 e W1-3 usano lo stesso client e
  lo stesso UA della prima misura (`visibilita-pa/1.2`), perché i WAF filtrano anche per UA.
- **(iv)** Togliere il task pianificato `tunnel.ps1` dal PC vecchio, se la verifica del 2/12 (W1-1) lo trova ancora
  attivo.
- **(v)** Niente VPNGate; Tor solo per la diagnosi.
- **(vi)** Una nota nel README del repository archivio sulla versione 0.1 di indicepa-expand-extension. Serve togliere
  per poco l'archiviazione del repository.

## Opzioni

- **A.** Sì a tutti i punti.
- **B.** (i) no: i file del run si dividono sotto i 50 MB e stanno in git; si cambia `data/README.md` («i file grandi
  sono allegati alla release»). Gli altri punti sì.
- **C.** (ii) no: nessun backup fuori dal server.

## Proposta

**A.**

## Perché (i) blocca

- **Dove vanno i file grandi.** `data/README.md` e STATE (1/12) dicono che i file grandi del run vanno come allegati
  della release GitHub con il nome del run.
- **Quanto pesa il file più grande.** `lavoro/release/2026-11/runs/pvl-level1-2026-11/level1.csv.gz` pesa **89.549.362
  byte** (89,5 MB, 24/11).
- **Perché supererà il limite.** W1-11 aggiunge 5 colonne e la tabella `cig_url`, con circa 3,5 milioni di righe:
  supererà il limite di 100 MB per file di GitHub.
- **Senza token.** W2-7 non può pubblicare i dataset, a meno di B.
- **Chi può creare release oggi.** Nessuno, per il progetto: l'utente mxmap.it non ha credenziali `gh` (`gh auth
  status`: «You are not logged into any GitHub hosts», verificato il 1/12 alle 23:1x).
- **Che cosa non si usa.** **Non si usa il `gh` dell'utente ubuntu**: è il login personale di Fabio.

## Numeri

| voce | valore | fonte |
|---|---:|---|
| file più grande di un run pronto | 89.549.362 byte | `lavoro/release/2026-11/runs/pvl-level1-2026-11/level1.csv.gz` |
| secondo file per grandezza | 63.118.778 byte | `…/pvl-level0-2026-11/cig_level0.parquet` |
| peso di `lavoro/` | 9,3 GB (`du -sh`, 1/12 alle 23:1x; il piano diceva 5,1 GB) | server |
| tag `run/<id>` nel repository `transparency-monitor` | 0 (`git ls-remote --tags origin` vuoto, 1/12 alle 23:2x) | PUBLIC-09 |

**Base delle misure che le passate di conferma devono ripetere uguali.** Fonte: `build/real/run.json`, run
`2026-11-review`, generato il 2026-12-01T22:10:21Z.
- 597.420 URL PVL al livello 1;
- 13.407 sezioni AT;
- 25.756 verdetti della controprova, con 10.764 URL ancora in coda.

## Se Fabio approva

- W3-6 configura il token per mxmap.it, pubblica le release con gli allegati e lo sha256 nel manifest, e prepara il
  backup con la verifica sha256 di un ripristino.
- Il nuovo UA entra con una riga di registro in METODO all'inizio del ciclo.
- Per (iv) serve un'azione di Fabio sul PC di casa.
