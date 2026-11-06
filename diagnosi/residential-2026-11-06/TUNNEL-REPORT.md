# Tunnel vs agente nativo: confronto sui 135 casi (6/11/2026, probe-0.2)

Tre passaggi sulla stessa case_list firmata, stessa linea residenziale (AS20912):

| passaggio | orchestrazione | client | esito |
|---|---|---|---|
| nativo (notte) | desktop, agent.mjs | Chrome stealth headless | 74 datacenter_blocked, 41 unavailable, 20 blocked_everywhere |
| tunnel p8 | server, scala di client | bot→browser_ua→headless | degradato: parallel 8 + scala senza gradino TLS |
| tunnel p3 + fix TLS | server, scala di client | bot→browser_ua→headless | **71 datacenter_blocked, 41 unavailable, 23 blocked_everywhere** |

**Concordanza finale: 132/135 (98%).** I 3 discordanti sono `web.spaggiari.eu` (×2) e
`albo.comune.giussano.mb.it`: respingono il Chromium headless anche dall'IP di casa ma accettano il
Chrome stealth vero → **bloccano il motore, non l'IP**; è esattamente il caso per cui il desktop
resta il gradino finale di conferma (PROBING-METHOD §2).

## Cosa ha insegnato il confronto (difetti di rilevamento → correzioni registrate)

1. **Gradino `tls` nella scala** (commit 6/11): gli errori TLS da catena incompleta fermavano la
   scala come errori di rete prima del browser. Corretto: salgono fino al browser; 23 casi
   recuperati, ciascuno registrato come difformità `tls_chain_incomplete` dell'ente
   (gazzettaamministrativa, notariato, comuni vari) — il sito è di fatto chiuso a curl/bot/crawler
   che non ricostruiscono la catena via AIA.
2. **«connection to proxy closed» = DNS morto a casa**: nel forward `-R` il fallimento di
   risoluzione sul desktop chiude il canale e curl lo riporta in modo opaco. Verificato in diretta
   dal desktop (`Could not resolve host`): classifica `unavailable_everywhere` corretta.
3. **Parallelismo per sessione SSH**: a parallel 8 il tunnel singolo degrada; **parallel 3 per
   slot** è il valore operativo fin quando non ci sono più linee (slot `VPA_RESIDENTIAL_TUNNELS`).

## Valore aggiunto della scala via tunnel rispetto all'agente nativo

Il tunnel dice *quale* client passa da casa: **39 casi accettati già dal bot dichiarato**
(blocco puramente per IP datacenter: il sito non ce l'ha coi bot, ha una blacklist di IP) e
**32 solo dal browser headless** (challenge JS anche da casa). L'agente nativo, browser-only,
non distingue i due gruppi: per le PEC ad-hoc la distinzione conta (blacklist IP ≠ anti-bot).
