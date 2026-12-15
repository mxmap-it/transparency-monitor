# T-013 — Test intermittente `test_l4_stealth_chrome` (Xvfb)

**Che cosa.** Il test falliva ogni tanto con «launched a headed browser without having a XServer running» e
bloccava il commit (visto il 14/12 e il 15/12, mascherato una volta da `| tail`).

**Perché.** `discovery.ensure_display()` tiene in cache il DISPLAY dell'Xvfb avviato la prima volta. Se quell'Xvfb muore
la cache resta e Chrome con finestra (L4/L5) parte su un display senza server. Inoltre il DISPLAY si usava appena letto
da `-displayfd`, senza aspettare il socket.

**Piano.**
- [x] Se il processo Xvfb in cache è morto, se ne avvia un altro.
- [x] Si aspetta il socket `/tmp/.X11-unix/X<n>` (al più 5 s).
- [x] Test di `test_at_discovery.py` ripetuti; suite completa verde.

**Fatto quando.** Il test non fallisce più nei passaggi prima del commit e del push.
