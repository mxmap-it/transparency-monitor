# Cruscotto web

- URL: https://visibilita.51-158-36-151.sslip.io/ — **pubblico, senza password** dal 1/12/2026 sera (decisione di
  Fabio, `decisions/publication-2026-12-01.md`). Prima: basic auth su tutto tranne `/public/` (decisione del 18/11).
- Caddy (`/etc/caddy/Caddyfile`, blocco «visibilita») serve `build/` così com'è: ogni file generato in `build/` è
  subito visibile **a chiunque**. Header `X-Robots-Tag "noindex, nofollow"` e `<meta name="robots" content="noindex">`
  restano finché Fabio non decide sull'indicizzazione.
- **Regola per ciò che finisce in `build/`**: niente segreti (password, hash, token, chiavi, cookie), niente IP di
  casa (uscita del tunnel), nessun nome, email, telefono o codice fiscale di persone fisiche legati a enti o CIG
  (solo aggregati, o nome e iniziale del cognome). Le denominazioni ufficiali degli enti (IndicePA, ANAC) si
  pubblicano come le danno le fonti, senza alterazioni (Fabio, 2/12/2026: la regola del 1/12 sera che le mascherava è
  revocata, `decisions/publication-2026-12-01.md`). Strumenti: `visibilita_pa/core/privacy.py` (IPv4 pubblici), test
  in `tests/test_privacy.py`. Script di prova, schermate e copie vecchie dei run
  stanno in `lavoro/`, mai in `build/`.
- Hub, STATE e ROADMAP: `.venv/bin/python tools/build_hub.py` → `build/index.html`, `build/state.html`,
  `build/roadmap.html` (e gli altri documenti resi), `build/public/` e la pagina dell'accesso civico. Le pagine sono
  statiche: lo stato dei lavori è quello del momento in cui si rigenera l'hub.
- Indice pubblico `build/public/index.html` (`build_public()`): tutte le dashboard, Transparency Monitor sui dati
  veri come prima voce. Link simbolici in `build/public/`: `site-real`, `pvl-level1`, `residential`, `foia`, `site`,
  `exemptions.html`, `exemptions-cube.csv`/`.json`; cartella vera `public/indicepa-expand/` (pagina pubblica con i
  dati del run). `/public/site/` resta il disegno R1.4 con dati finti, per non rompere i link condivisi dal 18/11;
  il Monitor sui dati veri è `/public/site-real/` (= `/site-real/`).
- Le altre dashboard si rigenerano con i propri script:
  - Transparency Monitor sui dati veri: `.venv/bin/python tools/make_real_data.py` (solo se i dati cambiano) e
    `.venv/bin/python -m visibilita_pa.dashboards.build --data build/real/run.json --out build/site-real`;
  - disegno con dati finti: `.venv/bin/python -m visibilita_pa.dashboards.build` (→ `build/site/`);
  - PVL livello 1: `.venv/bin/python -m visibilita_pa.dashboards.pvl_level1`;
  - controprova residenziale: `.venv/bin/python tools/residential/countercheck.py report`;
  - esenzioni: `visibilita_pa/dashboards/exemptions.py`;
  - indicepa-expand: `tools/indicepa_expand/build_dashboard.py` (base dati) e
    `tools/indicepa_expand/build_public_page.py` (pagina pubblica, chiamata anche dall'hub).
- Gli artifact su claude.ai non si usano più per queste pagine: il cruscotto è la copia sul server, leggibile dal
  telefono.
- Il cron orario di mxmap.it rigenera l'hub (`log/build-hub.log`).
