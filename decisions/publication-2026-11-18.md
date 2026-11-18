# Pubblicazione delle dashboard (decisione di Fabio, 18/11/2026)

## Decisione
Fabio ha chiesto di rendere pubblicamente accessibili i quattro artifact del progetto: Transparency Monitor
(dati dummy), indicepa-expand, Monitoraggio PVL e AT, Esenzioni PVL. Glielo ho chiesto in modo esplicito: «Tutti e quattro».

## Che cosa supera
- La regola del 5/11 (ROADMAP R2.5, STATE «Esenzioni PVL»): «nessun uso esterno fino alla validazione giuridica»
  per gli stati di esenzione e per C1-bis/C1. Gli stati restano **proposti**: le pagine pubbliche lo dichiarano.
- Restano in vigore: nessuna PEC, nessuna comunicazione a terzi fatta dagli agenti.

## Attuazione
- Server: `https://visibilita.51-158-36-151.sslip.io/public/` senza password (Caddy, blocco «visibilita-pa»):
  Transparency Monitor dummy, indicepa-expand, Esenzioni PVL. Le pagine seguono le build in `build/`
  (`tools/build_hub.py` crea `build/public/`). Il resto del cruscotto resta protetto da password.
- Artifact su claude.ai: la visibilità «chiunque abbia il link» si attiva solo dal menu Condividi di ciascuna
  pagina, che può usare solo Fabio. Monitoraggio PVL e AT è una sintesi datata 7/11 e non è sul server.
