# Kit di identità — Transparency Monitor

Una sola grafica per sito, bot e gruppo Telegram, GitHub e social (Fabio, 14/12/2026). Fonte unica:
[`identity.json`](identity.json) (nome, claim, colori, indirizzo, bot, gruppo, messaggio fissato).

- **Marchio:** una lente che osserva un grafico, con la spunta verde della verifica. Blu `#0066CC` (Bootstrap
  Italia), blu scuro `#004C99`, verde `#00CF86`; carattere Titillium Web (`fonts/`, SIL OFL 1.1). Nessun simbolo
  istituzionale: il progetto è civico e indipendente.
- **File:** `avatar-bot` e `avatar-group` (Telegram, 640×640), `telegram-bot-description` (640×360),
  `preview-github` (1280×640), `preview-social` (Open Graph, 1200×630), `cover-x-mastodon`, `cover-linkedin`,
  `cover-telegram-post`; SVG qui, PNG in `png/`. Il marchio del sito è in `visibilita_pa/dashboards/assets/`.
- **Rigenerare:** `.venv/bin/python brand/generate.py` (come mxmap.it). Copia anche `og-image.png` e gli avatar nel sito.
- **Pubblicare:** `.venv/bin/python tools/telegram/publish_identity.py --photos [--pin]`: bot (nome, descrizioni,
  comandi, foto), gruppo (descrizione, foto, benvenuto fissato) e il comando `gh` per GitHub, da lanciare a mano.
  L'anteprima social di GitHub: `/home/ubuntu/bin/gh-social-preview mxmap-it/transparency-monitor brand/png/preview-github.png`
  (come ubuntu, dal Chrome condiviso; GitHub non ha API per questa immagine).

## Quando arriva l'indirizzo definitivo

1. In `identity.json` imposta `domain` (ed eventualmente `telegram_group_url`).
2. Rigenera e pubblica: `brand/generate.py`, poi `tools/telegram/publish_identity.py --photos`.
3. Ricostruisci il sito, ricarica l'anteprima GitHub e lancia il comando `gh` stampato dallo strumento; aggiorna i
   link in testa a `README.md`.
4. Aggiorna `pipeline/snapshot.json` (`public_url`) e i rimandi in `SNAPSHOTS.md`.

Licenza del kit: CC BY 4.0. Il tedesco nei testi del bot e del gruppo è un miglioramento futuro.
