# T-007 · Falsi KO «da casa» quando il tunnel residenziale è saturo

- **Aperto:** 12/12/2026, durante la controprova da casa del giro PVL 2026-12-pvl.
- **Collegati:** `tools/residential/countercheck.py` (freno 0.3, `Brake`), `visibilita_pa/core/tunnel.py`
  (`max_connections()`, commit b404e71), METODO residential-countercheck.

## Problema

Fabio (12/12) ha autorizzato fino a 50-60 richieste in parallelo su host diversi. Misura sugli host che al server
rispondono (WAF o CAPTCHA: il sito c'è), quota di errori di rete visti da casa:

| fili | waf_blocked | captcha |
|---:|---:|---:|
| 3 | 1% (339) | 0% (2) |
| 24 | 24% (403) | 4% (72) |
| 50 | 33% (30) | 58% (113) |
| 6 | 5% (242) | 0% (47) |

Sono timeout di connessione del tunnel saturo (linea o PC di casa), non dei siti: diventano `blocked_everywhere`
falsi. Il freno scatta solo sopra il 60% su 50 misure, quindi a 24 fili un quarto di falsi KO è passato inosservato.
È una mancata rilevazione del software.

## Rimedio fatto

Tetto riportato a 6 (`max_connections` in window-extension.json); 205 esiti di rete da casa dalle 09:00Z rimessi in
coda (`requeue-contested --criterion home-network`, copia `countercheck-2026-12.pre-requeue-20261212T094727Z.sqlite`).

## Proposta

1. **Sonda di saturazione:** un errore di rete da casa su un host che dal server risponde (WAF, CAPTCHA, 4xx, 5xx) non
   è mai un verdetto al primo colpo: si rinvia (`deferred`) e si riprova a carico basso, come gli errori del proxy.
2. **Freno relativo:** confronto continuo della quota di errori di rete su host «vivi dal server» con la base a 3 fili;
   sopra il doppio della base, il run riduce da solo i fili (controllo adattivo) e lo scrive nel log e in health.json.
3. **Test:** simulare un tunnel che fallisce in proporzione ai fili e verificare che nessun `blocked_everywhere` nasca
   da un host vivo dal server.

## Verifica

A tetto alto, quota di errori di rete su host vivi dal server ≤ quella a 3 fili + 2 punti.
