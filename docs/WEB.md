# Cruscotto web interno

- URL: https://visibilita.51-158-36-151.sslip.io/ (basic auth, utente `fabio`; password in `~ubuntu/.visibilita-web-password`, non nel repo).
- Caddy (`/etc/caddy/Caddyfile`, blocco «visibilita-pa») serve `build/` così com'è: ogni dashboard generata in `build/` è subito visibile.
- Hub, STATE e ROADMAP: `.venv/bin/python tools/build_hub.py` → `build/index.html`, `build/state.html`, `build/roadmap.html`.
  Le pagine sono statiche: lo stato dei lavori è quello del momento in cui si rigenera l'hub.
- Le altre dashboard si rigenerano con i propri script (`visibilita_pa/dashboards/build.py`, `dashboards/exemptions.py`,
  `tools/indicepa_expand/build_dashboard.py`).
- Gli artifact su claude.ai restano le anteprime condivisibili; il cruscotto è la copia sul server, leggibile dal telefono.
