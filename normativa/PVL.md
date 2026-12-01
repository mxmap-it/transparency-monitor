# Scheda normativa PVL — il link ai documenti di gara (versione 1.1, 1/12/2026; 1.0 del 6/11)

Base giuridica delle caratteristiche C1-C9 della [`SPECIFICA.md`](../SPECIFICA.md) §3.1. Integra la scheda
già verificata di analisi-spesa-ict (`docs/progetto/normativa-documenti-gara/`, v. 1.0 del 4/11/2026, prove
in `report/metodo/prove-normativa/`) con le verifiche di ROADMAP R2.1.

**Livelli di affermazione** (SPECIFICA §0-bis):
- **[V] verificato**: letto da noi nel testo ufficiale, archiviato con sha256 in [`prove/`](prove/SHA256SUMS);
- **[I] interpretazione nostra**: deduzione da testi [V], dichiarata come tale e da sottoporre a un giurista
  prima di qualunque uso verso terzi;
- **[R] riferito**: lo dice una fonte secondaria, non lo abbiamo riscontrato.

## 1. Correzione rispetto alla bozza del 5/11

La specifica attribuiva alla **del. ANAC 529/2025** l'idea che un link generico rende la pubblicità «solo
apparente» e i requisiti del link (permalink, https, nessuna credenziale, diretto all'atto). **È falso.**

- La delibera [V] (n. 529 del 10/12/2025, fascicolo 2426/2025; `prove/anac-delibera-2025-529.pdf`) è un
  **caso di vigilanza** sul Comune di Telese Terme: una procedura aperta (servizio SAI) **mai pubblicata in
  BDNCP**, con CIG rimasto «non perfezionato» (B254E73953). ANAC accerta il contrasto con gli artt. 1, 17-21,
  23, 27, 83, 84 e 85 del codice e la lesione del principio di accesso al mercato (art. 3).
- Formule come «pubblicità solo apparente» e i requisiti tecnici del link sono **valutazioni dell'autore**
  dell'articolo di dsgaonline (14/2/2026), non contenuto della delibera [V: confronto fra le due fonti].
- La delibera resta utile per due ragioni:
  1. è il precedente per l'irregolarità più grave del livello 0, la **procedura senza pubblicità legale**
     (CIG non perfezionato) (§3);
  2. mostra come ANAC agisce [V]: trasmette la delibera al **Segretario generale/RPCT e ai RUP** e chiede un
     riscontro entro **30 giorni**. È il modello che la nostra vigilanza proattiva segue rivolgendosi agli
     enti (SPECIFICA §6).

## 2. La norma primaria sul link: art. 85 c.4 d.lgs. 36/2023

Testo vigente al 5/11/2026, in vigore dal 1/4/2023, senza modifiche del correttivo d.lgs. 209/2024 al comma 4
[V, `prove/dlgs36-art85.html`]. In sintesi: bandi e avvisi sono trasmessi alla BDNCP, che li pubblica; **dopo
la pubblicazione, le stazioni appaltanti rendono accessibili i documenti di gara attraverso il collegamento
ipertestuale comunicato alla Banca dati**, garantendone l'accesso e la disponibilità fino al completamento della
procedura e all'esecuzione del contratto; gli effetti giuridici decorrono dalla pubblicazione in BDNCP.

Questa è la base **di legge**. La del. 263/2023 art. 6.2 [V, scheda di analisi-spesa-ict] ripete la stessa
regola nel provvedimento attuativo, e l'art. 27 c.3 [V] chiede che la documentazione sia «costantemente
accessibile attraverso il collegamento» con la BDNCP.

**Perimetro.** Gli artt. 83-90 stanno nel Libro II, Parte V, Titolo II («I bandi, gli avvisi e gli inviti»)
[V, `prove/dlgs36-art84.html`]; l'art. 84 riguarda il sopra soglia (rinvio all'art. 14). Per il **sotto soglia**
l'art. 50 vigente (in vigore dal 31/12/2024) [V, `prove/dlgs36-art50.html`]:
- c.8: bandi e avvisi di pre-informazione si pubblicano a livello nazionale **con le modalità dell'art. 85**,
  senza trasmissione all'Ufficio UE;
- c.9: l'**avviso sui risultati** delle procedure dell'articolo si pubblica con le modalità del c.8.

[I] Il c.9 riguarda «le procedure di affidamento di cui al presente articolo», cioè anche gli **affidamenti
diretti** del c.1 lett. a)-b): l'obbligo dell'art. 85 c.4 (link accessibile fino all'esecuzione) arriva quindi
agli AD attraverso l'avviso di risultato. È coerente con la scheda di analisi-spesa-ict, che sugli AD dava
l'art. 88 come incerto e l'art. 27 c.3 e la del. 263 come certi; ora la catena ha anche una norma primaria.

## 3. Le caratteristiche C1-C9 con la base corretta

| # | caratteristica | base | livello |
|---|---|---|---|
| C1 | il campo link esiste nell'avviso | art. 85 c.4 (il collegamento «comunicato alla Banca dati»), art. 50 c.8-9 per il sotto soglia; del. 263 art. 6.2; del. 264 All. 1 | [V] testo; [I] applicazione agli AD |
| C1-bis | **la procedura è pubblicata** in BDNCP (CIG perfezionato) | art. 27 c.1-2; artt. 84-85; precedente **del. 529/2025** | [V] |
| C2 | link valido, https, senza credenziali, login o CAPTCHA | art. 85 c.4 («rendono accessibili … garantendone l'accesso») | [V] testo; [I] «accesso» = senza credenziali. https: buona pratica, **non obbligo** dimostrato |
| C3 | raggiungibile (DNS, TLS, HTTP 200 reale) | art. 85 c.4; art. 27 c.3 («costantemente accessibile») | [V] |
| C4 | stabile nel tempo | art. 85 c.4 («disponibilità fino a…»); art. 27 c.3 | [V] testo; [I] «permalink» come conseguenza |
| C5 | porta ai documenti della **specifica** procedura | art. 85 c.4 (documenti accessibili «attraverso il collegamento») | [I]: un link a una home o a un elenco non rende accessibili i documenti attraverso il collegamento. **Nessuna fonte ANAC lo dice in questi termini** [R: dsgaonline] |
| C6 | i documenti ci sono e sono completi | art. 85 c.4; art. 88 c.1; del. 264 All. 1 (atti per gli AD) | [V] |
| C7 | disponibile fino al completamento della procedura e all'esecuzione del contratto | **art. 85 c.4** [V]; del. 263 art. 6.2 [V]; 5 anni ex art. 8 c.3 d.lgs. 33/2013 per la parte trasparenza [V] | [V] |
| C8 | indicizzabile e indicizzata | art. 9 c.1 d.lgs. 33/2013 per le **sezioni AT** [V]; per il link PVL **indicatore**, non violazione | [I] |
| C9 | effetti giuridici dalla pubblicazione in BDNCP | art. 27 c.2; art. 85 c.4 | [V] |

**Conseguenza di metodo.** Ogni pagina di violazione e ogni PEC cita la base con il suo livello. Una violazione
fondata solo su [I] (C5, C8) si presenta come «rilievo» con la nostra interpretazione dichiarata, mai come
violazione accertata, finché un giurista non la valida.

## 4. Letture del 1/12/2026 sera (W1-16): artt. 83, 88, 32, 59 e 111

Testi vigenti su Normattiva, archiviati in [`prove/`](prove/SHA256SUMS); URL, ora e User-Agent di ogni file in
[`prove/sources.csv`](prove/sources.csv) (strumento `tools/norms/archive_norm.py`, una richiesta per file con il ritmo
condiviso). L'art. 83 era già archiviato dal 5/11 e ora è letto per intero.

| articolo | che cosa dice [V] | che cosa cambia per la scheda |
|---|---|---|
| **83** c.1-3 (in vigore dal 1/4/2023; `dlgs36-art83.html`) | «Tutte le procedure di scelta del contraente sono indette mediante bandi o avvisi di gara, **salve le eccezioni di legge**. Nei bandi o negli avvisi è indicato il codice identificativo di gara (CIG) acquisito attraverso la Banca dati nazionale dei contratti pubblici»; contenuti dall'all. II.6; bandi tipo ANAC | C1-bis: è la regola generale di indizione con bando; le eccezioni di legge (negoziata senza bando, art. 76; affidamento diretto, art. 50 c.1 lett. a-b; appalti basati su accordo quadro, art. 59; appalti specifici di un sistema dinamico, art. 32) sono le esenzioni di `ESENZIONI-PVL.md` |
| **88** c.1 (dal 1/4/2023; `dlgs36-art88.html`) | dalla pubblicazione dell'avviso «i documenti di gara sono resi disponibili in forma digitale, in modo **gratuito, illimitato e diretto**. L'avviso e l'invito a confermare l'interesse **indicano il collegamento ipertestuale** presso il quale i documenti di gara sono accessibili» | C1 per gli avvisi di **indizione**: base [V] diretta (il link deve stare nell'avviso). C2: «gratuito, illimitato e diretto» è testo [V] contro login, credenziali e pagamenti per i documenti di gara. Per gli avvisi di **esito** e per gli AD l'art. 88 non parla: resta la catena art. 85 c.4 + art. 50 c.9 [I] (§2) |
| **48** c.4 (già archiviato) | al sotto soglia «si applicano, se non derogate dalla presente Parte, le disposizioni del codice» | artt. 88 e 111 valgono anche sotto soglia, salvo deroga della Parte I del Libro II [I, forte] |
| **32** c.2, 6, 8, 12 (dal 1/4/2023; `dlgs36-art32.html`) | sistema dinamico di acquisizione (SDA): aggiudicazione con le norme della procedura ristretta (c.2); per aggiudicare appalti nel sistema le stazioni appaltanti «pubblicano un **avviso di indizione** di gara precisando che si tratta di un sistema dinamico» e offrono accesso «libero, diretto e completo ai documenti di gara a norma dell'articolo 88» (c.6); per ogni appalto specifico **invitano** tutti i partecipanti ammessi (c.8) | appalto specifico in SDA: il bando è quello istitutivo, l'appalto specifico passa per invito, senza un nuovo bando (E15 in `ESENZIONI-PVL.md`) |
| **59** c.2-5 (dal 31/12/2024; `dlgs36-art59.html`) | gli appalti basati su un accordo quadro si aggiudicano con le procedure dell'articolo tra le stazioni appaltanti indicate nell'indizione e gli operatori dell'accordo: entro le condizioni dell'accordo (operatore unico), oppure senza o con riapertura del confronto competitivo, con consultazione **per iscritto** degli operatori parti dell'accordo | contratto attuativo di accordo quadro: nessun nuovo bando (E2) |
| **111** c.1, 3, 4 (dal 31/12/2024; `dlgs36-art111.html`) | c.1: avviso sui risultati entro 30 giorni dalla sottoscrizione del contratto o dell'accordo quadro; **c.3: per gli accordi quadro dell'art. 59 le stazioni appaltanti «sono esentate dall'obbligo di inviare un avviso sui risultati» di ciascun appalto basato sull'accordo e raggruppano gli avvisi su base trimestrale**, entro 30 giorni dalla fine del trimestre; c.4: per ogni appalto basato su un SDA l'avviso di aggiudicazione si invia entro 30 giorni, con facoltà di raggruppamento trimestrale | E2: l'assenza di un avviso **per CIG** dei contratti attuativi di accordo quadro ex art. 59 ha base di legge [V], nel regime del c.1 (avvisi degli artt. 84-85, sopra soglia); resta dovuto l'avviso **trimestrale raggruppato** (che il mirror per CIG non mostra). Nel mirror la quota [V] è circa 111.310 CIG di B1 su 468.980 (scheda D11, `d11-b1-parent-split.csv`). Le convenzioni Consip (art. 26 l. 488/1999) non sono accordi quadro dell'art. 59: per loro resta [I], come per il sotto soglia e per gli AQ del codice precedente. E15: per gli appalti specifici in SDA l'avviso di aggiudicazione **è dovuto** (anche raggruppato): non sono esenti dall'avviso di esito |

## 5. Da fare

- Sottoporre a un giurista le righe [I] (C1 per gli AD, C2, C5, C8) prima delle prime PEC (ROADMAP R6), con le letture
  del §4 (dossier: scheda D11, `decisions/pending-2026-12/d11-pvl-exemptions-dossier.md`).
- Art. 225 c.2 (decorrenza dal 1/1/2024): archiviato dal 5/11 (`prove/dlgs36-art225.html`) e letto in
  `ESENZIONI-PVL.md` §1. Il rinvio «da archiviare» della regola R2 in METODO.md è corretto dal 2/12 (commit
  906b56b): ora punta a `prove/dlgs36-art225.html` e a `ESENZIONI-PVL.md` §1.
- Trovare se gli avvisi trimestrali raggruppati dell'art. 111 c.3 e c.4 esistono negli open data ANAC (schede e
  campi), per poter controllare E2 ed E15 senza rete.
- Proporre a Fabio l'aggiornamento della scheda pubblica di analisi-spesa-ict con queste correzioni: è una
  pagina pubblicata di un altro repository, quindi non la si tocca senza il suo via.
