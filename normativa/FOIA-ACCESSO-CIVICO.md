# Accesso civico: ufficio, potere sostitutivo e registro degli accessi — scheda normativa (1/12/2026; letture aggiunte la sera del 1/12, W1-16)

Serve alla misura sperimentale dell'accesso civico (`visibilita_pa/products/foia/`, `docs/FOIA-PILOT.md`). Specifica
di partenza: issue mxmap-it/analisi-spesa-ict#87, decisione di Fabio del 1/12/2026.

**Legenda.**
- [V]: verificato sul testo della fonte primaria, con la copia in [`prove/foia/`](prove/foia/SHA256SUMS) (fino al
  1/12 sera in `lavoro/normativa/foia/`, fuori da git; spostata da W1-16 con gli stessi sha256).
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

  **Testo riscontrato di nuovo il 1/12/2026 sera** sul PDF archiviato (`prove/foia/anac-del-1310-2016-allegato1.pdf`,
  sha256 `dcdc1031…6037`, estrazione `pdftotext -layout`): le tre righe citate sopra coincidono parola per parola,
  compresi i riferimenti «Art. 5, c. 1, d.lgs. n. 33/2013 / Art. 2, c. 9-bis, l. 241/90» della riga «semplice» e
  «Linee guida Anac FOIA (del. 1309/2016)» del registro. La nota «[da verificare] il testo esatto delle righe
  dell'allegato 1» della specifica pubblica dell'open data (analisi-spesa-ict, `opendata-accesso-civico.md` §2) si
  può togliere: è un altro repository, quindi serve l'ok di Fabio (scheda D12).
- **Legge 241/1990, art. 2 c. 9-bis** (testo vigente dal 1/6/2021, Normattiva, archiviato il 1/12/2026 alle 23:08:
  `prove/foia/l241-1990-art2.html`, URL e ora in `prove/sources.csv`) [V].
  - L'organo di governo individua «un soggetto nell'ambito delle figure apicali dell'amministrazione **o una unità
    organizzativa**» cui attribuire il potere sostitutivo in caso di inerzia; se manca, il potere è del dirigente
    generale (o del dirigente preposto all'ufficio, o del funzionario di più elevato livello).
  - «Per ciascun procedimento, sul sito internet istituzionale dell'amministrazione è pubblicata, **in formato
    tabellare e con collegamento ben visibile nella homepage**, l'indicazione del soggetto o dell'unità organizzativa a
    cui è attribuito il potere sostitutivo».
  - Conseguenze per la misura [I]: (1) l'obbligo di indicare il titolare del potere sostitutivo è **di legge**, non
    solo dell'allegato ANAC; (2) la legge lo colloca in una tabella per procedimento collegata dalla home, non nella
    pagina dell'accesso civico: se la pagina dell'accesso civico non lo nomina, l'indicazione può stare altrove e la
    nostra misura, che legge solo quella pagina, non può concludere che manchi; (3) basta l'unità organizzativa: il
    nome di una persona non è richiesto dalla legge (lo chiede invece la riga «semplice» dell'all. 1 della del. 1310).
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
| RPCT per l'accesso semplice, nome del titolare del potere sostitutivo e recapiti | del. 1310/2016 all. 1, riga «semplice», con rinvio all'art. 2 c.9-bis l. 241/90 [V]; art. 2 c.9-bis l. 241/90: soggetto **o unità organizzativa**, per procedimento, in tabella collegata dalla home [V] | obbligo di legge (art. 2 c.9-bis) ripreso da ANAC nella pagina dell'accesso civico; nella misura, che legge solo quella pagina, è un elemento mancante (`missing_elements`), non un esito a sé [I] | segnalato come elemento mancante; la specifica pubblica 0.1 dice «violazione»: la scelta è la scheda D12 (`decisions/pending-2026-12/d12-civic-access.md`) |
| registro degli accessi (oggetto, data, esito, data della decisione) | LG ANAC 1309/2016 § 9 [V]; circ. 2/2017 § 9 [V]; del. 1310/2016 all. 1, che rinvia alle sole linee guida [V] | **soft law**: raccomandazione («è auspicabile», «dovrebbe»), non norma primaria [I] | `foia_register_missing`, `foia_register_stale` (> 6 mesi): raccomandazione non seguita, **mai** violazione di legge; contati a parte |

## 3. Da verificare
- Le scelte aperte su potere sostitutivo, nomi di persona, recapiti, enti dell'art. 2-bis, pagine condivise e sede
  dell'open data: scheda D12 (`decisions/pending-2026-12/d12-civic-access.md`).

- La circolare 1/2019 sulla fonte primaria.
- Se gli enti di diritto privato in controllo pubblico (art. 2-bis c.2) abbiano lo stesso obbligo sull'ufficio, «in
  quanto compatibile» (del. ANAC 1134/2017).
- La validazione giuridica complessiva (R2.5).
