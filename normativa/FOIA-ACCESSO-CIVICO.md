# Accesso civico: ufficio, potere sostitutivo e registro degli accessi — scheda normativa (1/12/2026)

Serve alla misura sperimentale dell'accesso civico (`visibilita_pa/products/foia/`, `docs/FOIA-PILOT.md`). Specifica
di partenza: issue mxmap-it/analisi-spesa-ict#87, decisione di Fabio del 1/12/2026.

**Legenda.**
- [V]: verificato sul testo della fonte primaria, con la copia in `lavoro/normativa/foia/` (SHA256SUMS).
- [I]: nostra interpretazione.
- [R]: da verificare.

## 1. Che cosa dicono le fonti

- **d.lgs. 33/2013, art. 5 c.3** (testo vigente dal 23/6/2016, Normattiva letta il 1/12/2026 nel Chrome condiviso)
  [V]. L'istanza di accesso civico è presentata alternativamente:
  - a) all'ufficio che detiene i dati;
  - b) all'URP;
  - c) «ad altro ufficio indicato dall'amministrazione nella sezione "Amministrazione trasparente" del sito
    istituzionale»;
  - d) al RPCT, per i dati a pubblicazione obbligatoria.

  L'art. 5 vigente non nomina più il titolare del potere sostitutivo [V, per assenza]: nel 2016 il riesame è passato
  al RPCT (c.7).
- **d.lgs. 33/2013, art. 43** [V].
  - c.1: il Responsabile per la trasparenza controlla l'adempimento degli obblighi di pubblicazione.
  - c.4: i dirigenti e il Responsabile «controllano e assicurano la regolare attuazione dell'accesso civico».
  - c.5: segnala gli inadempimenti all'ufficio di disciplina.
- **d.lgs. 33/2013, art. 45** [V].
  - c.1: ANAC controlla l'esatto adempimento degli obblighi di pubblicazione e può ordinare la pubblicazione entro 30
    giorni.
  - c.4: il mancato rispetto dell'ordine è illecito disciplinare.
- **Delibera ANAC 1310/2016, allegato 1, «Altri contenuti – Accesso civico»** (PDF dell'allegato,
  anticorruzione.it) [V]. Tre righe:
  - **Accesso civico «semplice»** (art. 5 c.1 d.lgs. 33/2013 / art. 2 c.9-bis l. 241/90). Contenuto: «Nome del
    Responsabile della prevenzione della corruzione e della trasparenza cui è presentata la richiesta di accesso
    civico, nonché modalità per l'esercizio di tale diritto, con indicazione dei recapiti telefonici e delle caselle
    di posta elettronica istituzionale **e nome del titolare del potere sostitutivo**, attivabile nei casi di ritardo
    o mancata risposta, con indicazione dei recapiti telefonici e delle caselle di posta elettronica istituzionale».
    Aggiornamento: tempestivo.
  - **Accesso civico «generalizzato»** (art. 5 c.2). Contenuto: «Nomi Uffici competenti cui è presentata la
    richiesta di accesso civico, nonché modalità per l'esercizio di tale diritto, con indicazione dei recapiti
    telefonici e delle caselle di posta elettronica istituzionale». Aggiornamento: tempestivo.
  - **Registro degli accessi.** Riferimento normativo: «Linee guida Anac FOIA (del. 1309/2016)», cioè non una
    norma primaria. Contenuto: «Elenco delle richieste di accesso (atti, civico e generalizzato) con indicazione
    dell'oggetto e della data della richiesta nonché del relativo esito con la data della decisione».
    Aggiornamento: semestrale.
- **Linee guida ANAC 1309/2016, § 9** («Decorrenza della disciplina e aggiornamento delle Linee guida»; PDF della
  delibera) [V].
  - È «opportuno» che «sia istituito presso ogni amministrazione un registro delle richieste di accesso presentate»
    (lett. c).
  - L'Autorità «raccomanda la realizzazione di una raccolta organizzata delle richieste di accesso, "cd. registro
    degli accessi", che le amministrazioni è auspicabile pubblichino sui propri siti». Il registro va «tenuto
    aggiornato almeno ogni sei mesi nella sezione Amministrazione trasparente, "altri contenuti – accesso civico"».
- **Circolare del Ministro per la semplificazione e la PA n. 2/2017, § 9** «Il registro degli accessi» (PDF su
  docs.italia.it) [V]. Il registro è la principale «soluzione tecnico-organizzativa» che le amministrazioni
  «potrebbero adottare»; «dovrebbe contenere l'elenco delle richieste e il relativo esito, essere pubblico»;
  pubblicazione «preferibilmente con cadenza trimestrale», senza dati personali; campi nell'allegato (§ 12.4).
- **Circolare n. 1/2019** (Funzione pubblica, 5/7/2019) [R]. Non è stata trovata una copia sul sito del
  Dipartimento; le sintesi secondarie la descrivono come aggiornamento della 2/2017, anche sul registro. Va letta
  sulla fonte primaria prima di citarla.

## 2. Che cosa è obbligo e che cosa no

| elemento | fonte | natura | esito della misura se manca |
|---|---|---|---|
| ufficio competente per l'accesso civico (nome), modalità, recapiti (PEC o email istituzionale) | art. 5 c.3 lett. c d.lgs. 33/2013 [V]; del. 1310/2016 all. 1, riga «generalizzato» [V] | **obbligo di pubblicazione** in AT, controllato da ANAC (art. 45) [V] | `foia_office_missing` = omessa pubblicazione [I] |
| RPCT per l'accesso semplice, nome del titolare del potere sostitutivo e recapiti | del. 1310/2016 all. 1, riga «semplice», con rinvio all'art. 2 c.9-bis l. 241/90 [V] | obbligo indicato da ANAC; nella misura è un elemento mancante (`missing_elements`), non un esito a sé [I] | segnalato come elemento mancante |
| registro degli accessi (oggetto, data, esito, data della decisione) | LG ANAC 1309/2016 § 9 [V]; circ. 2/2017 § 9 [V]; del. 1310/2016 all. 1, che rinvia alle sole linee guida [V] | **soft law**: raccomandazione («è auspicabile», «dovrebbe»), non norma primaria [I] | `foia_register_missing`, `foia_register_stale` (> 6 mesi): raccomandazione non seguita, **mai** violazione di legge; contati a parte |

## 3. Da verificare

- La circolare 1/2019 sulla fonte primaria.
- Se gli enti di diritto privato in controllo pubblico (art. 2-bis c.2) abbiano lo stesso obbligo sull'ufficio, «in
  quanto compatibile» (del. ANAC 1134/2017).
- La validazione giuridica complessiva (R2.5).
