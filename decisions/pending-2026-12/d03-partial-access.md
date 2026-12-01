# D3 — Accesso parziale: resta da decidere solo la prova d'esito

- **Stato:** già deciso in parte. Il 6/11 Fabio ha deciso che l'accesso parziale è una violazione, registrata con la
  causale `access_scope` (PROBING-METHOD §1, «Regole di inferenza»; ROADMAP R3.5). Questa scheda **non** lo richiede.
- **Gap:** AT-12, PVL-06. **Chi applica:** W1-3 e W2-1 (PVL), W2-2 (AT), W3-5 (regole).
- **Fonti:**
  - `PROBING-METHOD.md` §1;
  - `ANALISI-ARCHITETTURA.md` A2: «la violazione di indicizzabilità si qualifica con **prova d'esito**: la pagina non
    risulta indicizzata»;
  - SPECIFICA §5.4.

## Che cosa si applica già, senza gate

- **PVL.** I 90.793 CIG `datacenter_blocked` sono oggi fuori dai totali. Entrano come classe **a parte**, «accesso
  parziale (solo datacenter)», violazione [I], contata separatamente. Lo fanno W1-3 e W2-1.
- **AT.** I 733 enti restano violazioni per accesso parziale.

## Domanda

Per dire che una sezione bloccata ai datacenter viola **l'art. 9 c.1 d.lgs. 33/2013** (filtri che impediscono ai
motori di indicizzare) serve anche la prova d'esito? La prova d'esito, ANALISI A2, è che la sezione non risulti
indicizzata. Oppure basta il blocco?

## Opzioni

- **A.** L'art. 9 si cita come accertato solo per gli enti con prova d'esito.
  - Senza la prova, l'ente resta «accesso parziale (solo datacenter)»: violazione [I] per la decisione del 6/11,
    senza la norma dell'art. 9 come accertata.
- **B.** Basta il blocco: art. 9 per tutti i 733.
  - È lo stato di oggi: in `run.json` la classe `at_datacenter_blocked` porta la norma «art. 9 c.1 d.lgs. 33/2013».
- **C.** La prova d'esito si fa su un campione stratificato e qualifica la classe intera, non il singolo ente.

## Proposta

**A**, con C come stima della quota.
- **Il campione non basta per i singoli enti.** Il campione di 100 previsto da W1-7 non qualifica i 733 enti uno per uno
  (correzione C del critico).
- **La prova per ente costa.** Servono circa 733 ricerche nei motori. Google dal Chrome condiviso esce dal tunnel di
  casa (PAC), quindi è lavoro notturno con slot e va approvato in D8(f).
- **Non serve per la violazione.** Finché manca la prova, la violazione per accesso parziale resta valida (6/11). Si
  toglie solo la qualificazione art. 9 «accertata».

## Numeri

Fonte: `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z.

| | valore |
|---|---:|
| AT, enti `at_datacenter_blocked` (oggi l'unica classe AT confirmed) | 733 |
| …di cui passati solo col browser, 1 notte, senza hash né seconda origine (AT-04, piano §2) | 182 |
| PVL, CIG `datacenter_blocked`, fuori dai totali | 90.793 |
| PVL, enti con almeno un CIG `datacenter_blocked` | 2.193 |
| enti con ricerca interna o verifica d'indicizzazione misurate | 0 |

## Se Fabio approva

- W2-2 divide la classe AT in due:
  - «accesso parziale (solo datacenter)», con la decisione del 6/11;
  - «art. 9 con prova d'esito».
- W1-7 o W3-5 fanno la prova d'esito nelle finestre approvate.
- La norma in `run.json` cambia di conseguenza (W1-13).
