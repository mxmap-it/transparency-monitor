# T-009 · Identità unica: sito, gruppo e bot Telegram, GitHub

- **Aperto:** 14/12/2026, richiesta di Fabio: sito e gruppo Telegram del progetto con il setup standard (gruppo, bot,
  sito e comunicazione integrata, invito dal sito, messaggio fissato), solo italiano (tedesco in futuro); scopo:
  seguire gli sviluppi e invitare gli enti pubblici che vogliono mettersi in regola, avere supporto o chiarimenti, o
  aiutare altri enti. Loghi e descrizioni anche su GitHub, da aggiornare all'indirizzo definitivo.
- **Ticket GitHub:** da aprire quando mxmap.it avrà `gh`; fino ad allora questo file.

## Piano

- [x] Fonte unica `brand/identity.json`; kit `brand/generate.py` (avatar bot e gruppo, descrizione del bot,
      anteprime GitHub e Open Graph, copertine), PNG in `brand/png/`.
- [x] Bot @TransparencyMonitorItaliaBot: nome, descrizioni, comandi, foto (`tools/telegram/publish_identity.py`).
- [x] Risposte ai comandi: `tools/telegram/bot.py` (un passaggio per chiamata).
- [x] Cron del bot ogni minuto (Fabio 14/12: «il bot non opera»), riga in pipeline/jobs.json.
- [x] Gruppo «Transparency Monitor Italia» (-5329473028, bot amministratore): descrizione, foto, benvenuto fissato
      (messaggio 5). Link di invito nuovo `t.me/+hJftN8CXHF9lNzE0` al posto di quello del 7/12, nel sito e nel README.
- [x] Sito: link del gruppo e del bot da identity.json, og:image, pagina Comunità con l'invito agli enti, brand kit
      scaricabile; README con logo e link.
- [x] GitHub: descrizione, homepage, 10 argomenti (gh di fpietrosanti, autorizzato da Fabio il 14/12).
- [x] GitHub, anteprima social caricata il 14/12 con `/home/ubuntu/bin/gh-social-preview` (Chrome condiviso); all'indirizzo
      definitivo si ricarica con lo stesso comando dopo `brand/generate.py`.
- [ ] Indirizzo definitivo: checklist in `brand/README.md`.
- [ ] Tedesco (miglioramento futuro).
