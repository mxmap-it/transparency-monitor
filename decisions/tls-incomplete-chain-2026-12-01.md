# Catena TLS incompleta: avviso tecnico, non violazione (decisione di Fabio, 1/12/2026)

## Il problema

Molti server HTTPS inviano solo il certificato del sito (il «foglio») e non l'intermedio che lo collega a una
autorità radice. Il nostro crawler usa curl, che verifica solo con le radici di sistema: senza l'intermedio la
verifica fallisce («unable to get local issuer certificate», codice curl 60; openssl 20 o 21). Fino al 30/11 questo
esito era `tls_invalid`, cioè:

- nel PVL livello 1, un link **irraggiungibile (C3)**;
- nella mappa AT, una sezione **non viva**.

## Le prove (1/12/2026)

- **openssl.** Comando:
  `openssl s_client -connect www.esercito.difesa.it:443 -servername www.esercito.difesa.it -showcerts`.
  - Il server invia solo il foglio `*.esercito.difesa.it`, emesso da «DigiCert / Thawte TLS RSA CA G1», senza
    intermedio.
  - Esito: `Verify return code: 21 (unable to verify the first certificate)`.
  - Il foglio ha l'estensione Authority Information Access con «CA Issuers - URI:http://cacerts.thawte.com/ThawteTLSRSACAG1.crt».
  - Scaricando quell'intermedio (sha256 `9f452aab…c8f05`) e ripetendo la verifica con le radici di sistema più
    l'intermedio, il codice è `0`.
- **Browser vero.** Chrome condiviso del server, Playwright via CDP, contesto proprio, verso le 13:00 CET.
  - `https://www.esercito.difesa.it/amministrazione-trasparente/index.html` risponde 200 in TLS 1.2, emittente
    «Thawte TLS RSA CA G1», senza meta robots, con il testo della sezione AT.
  - `robots.txt` risponde 200 con `User-agent: *` / `Disallow: /assets/allegati/noindex/`.
  - Il browser completa la catena da solo via AIA.
- **Stesso difetto altrove.** `www.carabinieri.it` ha la catena incompleta, con emittente «DigiCert Global G2 TLS
  RSA SHA256 2020 CA1».
- **Dati di novembre.** Il PVL livello 1 aveva 22.794 URL `tls_invalid` su 764 host, 21.017 dei quali confermati
  con il contenuto leggibile a verifica disattivata. La diagnosi per host è in
  `lavoro/tls-diagnosis-2026-12-01.csv`; i conteggi per sottotipo sono in STATE.md e METODO.

## Perché non è una violazione

- **Il sito è accessibile a chi conta.** Browser e motori di ricerca completano la catena con l'intermedio indicato
  dal certificato stesso (AIA). Il cittadino apre la pagina e il motore la indicizza.
- **Che cosa chiedono le norme.** L'art. 9 c.1 d.lgs. 33/2013 riguarda l'indicizzabilità della sezione AT; l'art.
  85 c.4 d.lgs. 36/2023 e l'art. 27 c.3 riguardano l'accessibilità dei documenti attraverso il collegamento.
  Entrambe sono soddisfatte: la verifica, fatta come la fanno i browser, riesce contro le radici di sistema.
- **Dov'era l'errore.** Il difetto era del nostro strumento, che non faceva il passo che fanno i browser, non del
  sito.

## Perché resta un avviso tecnico

- **Non tutti i client completano la catena.** Molti client automatici e librerie (curl, Python requests, servizi
  di monitoraggio, alcuni lettori di open data) non scaricano l'intermedio via AIA e falliscono.
- **La correzione è banale.** Il gestore del server deve configurare la catena completa.

Per questo il link o la sezione resta raggiungibile, con il segnale `tls_incomplete_chain`, mostrato come «avviso
tecnico».

## Come si applica

- **Codice:** `visibilita_pa/core/tls_aia.py`.
  - `openssl s_client -verify_hostname`; se manca l'emittente (codici 2, 20, 21) si legge l'URL «CA Issuers» del
    foglio.
  - L'intermedio scaricato (DER, PEM o PKCS#7) va in cache in `lavoro/tls-aia-cache/`, con sha256 e URL di origine
    in `index.json`.
  - La verifica si ripete con un pacchetto di radici di sistema più intermedi. È ancora una verifica completa
    contro le radici di sistema.
- **Esiti:**
  - verifica riuscita con l'intermedio: `tls_incomplete_chain`, quindi raggiungibile con avviso tecnico;
  - altrimenti resta `tls_invalid`, con il sottotipo e il codice openssl: `tls_expired`, `tls_hostname_mismatch`,
    `tls_self_signed`, `tls_untrusted_root`, `tls_unverifiable_chain` o `tls_handshake_failed`.
- **Crawler:**
  - `products/pvl/level1.py` (`pvl-L1-0.3`) e `core/probes/checks.py` (usato dalla mappa AT, `at-map-0.3`) ripetono
    la richiesta con `--cacert` sul pacchetto e registrano il segnale;
  - per gli altri errori TLS registrano il sottotipo.
- **Dati esistenti:**
  - Si ridiagnostica per host, non per URL: `tools/tls_recheck.py`, un handshake per host a ≥5 s, sui 764 host del
    PVL e su quelli `tls_invalid` delle mappe AT.
  - Gli URL `tls_invalid` del PVL livello 1 su host con catena incompleta, e con il contenuto già letto a verifica
    disattivata (`tls_content_readable`), passano a raggiungibili con avviso tecnico (`make_real_data`).
  - **È un'inferenza per host:** gli URL non si rileggono. Il certificato è dell'host, non dell'URL, e il contenuto
    era stato letto nella misura di novembre.
- **Sezione AT dell'Esercito:** rimisurata con il crawler corretto (`additions-2026-12.jsonl`).
