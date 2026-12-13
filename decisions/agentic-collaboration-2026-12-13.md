# Collaborazione agentica aperta (proposta, 13/12/2026)

**Stato:** proposta da decidere con Fabio. Nessun push finché Fabio non decide.
**Origine:** principio di Fabio del 13/12, arrivato dalla sessione opensource-1st: chiunque abbia un agente AI deve
poter collaborare con un'istruzione semplice («collegati qui, dai questo prompt e stai collaborando»). Chi collabora
migliora anche il metodo, e lo scrive in AGENTS.md. Il modello è il repository pubblico
`hermescenter/opensource1st` (AGENT-QUICKSTART.md, pipeline/stages.json + run.py, coda di lavoro, file di claim).

## Che cosa c'è già e che cosa manca

C'è già:
- il repository pubblico `mxmap-it/transparency-monitor`;
- AGENTS.md con le regole su lingua, metodo e operatività;
- METODO.md con il registro delle revisioni, i ticket in `docs/tickets/` e le decisioni in `decisions/`;
- le fixture di invarianza (`tools/invariance/build_fixtures.py`);
- `make_real_data` → `dashboards.build`, che si rifanno offline.

Manca:
- un elenco dichiarato degli stadi, con ingressi e uscite;
- un comando unico per rifare tutto o un solo stadio;
- un prompt da copiare e incollare;
- una coda di lavoro generata dai buchi nei dati.

## Proposta

1. **`pipeline/stages.json` + `pipeline/run.py`.** Uno stadio per ogni passo che esiste già:

   | # | stadio | rete |
   |---|---|---|
   | 1 | perimetro (IndicePA, ANAC, indicepa-expand) | sì |
   | 2 | discovery AT (L1-L5) | sì |
   | 3 | at-map | sì |
   | 4 | PVL L1 (3 giorni) | sì |
   | 5 | controprova residenziale | sì, solo con il tunnel di casa |
   | 6 | make_real_data | no |
   | 7 | build del sito | no |
   | 8 | export del rilascio | no |

   Per ogni stadio si dichiarano ingressi, uscite, se usa la rete, se è ripartibile e il comando. `run.py` parte
   **offline** per default, rifacendo gli stadi 6-8 dagli ingressi del rilascio pubblicato. Gli stadi di rete
   chiedono un flag esplicito e scrivono un log di run.
2. **`AGENT-QUICKSTART.md`**: un solo prompt. Dice all'agente di:
   - clonare il repository;
   - leggere AGENTS.md, PIPELINE.md e METODO.md;
   - prendere un compito dalla coda e scrivere il file di claim;
   - verificare i fatti;
   - rifare lo stadio;
   - aprire una PR;
   - aggiornare AGENTS.md o METODO.md se ha migliorato il metodo.
3. **Coda `research/queue/` generata dai dati**, un file per compito. Le fonti:
   - i 3.119 enti AT non misurati;
   - le sezioni `blocked_everywhere`;
   - i negativi da ricontrollare. È la ricontrolla multi-LLM di fine pipeline già prevista: agenti esterni diversi
     danno modelli diversi, quindi un vero controllo incrociato;
   - i ticket T-00x;
   - gli enti senza sito.
4. **Regole per gli agenti esterni (in AGENTS.md):**
   - 5 s per host;
   - niente CAPTCHA, niente login, nessuna impersonazione di crawler;
   - nessuna comunicazione agli enti;
   - nessun dato non pubblico (IP di casa, chiavi, password). I nomi dei RUP sono dati pubblici e restano dentro
     (Fabio, 13/12).

   Una misura di rete fatta da un contributore porta con sé l'evidenza: sha256 del corpo, ora, origine dichiarata
   (ASN, mai l'IP). Entra come **seconda origine** (D7), mai come verdetto da sola. Il verdetto pubblico resta della
   pipeline.
5. **Regola di AGENTS.md:** chi migliora il metodo lo documenta nella stessa PR (METODO.md + registro delle
   revisioni + test). È la regola che c'è già per i commit, estesa alle PR esterne.

## Da decidere (Fabio)

- **D-A.** Va bene la proposta? Si parte dagli stadi offline (6-8) e dalla coda dei negativi?
- **D-B.** Le misure di rete dei contributori valgono solo come seconda origine, o anche come prima per gli enti mai
  misurati?
- **D-C.** Chi rivede le PR esterne: tu soltanto, o un agente di revisione con la tua approvazione finale?
- **D-D.** Lingua del prompt e di PIPELINE.md: italiano, come la documentazione, o anche inglese per chi contribuisce
  dall'estero?

## Risposte di Fabio (13/12)

- **RUP:** «I nomi dei RUP li voglio dentro perché sono dati pubblici». Tolto il divieto dalla proposta. Supera la
  sezione Privacy di METODO-RUP.md (solo aggregati, oppure nome e iniziale del cognome), da aggiornare prima di
  pubblicare i nomi.
- **D-A:** approvato.
- **D-B:** da rispiegare (vedi sotto).
- **D-C:** l'approvazione per l'integrazione è di Fabio. Chi sviluppa lavora su un branch e apre una pull request;
  Fabio deve essere notificato. «Questo vale per tutto».
- **D-D:** solo italiano: prompt, PIPELINE.md e documentazione («è un progetto italiano»).

### D-B riformulata

Un contributore misura dal proprio computer un sito che noi vediamo KO, o un ente che non abbiamo ancora misurato.
Domanda: quel suo risultato vale da solo e finisce nel Monitor, oppure serve sempre una nostra misura che lo conferma?
Proposta: serve sempre la nostra conferma. La sua misura fa da segnalazione e da seconda prova, come oggi la
controprova da casa.

## Decisioni finali di Fabio (13/12)

- **D-B:** approvata la proposta. Serve sempre la nostra conferma; la misura del contributore vale come segnalazione e
  seconda prova.
- **D-C:** le sessioni di Fabio (Claude incluse) sono autorevoli: commit diretti su `main` come oggi. Branch, pull
  request, approvazione di Fabio e notifica valgono **solo per i contributori esterni**.
