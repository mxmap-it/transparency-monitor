# T-004 · La mappa AT non legge i siti che Chrome apre (handshake TLS debole, WAF)

- **Aperto:** 7/12/2026, dal ricontrollo at-tls-0.1 (decisione di Fabio: ogni caso che il software sbaglia è un bug
  con un ticket).
- **Collegati:** METODO at-tls-0.1, at-map-0.4; ROADMAP R14.3.

## Problema

La mappa AT misura le sezioni con curl e la verifica del certificato. Due classi di sezioni trovate dall'imbuto
restavano «non misurate» anche se un browser le apre:

1. **Handshake TLS debole.** 178 enti su `ww2.gazzettaamministrativa.it`: il server offre solo DHE con chiave corta,
   OpenSSL 3 rifiuta («dh key too small»), Chrome apre la pagina (200, verificato il 7/12). Recuperati con
   `tools/at/tls_sections.py` (label `at-tls-2026-12`), ma la mappa sbaglia ancora alla prossima misura.
2. **WAF.** 895 enti con sezione trovata a L4 (Chrome vero) e `waf_blocked` alla misura della mappa (curl).

## Correzione

- (1) in `map.py` e `recheck.py`: se l'accesso è `tls_invalid` per handshake (non per certificato), seconda lettura
  con `DEFAULT@SECLEVEL=0` e avviso tecnico `weak_handshake`; il difetto TLS lo decide Chrome (at-tls-0.1).
- (2) misura col browser delle sezioni respinte dal WAF quando l'imbuto le ha trovate con un browser.

## Verifica

Al ricontrollo di gennaio le sezioni di Gazzetta Amministrativa restano misurate senza passare da at-tls; le 895
sezioni WAF hanno una misura.

## Stato (8/12/2026)

- (1) fatto: `map.fetch_page` (at-map-0.4.1), test `test_fetch_page_weak_handshake_retry`; il ricontrollo in corso
  resta col client della prima misura (D14). Le 178 sezioni di dicembre sono già nel Monitor via at-tls-0.1.
- (2) fatto per i dati di dicembre: `tools/at/browser_sections.py` (at-browser-0.1), 717 sezioni con la prova di Chrome
  dell'imbuto. Resta da portare un gradino «Chrome vero» nella scala della mappa per le misure future.
- Collegato: tls-aia-0.2 (PVL), 68 host che curl non verifica e Chrome apre.
