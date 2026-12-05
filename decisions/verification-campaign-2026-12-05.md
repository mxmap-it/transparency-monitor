# Imbuto: approfondimento dei non trovati e verifica partecipata con l'ente (decisione di Fabio, 5/12/2026)

## Testo di Fabio

> Ricordiamoci l'imbuto eh, tutto ciò che non abbiamo trovato come AT o FOIA dovrà essere oggetto di approfondimento
> perché li ci sono sicuramente nostri bug, oltreché di verifica manuale a campione. In ultima istanza, dovremo pensare
> di automatizzare un invio automatico massivo al loro protocollo mostrando il sito internet della nostra ricerca, alla
> attenzione RPCT/RT, spiegando quali sono gli scopi di misurazione, indicando che il nostro sistema avrebbe rilevato
> una potenziale non compliance ma che probabilmente si tratta di un bug tecnico, quindi dare loro la pagina web con
> indirizzo del loro ente (feature, serve una pagina relativa all'ente specato per il trapsnarecht monitor con tutto
> ciò che è testato, misurato, cambiamenti e questa pagina deve essere estremamente seo friendly), e richiedendo di
> indicare quale sia l'indirizzo della sezione AT piuttosto che FOIA piuttosto che whistleblowing, a seconda della
> campagna che gli stiamo mandando (sempre una sola per volta), potendola specificare lì via web come suggerimento (che
> il nostro software andrà a verificare) o rispondendo all email (che processeremo), e che solo dopo questo scambi di
> risposte valideremo o meno la non compliance. E che ringraziamo per contribuire alla implementazione di questo
> meccanismo virtuoso di monitoraggio automatico delle misure di trasparenza, con invito se volessero unirsi alla chat
> di collaborazione i progetto su telegram (todo: dobbiamo farla)

## Come si legge

Tre lavori, in quest'ordine.

### 1. Approfondimento dei non trovati (subito dopo la fine dei giri, prima di ogni rilievo)

Ogni ente con esito «non trovato» è prima di tutto un **possibile errore nostro**, non una non conformità. Riguarda:

- AT: `not_found_from_home`, `found_not_linked`, `home_unreachable`, `captcha_challenge`;
- accesso civico: `foia_not_found`, `foia_office_missing_candidate`, `foia_not_decidable`.

Il lavoro si fa in tre passi.

1. **Caccia ai difetti per gruppi.** Si raggruppano i non trovati per firma tecnica: piattaforma o CMS, hoster, esito
   del livello, motivo, lunghezza del DOM, presenza di iframe o JavaScript. Per i gruppi più grandi si apre un caso a
   mano. Se il difetto è nostro, si corregge la regola con una nuova versione del metodo e si rimisura il gruppo. I
   difetti trovati si contano: «errori nostri per percorso» è un indicatore pubblico (SPECIFICA §8,
   PERCORSI-PROBATORI §6).
2. **Campione manuale stratificato.** Estrazione con seme dichiarato, per esito, categoria di ente e regione. Ogni
   caso è verificato da una persona con la scheda di `site-real/verifica.html`. Si misura il tasso di falsi negativi
   per esito; un esito con troppi errori non diventa rilievo.
3. **Solo dopo**, ciò che resta diventa «non conformità candidata» e può entrare nella verifica partecipata.

### 2. Pagina dell'ente (funzione nuova, prerequisito della campagna)

Una pagina pubblica stabile per ente, **molto SEO friendly**, con tutto ciò che il Transparency Monitor ha
verificato su quell'ente:

- che cosa è stato testato, quando, da dove;
- l'esito per pilastro (AT, PVL, accesso civico, whistleblowing) con la doppia statistica;
- i cambiamenti nel tempo;
- come verificare ogni rilievo;
- un **modulo per suggerire l'indirizzo giusto** (sezione AT, accesso civico, whistleblowing), che il software
  verifica da solo prima di accettarlo.

Requisiti SEO:

- URL stabile e leggibile;
- `<title>` e meta description per ente, `<link rel="canonical">`;
- dati strutturati JSON-LD (`GovernmentOrganization` per l'ente, `Dataset` per le misure, `dateModified`);
- `sitemap.xml` con `lastmod`, `robots.txt` aperto;
- intestazioni semantiche, testo leggibile senza JavaScript, link interni tra ente, categoria, regione e piattaforma;
- pagina leggera e veloce.

Serve un **dominio definitivo**: su `sslip.io` la SEO non regge. Decisione di Fabio.

### 3. Verifica partecipata con l'ente (ultima istanza, una campagna per volta)

Si invia solo per le non conformità candidate sopravvissute ai passi 1 e 2. La campagna è **una per volta**: AT,
oppure accesso civico, oppure whistleblowing.

- **Destinatario:** l'indirizzo di protocollo dell'ente (PEC da IndicePA), all'attenzione dell'RPCT o del
  Responsabile della trasparenza.
- **Testo:**
  - chi siamo e gli scopi della misura;
  - il sistema avrebbe rilevato una potenziale non conformità, ma **probabilmente si tratta di un limite tecnico
    nostro**;
  - il link alla pagina dell'ente;
  - la richiesta di indicare l'indirizzo della sezione, o dal modulo web (verificato dal software) o rispondendo alla
    mail (risposta letta con regole e modello linguistico, revisione umana);
  - il ringraziamento per il contributo al monitoraggio;
  - l'invito alla chat di collaborazione del progetto su Telegram.
- **Esito:** la non conformità si valida o si chiude **solo dopo** lo scambio, o dopo un termine senza risposta.
  Ogni risposta è un evento del rilievo, con prova e data.
- **Indicatori:**
  - tasso di risposta;
  - indirizzi corretti ricevuti;
  - errori nostri scoperti;
  - enti che si mettono in regola dopo il contatto.

Si mostrano per campagna, categoria e regione.

Rispetto alla richiesta di accesso civico come sonda (R12): questa viene **prima** e riguarda le non conformità
candidate. R12 resta per i soli rilievi già confermati.

## Che cosa non cambia

- **Nessuna comunicazione agli enti** finché Fabio non approva testi, mittente e avvio (memoria `pec-notifications`).
  Oggi si progetta, non si invia.
- Ogni invio è registrato: chi, che cosa, quando, a quale indirizzo, con quale testo e versione.

## Da decidere (Fabio)

1. Canale e mittente: PEC del progetto o email ordinaria; identità e firma del mittente.
2. Testi di ogni campagna (AT, accesso civico, whistleblowing) e termine per la risposta.
3. Dominio definitivo per le pagine degli enti.
4. Chat Telegram di collaborazione: **da creare** (todo); chi la amministra, regole.
5. Modulo web: protezione dagli abusi (nessun CAPTCHA da risolvere per noi; limiti per ente), conservazione dei dati
   di chi scrive.
6. Ritmo degli invii: quanti per giorno, ondate.
