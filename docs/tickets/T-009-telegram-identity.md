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
- [ ] Cron del bot (ogni minuto): serve l'ok di Fabio.
- [ ] Gruppo: Fabio aggiunge il bot come amministratore (cambiare info, fissare messaggi); poi `chats`,
      `TELEGRAM_CHAT_ID` nell'env, `publish_identity.py --photos --pin`.
- [x] Sito: link del gruppo e del bot da identity.json, og:image, pagina Comunità con l'invito agli enti, brand kit
      scaricabile; README con logo e link.
- [ ] GitHub: descrizione, homepage, argomenti (comando stampato dallo strumento) e anteprima social, a mano.
- [ ] Indirizzo definitivo: checklist in `brand/README.md`.
- [ ] Tedesco (miglioramento futuro).
