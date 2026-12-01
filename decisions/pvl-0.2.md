# Decisioni aperte — metodo PVL pvl-0.2 (esenzioni di C1-bis e C1)

**Stato: proposte, nessuna applicata.** Decisione di Fabio (5/11/2026): la **validazione giuridica** di queste analisi
(D1-D9 e le righe [I] di ESENZIONI-PVL.md e PVL.md) si fa **alla fine delle nostre analisi**, in un unico passaggio con
il giurista (ROADMAP R2.5). Fino ad allora gli stati restano proposti e nessun numero di C1-bis o C1 si usa verso
un ente o in pubblico. Le decisioni prese entrano in
METODO.md, con una riga nel registro, nello stesso commit del codice che le applica. Gli stati proposti
sono già visibili, marcati come proposte, nella dashboard «exemptions»
(`visibilita_pa/dashboards/exemptions.py`).

Fonti e livelli di prova: [`normativa/ESENZIONI-PVL.md`](../normativa/ESENZIONI-PVL.md) (ipotesi E1-E15, fonti in
`normativa/prove/` con sha256). Numeri: `visibilita_pa/products/pvl/exemptions.py`, uscite in
`esiti/pvl-exemptions/2026-11-05/`. Livelli: [V] letto da noi nel testo ufficiale archiviato · [I] nostra
interpretazione · [R] riferito da altri, non riscontrato.

## Perché questa digressione

C1-bis («nessun avviso PVL», 649.925 CIG) e C1 («avviso senza link», 146.901 CIG) sono le irregolarità più
facili da misurare: bastano gli open data, senza nessuna richiesta di rete. Proprio per questo sono anche le
più facili da contestare. Chi riceve un numero grezzo di centinaia di migliaia di casi può rispondere che
quei contratti non dovevano avere l'avviso, e in buona parte avrebbe ragione. Lo smontiamo prima noi:
- ogni CIG finisce in **una sola famiglia** (regole in ordine fisso, nel codice);
- ogni famiglia ha uno **stato di esenzione** e il **motivo**;
- nel numero da comunicare restano solo le famiglie per cui non troviamo nessuna ragione legittima.

Il numero che ne esce è **per difetto**, e ogni esclusione è citabile.

Lo schema:

| stato | significato | si comunica come violazione? |
|---|---|---|
| `exempt_verified` | esente, con la norma letta da noi [V] | no |
| `exempt_interpretation` | esente per una nostra interpretazione di testi [V] | no, finché un giurista non la conferma |
| `system_defect` | assenza spiegata da un difetto della piattaforma o del suo avvio | no verso l'ente; sì come raccomandazione ad ANAC |
| `not_decidable` | il mirror non permette di decidere | no |
| `candidate_non_compliance` | nessuna ragione trovata | sì, ma solo dopo la verifica a campione (A4) |

## Situazione con le proposte (5/11/2026)

| stato proposto | CIG | quota dei 796.826 |
|---|---:|---:|
| esente per interpretazione [I] | 487.084 | 61,1% |
| non decidibile | 119.374 | 15,0% |
| difetto di sistema (avvio PCP) | 76.064 | 9,5% |
| **non conformità candidata** | **114.304** | **14,3%** |

---

## D1 — Contratti discendenti da accordo quadro o convenzione (famiglia B1): estendere R4

**Proposta.** I CIG senza avviso che hanno `cig_accordo_quadro` valorizzato, o modalità «discendente da
accordo quadro», passano da C1-bis a `not_decidable_framework_adhesion`, come le adesioni già escluse da R4.

**Numeri.** 468.980 CIG, pari al 72,2% di tutti i C1-bis. Spiegano 467.210 dei 484.818 C1-bis «aggiudicati»,
cioè il dato che finora ci sembrava il più grave.

**Perché.**
1. Hanno la stessa natura dei CIG che R4 esclude già. Nel mirror sono etichettati «AFFIDAMENTO DIRETTO» (99%):
   per questo R4, che guarda il tipo di procedura, non li ha presi. È un difetto della nostra regola, non dei dati.
2. L'Allegato I della del. ANAC 263/2023, cioè l'elenco chiuso degli avvisi da pubblicare (artt. 3.5 e 4.4),
   non ha nessuna scheda per l'adesione o il contratto attuativo [V per assenza].
3. La del. 582/2023 e i comunicati del 28/6/2024 e del 18/12/2024 trattano le adesioni come fattispecie a parte,
   sull'interfaccia web PCP [V].
4. La pubblicità legale è quella dell'accordo quadro o della convenzione a monte [I].

**Rischio di critica se NON lo facciamo.** Altissimo. Sette casi su dieci contestati con un argomento solido:
«è un ordinativo da convenzione Consip, l'avviso è quello della convenzione».

**Rischio se lo facciamo.**
- Un ente potrebbe usare la dicitura «da accordo quadro» per contratti che non lo sono.
- Contromisura (proposta): per gli enti con molti B1 verificare che `cig_accordo_quadro` punti a un CIG
  esistente, con avviso PVL. Si fa senza rete, con un join sul mirror.

**Resta aperto.**
- ~~Gli artt. 59 (accordi quadro) e 32 (SDA) vanno archiviati e letti.~~ Fatto il 1/12 sera (W1-16): vedi
  «Aggiornamento del 1/12 sera» in fondo. L'art. 111 c.3 dà base di legge [V] all'assenza di un avviso per CIG dei
  contratti attuativi di accordo quadro dell'art. 59 sopra soglia (circa 111.310 CIG di B1 su 468.980), ma chiede
  avvisi **raggruppati per trimestre**.
- Il punto [I] va confermato dal giurista (D7): resta [I] per le convenzioni (art. 26 l. 488/1999) e per il sotto
  soglia (art. 48 c.4).

**Raccomandazione:** sì, con la verifica del CIG «padre» come controllo.

## D2 — Affidamenti diretti sotto i 5.000 € (R5): da «da verificare» a esenzione verificata

**Proposta.** L'esito `to_verify_direct_award_under_5k` diventa `not_applicable_direct_award_under_5k`, esente [V].

**Numeri.** 277.934 CIG, già fuori dal conteggio di C1-bis: per il numero non cambia nulla. Cambia lo stato
dichiarato, che diventa una motivazione esplicita e non più un dubbio nostro.

**Perché.**
- L'Allegato I della del. 263 prevede la scheda AD3 solo per gli affidamenti diretti «di importo pari o
  superiore a cinquemila euro» [V].
- Sotto quella soglia c'è la scheda AD5 sull'interfaccia web PCP: com. 10/1/2024; com. 18/6/2025, che la proroga
  senza termine [V]. AD5 non è tra gli avvisi da pubblicare [V per assenza].

**Rischio.** Basso. Il com. 10/1/2024 dice che il codice «non prevede deroghe» alla digitalizzazione. Ma la
digitalizzazione, cioè l'acquisizione del CIG, avviene comunque: ciò che manca è la pubblicazione, che
l'Allegato I non prevede.

**Raccomandazione:** sì.

## D3 — Scheda NAG (famiglia L2): aggiungerla a R7 come «scheda senza campo link»

**Proposta.** R7 oggi riconosce le schede senza link con «0% di CIG con link su almeno 1.000 CIG», e prende solo
A3_6. La soglia diventa **≤ 0,1%** e prende anche NAG.

**Numeri.** NAG: 1 CIG con link su 42.956. I CIG con la sola scheda NAG sono 13.003, che escono da C1.

**Perché.** Un solo CIG su quasi 43.000 vuol dire che la scheda, di fatto, non ha il campo; l'unico caso con
link è con ogni probabilità un'anomalia. Con la regola «0%», un singolo dato sporco basta a tenere dentro
13.000 casi che non sono violazioni dell'ente.

**Rischio.**
- Non sappiamo con certezza che cosa sia NAG: probabilmente «non aggiudicazione» [R].
- NAG non compare nell'Allegato I [V per assenza]. Se fosse un avviso dovuto con link, staremmo togliendo
  violazioni vere.
- Prima di applicarla bisogna trovare la documentazione della scheda (tracciato PCP o FAQ ANAC).

**Raccomandazione:** sì, ma dopo aver trovato il significato di NAG. Fino ad allora `not_decidable`.

## D4 — Avvio della PCP, gennaio-febbraio 2024 (famiglie L1 e in parte B4): categoria a parte

**Proposta.** Nuovo stato `system_defect_pcp_startup` per i C1 pubblicati prima dell'1/3/2024. Non entrano nel
conteggio verso gli enti: si presentano come un risultato a sé, con una raccomandazione ad ANAC. Stessa
valutazione per gli affidamenti diretti da 5.000 € senza avviso (B4), che sono al 99% di gennaio-marzo 2024.

**Numeri.**
- L1: 76.064 CIG, il 52% dei C1.
- In quei due mesi la quota di avvisi senza link è del 55-58%; da marzo 2024 scende all'1,5-4%.
- B4: 14.159 CIG; dopo marzo 2024 ne restano circa 10.

**Perché.**
- Un salto da circa il 57% al 3% in un mese non è il comportamento di migliaia di enti: è un cambiamento del
  sistema, come il campo non obbligatorio o le schede compilate in fretta al passaggio da SIMOG a PCP.
- Nessuna fonte esenta dal link [V per assenza]: **non è un'esenzione**, ed è giusto dirlo. Attribuirlo ai
  singoli enti però sarebbe ingiusto e facile da smontare.

**Alternative.**
- (a) Lasciarli come non conformità: rischio di critica alto.
- (b) Escluderli in silenzio: perderemmo un'informazione vera.
- (c) Categoria a parte, con trasparenza: è la proposta.

**Resta aperto.** Il confine dell'1/3/2024 è empirico. Va scritto con il grafico mensile (è nella dashboard)
e va fissata la regola: mese di soglia = il primo mese con quota sotto il 10%.

**Raccomandazione:** (c).

## D5 — C1-bis senza esito della procedura: separarli

**Proposta.** I C1-bis con `result` vuoto e nessuna data di comunicazione dell'esito passano a
`not_decidable_no_result`.

**Numeri.**
- Esito vuoto: 165.097 C1-bis in tutto.
- Negoziate senza bando (B5): 72.782, di cui 71.904 senza esito.
- Procedure con bando (B6): 46.626, di cui il 99,6% senza esito.

**Perché.**
- Per le negoziate senza bando l'unico avviso dovuto è quello di esito (art. 50 c.9; scheda A2.29) [V]. Senza
  aggiudicazione non è ancora dovuto [I].
- Per le procedure con bando l'avviso era dovuto all'indizione. Ma senza esito, a più di 90 giorni (R3), il
  caso può essere:
  - una procedura mai partita, con CIG acquisito e poi abbandonato;
  - un appalto specifico in un sistema dinamico, dove il bando è sull'istitutivo (E15; art. 32 c.6 e c.8 letti il
    1/12 sera [V]: niente nuovo bando, ma l'avviso di aggiudicazione resta dovuto, art. 111 c.4 [V]);
  - un lotto di una gara multilotto. Solo 241 CIG hanno un altro lotto in PVL.

**Rischio.**
- Se lo facciamo, escono dal conteggio anche violazioni vere. Le B6 con bando dovuto e mai pubblicato sono
  esattamente il caso Telese Terme (del. ANAC 529/2025).
- Proposta di equilibrio: B5 senza esito → `not_decidable`; B6 senza esito resta `candidate_non_compliance`,
  ma solo dopo la verifica a campione A4 (1 per mese), che deve escludere SDA e procedure abbandonate.

**Raccomandazione:** sì per B5; B6 resta candidata, con A4 obbligatoria prima di ogni uso.

**Verifica A4 (W1-4, 1/12, rifatta il 2/12 con `exemptions-0.2.1`; `esiti/pvl-exemptions/2026-12-01/`).** Solo mirror
locale, un CIG per mese: 31 B6.
- 1 senza spiegazione nel mirror (`unexplained_in_mirror`), 9 appalti specifici SDA (8 SDAPA farmaci), 21 senza esito
  né aggiudicazione (`unresolved_no_outcome`). Limite basso 1/31 (3,2%, Wilson 0,6-16,2%), limite alto 22/31 (71,0%,
  53,4-83,9%).
- I 21 senza esito sono tutti CIG perfezionati, con la scadenza delle offerte già passata alla data del mirror: la
  procedura risulta avviata, quindi «mai partita» non è l'unica lettura. Il mirror però non dice se la gara è deserta,
  revocata, non ancora aggiudicata o se l'avviso manca. La regola A4 che li lascia «non decisi» è prudente, non neutrale.
- 7 dei 21 sono RdO del MePA (`CONSIP_RDO_*`). Su tutti i 46.626 B6: 20.624 RdO del MePA (44%), 10.206 SDAPA farmaci
  (22%, E15), 74 altre gare Consip, 15.722 altre; 46.446 senza esito (99,6%), di cui 45.724 con la scadenza delle
  offerte passata; il perfezionamento c'è in tutti, quindi non distingue.
- Da chiarire prima di usare B6 verso un ente: se il flusso delle RdO del MePA genera un avviso PVL, e come trattare
  le SDAPA farmaci (E15), che da sole valgono il 22% di B6.

## D6 — Stati proposti per famiglia (base della dashboard)

| famiglia | CIG | stato proposto | ipotesi | decisione collegata |
|---|---:|---|---|---|
| B1 discendente da accordo quadro/convenzione | 468.980 | exempt_interpretation | E2 | D1, D7 |
| B2 sola tracciabilità (P5) | 5.101 | exempt_interpretation | E3 | D7 |
| B3 settori speciali | 4.227 | not_decidable | E9 | D8 |
| B4 affidamento diretto ≥ 5.000 € non da accordo quadro | 14.159 | candidate_non_compliance | E1 (soglia) | D4: 99% gen-mar 2024 |
| B5 negoziata senza bando | 72.782 | not_decidable | E7, E8 | D5 |
| B6 procedura con bando | 46.626 | candidate_non_compliance | E8, E15 | D5, A4 |
| B7 altre procedure | 38.050 | not_decidable | E4, E5 | D9 |
| L1 avvio PCP gen-feb 2024 | 76.064 | system_defect | E10 | D4 |
| L2 solo NAG | 13.003 | exempt_interpretation | E11 | D3 |
| L3 in house con altre schede | 111 | not_decidable | E6 | — |
| L4 solo modifiche contrattuali | 2.173 | not_decidable | E12 | link nelle schede M1/M2 da trovare |
| L5 scheda AD dopo feb 2024 | 4.256 | candidate_non_compliance | AD3 nell'Allegato I | A4 |
| L6 solo esito sotto soglia (A2_x) | 49.263 | candidate_non_compliance | del. 263 art. 4.1 [V] | A4 |
| L7 altre schede | 2.031 | not_decidable | — | da vedere |

Con la proposta di D4, B4 passerebbe a `system_defect` per i mesi di avvio. Oggi la dashboard la mostra come
candidata: si vede scomponendo per mese.

## D7 — Il punto interpretativo centrale: «fuori dall'Allegato I = nessun obbligo»

Regge da solo circa 487.000 CIG: B1, B2 e NAG, più R5. È una nostra interpretazione [I].

- **A favore:** la del. 263 dice che si pubblicano gli avvisi «indicati nell'Allegato I» [V].
- **Contro:** il com. 10/1/2024 dice che il codice non prevede deroghe per fattispecie o soglie [V]. I comunicati
  regolano come si acquisisce il CIG, non se ne esenta la pubblicità.

**Proposta.** È la prima domanda per il giurista, scritta con le due letture e le fonti archiviate. Fino alla
risposta la dashboard la mostra come «[I]» e non come «esente [V]».

## D8 — Settori speciali sotto soglia (B3): restano non decidibili

L'art. 141 c.3 non richiama l'art. 50 [V], ma l'Allegato I ha schede per i settori speciali sotto soglia
(P2.17, A2.30, AD2.26) [V]. I testi indicano direzioni diverse, e i casi sono 4.227, quasi tutti senza esito.
**Proposta:** `not_decidable`, domanda al giurista.

## D9 — Altre procedure (B7): scomporre per CPV prima di decidere

Dei 38.050 CIG, il 56% è di società: possono essere contratti esclusi (E4, art. 56; schede P3_1-P3_3, assenti
dall'Allegato I), ma il mirror non ha un campo che lo dica. **Proposta:** scomposizione per CPV in pvl-0.2; gli
indizi sono servizi finanziari (66), legali (79.1) e immobili (70). Fino ad allora `not_decidable`.

## Riproducibilità

- Famiglie, regole e stati sono nel codice: tabella `FAMILIES` e `FAMILY_SQL` in `products/pvl/exemptions.py`.
  Un test verifica che ogni famiglia della regola abbia uno stato.
- Ogni uscita porta la versione del metodo, lo sha256 dell'ingresso del livello 0 e tutte le query eseguite
  (`queries.sql`).
- La dashboard mostra il commit del codice e i tre comandi che la rigenerano. Stessi ingressi danno la stessa
  pagina byte per byte: un test lo verifica.

## Domande per domani, in ordine
1. D1 (accordi quadro): sì, con controllo del CIG padre?
2. D4 (avvio PCP): categoria a parte, con soglia «primo mese sotto il 10%»?
3. D5: B5 senza esito non decidibile, B6 candidata con A4?
4. D2 e D3: R5 esenzione [V]; NAG in R7 dopo averne trovato il significato?
5. D7-D8: testo della domanda al giurista.
6. Ancora aperte da prima: regola «C5 statica» (link condiviso da gare diverse) e R8 (CIG serie «A»).

## Aggiornamento del 1/12 sera (W1-16): artt. 32, 59, 83, 88 e 111 letti

Gli stati proposti **non cambiano**: restano proposte fino alla decisione di Fabio (scheda D11 in
`decisions/pending-2026-12/d11-pvl-exemptions-dossier.md`) e alla validazione del giurista (R2.5). Cambia il livello
di alcune basi. Testi e righe in `normativa/PVL.md` §4 e `normativa/ESENZIONI-PVL.md` (E2, E15); file in
`normativa/prove/` con sha256, URL e ora in `normativa/prove/sources.csv`.

| punto | prima | dopo la lettura |
|---|---|---|
| D1 / E2, B1 (468.980 CIG) | [I] forte: «la pubblicità è quella dell'accordo quadro» | **[V] per gli accordi quadro dell'art. 59** nel regime del c.1 (artt. 84-85, sopra soglia): art. 59 c.2-5 (aggiudicazione tra le parti, senza bando) e **art. 111 c.3** (nessun avviso sui risultati per ciascun appalto basato sull'accordo; avvisi raggruppati per trimestre). Nel mirror è circa **111.310 CIG su 468.980** (23,7%; conteggio per tipo di padre del 1/12 notte, D11). [I] per le convenzioni (art. 26 l. 488/1999, 113.878 CIG), per il sotto soglia e per gli AQ del codice precedente (103.377), per i padri appalto specifico di SDA (24.652) e non determinabili (115.763). Nuovo controllo possibile: l'avviso trimestrale raggruppato esiste? (da cercare negli open data ANAC) |
| D5 / E15, B6 (46.626 CIG) | art. 32 «da leggere» | art. 32 c.6 lett. a e c.8 [V]: il bando è quello istitutivo del sistema, l'appalto specifico passa per invito. Art. 111 c.4 [V]: l'avviso di aggiudicazione di ogni appalto specifico è dovuto (raggruppabile per trimestre). La proposta di D5 (B6 candidata con A4) regge |
| D7, punto interpretativo centrale | «fuori dall'Allegato I = nessun obbligo» [I] | per la quota di B1 da accordi quadro dell'art. 59 sopra soglia (circa 111.310 CIG) la base non è più solo l'Allegato I: c'è l'art. 111 c.3 [V]. Per il resto di B1, per B2 (sola tracciabilità) e NAG resta [I] |
| C1 / C1-bis (scheda PVL) | art. 83 archiviato, non letto | art. 83 c.1 [V]: indizione con bando «salve le eccezioni di legge»; art. 88 c.1 [V]: l'avviso indica il collegamento ai documenti, disponibili «in modo gratuito, illimitato e diretto» |

