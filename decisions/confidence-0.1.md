# Decisione — Scala di confidenza unificata (confidence-0.1, proposta 10/11/2026)

**Stato: PROPOSTA, in attesa della decisione di Fabio.** Nessun esito cambia finché non è approvata;
la scala si applica in lettura (export e dashboard), non tocca la classificazione.

## Il problema

Il progetto ha già diversi meccanismi di confidenza, ma locali e con vocabolari diversi:

| meccanismo esistente | dove | vocabolario |
|---|---|---|
| regola dei 3 giorni, `ko_provisional`, `ko_days` | METODO 1.3.0, esiti di rete | provvisorio / definitivo |
| `conferma` confermato / non riprodotto (≥ 60 min) | METODO 1.2.0 | due giri |
| `blocked_waf_ip` candidato finché non visto da seconda origine | at-map-0.2, ladder A3 | candidato / `access_scope` |
| campionamento per modello: esito **inferito**, mai usato verso l'ente | pvl-L1 campionamento | misurato / inferito |
| discovery AT: certa / probabile / non trovato | at-map discovery | tre valori |
| RUP: alta / media (LLM) / bassa | METODO-RUP | tre valori |
| ai_fetch: ✓ non probativo (cache/indice) vs ✗ pesante; 2 conferme in giorni diversi | AI-FETCH diagnosi | probativo / non probativo |
| `proposed_cause` + `confidence` testuale | PROBING-METHOD | proposta, mai esito |

Senza una scala comune non si può dire «in dashboard va solo ciò che è certo» in modo meccanico.

## Proposta: quattro livelli (`confidence_level`)

Campo in ogni export e documento di risorsa/ente; **derivato** dai campi esistenti, non misurato.

| livello | definizione | esempi |
|---|---|---|
| `confirmed` | esito riprodotto secondo la regola del suo tipo (≥ 3 giorni UTC per gli esiti di rete; secondo giro per gli altri; seconda origine per i blocchi da IP) e prove archiviate (sha256) | KO di rete con `ko_days` ≥ 3; `datacenter_blocked` con counter-check residenziale; violazione PVL con avviso assente su misura diretta ripetuta |
| `measured` | una misura diretta completa, regole di riproduzione non ancora soddisfatte | `ko_provisional`; primo giro negativo in attesa di conferma; `tls_chain_incomplete` visto una volta |
| `candidate` | indizio indiretto o da una sola prospettiva: inferenza, una sola origine, fonte non probativa | `blocked_waf_ip` senza counter-check; esito **inferito** per modello; estrazione RUP da LLM; ai_fetch con 1 sola osservazione; ✓ di Gemini/Copilot (indice vs fetch) |
| `unknown` | non decidibile con i mezzi attuali; richiede approfondimento o decisione di metodo | `not_decidable`; `network_disagreement`; NAG; `not_decidable_too_recent`; discovery «non trovato» |

Regole:
1. **Pubblicazione**: le dashboard pubbliche e ogni numero esterno usano solo `confirmed`
   (coerente con R2.5: validazione legale prima di ogni uso esterno).
2. **Verso l'ente** (PEC ad hoc, pagina ente): solo `confirmed`; mai esiti inferiti (già regola pvl-L1).
3. **Vista interna**: conteggi per livello sempre visibili; `candidate` + `unknown` ordinati per
   numerosità sono la **coda di approfondimento** (è la definizione operativa di «che cosa manca»).
4. Il livello è **ricalcolabile**: funzione pura dai campi già registrati (`ko_days`, `conferma`,
   `access_scope`, provenienza, flag inferito), quindi retroattivo su tutti i run senza rimisurare.
5. Un downgrade è sempre possibile (nuova misura che contraddice → torna `measured`), un upgrade
   solo per riproduzione secondo la regola del tipo.

## Conseguenze per le dashboard (R1)

- Ogni pagina espone il filtro implicito: «questa vista mostra N esiti `confirmed`;
  M `measured`, K `candidate`, J `unknown` esclusi» — il denominatore resta onesto.
- Nuova pagina interna «approfondimento»: tabella per livello × tipo di esito × famiglia di
  piattaforma, con i conteggi e il costo stimato per salire di livello (rimisura, counter-check,
  giudizio umano).

## Registro

| versione | data | nota |
|---|---|---|
| confidence-0.1 | 2026-11-10 | prima proposta (sessione desktop) |
