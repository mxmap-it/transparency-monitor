# Scheda normativa PVL — il link ai documenti di gara (versione 1.0, 6/11/2026)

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

## 4. Da fare

- Sottoporre a un giurista le righe [I] (C1 per gli AD, C2, C5, C8) prima delle prime PEC (ROADMAP R6).
- Archiviare e leggere l'art. 83 (contenuto dei bandi, Allegato II.6) e l'art. 225 c.2 (decorrenza del regime
  dal 1/1/2024), oggi citati dalla scheda di analisi-spesa-ict: `prove/dlgs36-art83.html` è archiviato ma non
  ancora letto per intero.
- Proporre a Fabio l'aggiornamento della scheda pubblica di analisi-spesa-ict con queste correzioni: è una
  pagina pubblicata di un altro repository, quindi non la si tocca senza il suo via.
