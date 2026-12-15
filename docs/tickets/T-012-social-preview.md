# T-012 — Anteprima social con i dati veri

**Regola di Fabio (15/12/2026, per tutti i progetti, riferita dalla sessione opensource-1st).** L'anteprima social
(og:image, twitter card) deve essere bella, evocativa e importante, nella lingua di chi condivide (una per lingua del
sito): URL https assoluto, 1200×630 JPG/PNG sotto 300 KB, og:image:width/height/alt, twitter:card
summary_large_image, og:title/description/locale; niente aspetto generico, dati reali.

**Aggiornamento (15/12, stessa sessione):** la regola vale per i siti con un dominio vero; il Monitor su sslip.io
è fuori ambito finché non avrà l'indirizzo definitivo. Il lavoro qui sotto era già fatto e resta (non costa nulla);
i controlli della regola si rifanno con il dominio definitivo.

**Stato prima.** Il sito del Monitor aveva og:title, og:description, og:image (banner del marchio, senza dati),
width/height e twitter:card; mancavano og:type, og:url, og:locale, og:site_name, og:image:alt e i campi twitter.
La radice del web hub (`/`) non ha meta: è l'indice di servizio, non la pagina da condividere.

**Piano.**
- [x] `tools/og_card.py`: scheda 1200×630 dalle cifre di run.json (perimetro, AT e PVL con le due cifre, giro,
      data), grafica del kit; controllo dei 300 KB (oggi 224 KB).
- [x] Meta complete in ogni pagina; immagine con `?v=<data del giro>` perché i social la rileggano.
- [x] Passo `real-site-og` in `pipeline/stages.json` dopo `real-site`.
- [x] Test (`tests/test_og_card.py`).
- [x] Fabio 15/12, «Si pubblica»: anteprima pubblicata nel gruppo Telegram del progetto con la richiesta di
      commenti (messaggio 8); le risposte al bot vanno in `lavoro/telegram/feedback.jsonl` (solo testo, senza autore).
- [ ] Rivedere l'anteprima con i commenti raccolti.
- [ ] Versione tedesca quando il sito avrà il tedesco (enhancement già in identity.json).
- [ ] Indirizzo definitivo al posto di sslip.io (checklist di brand/README.md).
