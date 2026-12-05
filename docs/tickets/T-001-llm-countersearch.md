# T-001 · Contro-ricerca con le LLM sui negativi AT e accesso civico, per migliorare il software

- **Aperto:** 5/12/2026, su richiesta di Fabio.
- **Stato:** aperto, pilota in corso.
- **Collegati:** ROADMAP R13.1 (non trovati come possibili errori nostri), `decisions/verification-campaign-2026-12-05.md`, `docs/PERCORSI-PROBATORI.md` (livello L6, agente).

## Richiesta di Fabio

> Ah visto che abbiamo tante LLM loggate via browser per ogni esito negativo foia e AT (e in futuro WB) fai una contro
> ricerca specifica (con calma) chiedendo a tutte le altre LLM se ci trovano url di accesso e contatto foia, e se lo
> trovano torna indietro per capire come migliorare il nostro software per rilevare quella condizione. Segna tutto su
> di un ticket di miglioramento questo percorso

## Scopo

Ogni esito negativo è un possibile errore nostro. Le LLM aperte nel Chrome condiviso (ChatGPT, Gemini, Claude,
Mistral, Grok, Qwen, Kimi, Z.ai) fanno da secondo cercatore indipendente. Quando una LLM trova ciò che noi non
abbiamo trovato, il caso serve a **capire perché** il nostro software non lo ha visto e a correggerlo.

**Le LLM non sono mai una prova.** Una risposta è solo una pista. Conta soltanto la verifica fatta dal nostro
software sull'URL proposto. Una LLM non conferma né smentisce una non conformità.

## Percorso

1. **Ingressi.** Gli enti con esito negativo:
   - AT, run `full-2026-12` e L5: `not_found_from_home`, `found_not_linked`, `captcha_challenge`, `home_unreachable`;
   - accesso civico, run `foia-2026-12`: `foia_not_found`, `foia_office_missing_candidate`.

   Il whistleblowing si aggiunge quando esisterà la sua misura (R11).
2. **Domanda.** Una per ente e per pilastro, in italiano, uguale per tutte le LLM. Contiene il nome dell'ente, il
   codice fiscale e il sito istituzionale (IndicePA). Chiede l'URL della sezione (AT, oppure pagina dell'accesso
   civico con ufficio e recapiti) e una risposta in JSON. Se la LLM non trova nulla, deve dirlo e non inventare.
   Si usano chat temporanee dove esistono.
3. **Ritmo («con calma»).**
   - una scheda nostra per LLM, chiusa a fine sessione;
   - una domanda per LLM ogni 2-3 minuti, in rotazione;
   - mai CAPTCHA né account nuovi, nessun dato oltre a quelli pubblici dell'ente;
   - si ferma se una LLM chiede un login o mostra un limite.
4. **Verifica.** Ogni URL proposto passa dai nostri validatori:
   - AT: le regole della pagina indice (`at-discovery`, `validate_static`) e il livello con browser se serve;
   - accesso civico: `foia/rules.page_facts`.

   Esiti: `verified`, `rejected` (la pagina esiste ma non è quella), `unreachable`, `hallucinated` (l'host o la
   pagina non esistono).
5. **Diagnosi.** Per ogni `verified` si confronta l'URL con i nostri tentativi su quell'ente (`discovery.sqlite`,
   `foia.sqlite`): percorso, livello, link presenti nella home, motivo dello scarto. Si assegna una classe:
   - link non presente nella home (sezione esiste ma non collegata);
   - menu JavaScript o interazione non coperta;
   - dominio o piattaforma esterna non seguita;
   - iframe o sitemap;
   - etichetta non riconosciuta (sinonimi, lingua);
   - pagina scartata dalla validazione (regola troppo severa);
   - sito IndicePA sbagliato o superato;
   - altro.
6. **Correzione.** Ogni classe con più casi diventa un sotto-ticket di questo con:
   - la regola da cambiare e il test che riproduce i casi;
   - la nuova versione del metodo e la rimisura degli enti della classe.

   I casi corretti si contano come «errori nostri per percorso».
7. **Indicatori.** Sono pubblicati sulla pagina «Percorsi probatori». Per LLM:
   - tasso di proposte;
   - tasso di `verified`;
   - tasso di `hallucinated`.

   Per classe di diagnosi: quanti negativi erano errori nostri.

## Dati e versioni

- Metodo `llm-countersearch-0.1`.
- Cartella `lavoro/llm-countersearch/<run>/`, con un database delle domande, delle risposte (testo integrale e ora),
  degli URL estratti, delle verifiche e delle diagnosi.
- Ogni risposta porta la LLM e il modello dichiarato dalla pagina, se visibile.
- Nessuna risposta delle LLM va nel Monitor o nelle pagine pubbliche come fatto. Vanno solo gli indicatori e le
  correzioni del metodo.

## Vincoli

- Si usano i login di Fabio nel Chrome condiviso, su sua richiesta (5/12). Valgono le regole di
  `/opt/browser-condiviso/LEGGIMI.md`: schede proprie, ritmo umano, nessun CAPTCHA, credenziali mai copiate.
- Nessuna API a pagamento.

## Passi

- [ ] Pilota: 20 enti AT e 20 accesso civico, estratti a caso con seme dichiarato, su 3-4 LLM. Servono a mettere a
  punto selettori, domanda e verifica.
- [ ] Giro lento su tutti i negativi, una LLM per volta in rotazione.
- [ ] Diagnosi e classi; sotto-ticket per le classi con più casi.
- [ ] Correzioni con nuova versione del metodo e rimisure.
- [ ] Indicatori sulla pagina pubblica.

## Registro

- 5/12/2026: ticket aperto; disegno del percorso.
- 5/12/2026: strumento `tools/llm_countersearch/` (`browser_llm.py`: domanda generica via CDP in una scheda nostra,
  attesa della risposta finché il testo non smette di cambiare e la LLM non sta più navigando; `run.py`: sample, ask,
  verify con riprova da casa se il datacenter è bloccato, report). Campione pilota `pilot-2026-12`, seme
  `T-001-pilot`: 20 AT + 20 accesso civico, 4 LLM (ChatGPT in chat temporanea, Gemini, Claude, Mistral), una domanda
  ogni 90 s a rotazione (~6 ore). Gemini risponde senza cercare sul web; ChatGPT, Claude e Mistral navigano.

- 5/12/2026, 13:00: Fabio: «La history delle sessioni di Claude è ora piena delle tue singole ricerche, devi pulirle e
  chiuderle». Pilota fermato; cancellate le chat create: Claude 26 (API, dopo verifica che il primo messaggio fosse la
  nostra domanda), Mistral 26 (tRPC `chat.delete`), Gemini 23 (interfaccia). **Errore**: una chat Gemini di Fabio,
  «Dutch Legal Review», è stata cancellata per sbaglio. Una domanda andata in timeout aveva registrato come suo l'URL di
  una chat esistente (la domanda non era mai arrivata in pagina) e la cancellazione non controllava il contenuto.
  Correzioni: l'URL si registra solo se la domanda è nella pagina; la chat si cancella subito dopo la risposta e
  solo in quel caso; ChatGPT resta in chat temporanea; Gemini escluso (non cerca sul web, cancellazione solo da
  interfaccia); una LLM la cui chat non si cancella si ferma. Pilota ripreso con ChatGPT, Claude e Mistral.

- 5/12/2026: aggiunte Qwen (pulizia dal menu della barra laterale, solo sulla voce che apre la nostra chat; l'API di
  cancellazione risponde 401 fuori dall'app) e Grok (`DELETE /rest/app-chat/conversations/soft/<id>`); provate con
  domanda e cancellazione, cronologie verificate pulite. DeepSeek non è collegato nel Chrome condiviso (rimanda al
  login): escluso finché Fabio non lo collega. Prova su Sabbioneta: Qwen e Grok trovano `sabbioneta.e-pal.it/L190`.

## Diagnosi (casi)

| # | ente | nostro esito | trovato dalle LLM | verifica | classe | difetto nostro |
|---|---|---|---|---|---|---|
| D1 | Comune di Cinquefrondi (00008010803) | `not_found_from_home` | ChatGPT: `servizi.comune.cinquefrondi.rc.it/…/trasparenza/index/index` | irraggiungibile dal server e da casa (server della piattaforma spento il 5/12) | link presente, destinazione irraggiungibile | **classificazione**: la home collega la sezione (candidato L0 `platform_url`) ma la destinazione non risponde; l'esito dovrebbe essere un «link AT irraggiungibile», non «non trovata dalla home» |
| D2 | Comune di Saint-Christophe (00107730079) | `found_not_linked` con `…/amministrazione-trasparente-asilo-nido/` | ChatGPT e Claude: `trasparenza.partout.it/enti/Saint-Christophe` | `verified_from_home` (dal datacenter timeout, da casa 200) | piattaforma esterna bloccata ai datacenter | **due difetti**: (a) la validazione ha accettato come indice AT una pagina di un singolo servizio («asilo nido»); (b) la piattaforma partout, bloccata al datacenter, non è stata provata da casa per questo ente |

Classi aperte (da confermare sul pilota completo): «link AT irraggiungibile» come esito distinto; validazione che
scarta pagine AT di singoli servizi; piattaforme esterne bloccate al datacenter da mandare in coda L5 anche quando un
altro candidato è stato accettato come `found_not_linked`.
