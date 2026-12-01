# Esenzioni dall'avviso PVL e dal link: inventario (A1) e copertura stimata (A2) — 5/11/2026, letture del 1/12 sera

Obiettivo: separare, dentro `C1bis_no_pvl_notice` (649.925 CIG) e `C1_no_link` (146.901 CIG) del livello 0
(`METODO.md`, pvl-0.1), le **esenzioni legittime** o le **assenze spiegate dal sistema** dalle **non
conformità candidate**. Numeri e query: [`esiti/pvl-exemptions/2026-11-05/README.md`](../esiti/pvl-exemptions/2026-11-05/README.md),
modulo `visibilita_pa/products/pvl/exemptions.py`.

Livelli (come `PVL.md`): **[V]** letto da noi nel testo ufficiale archiviato in [`prove/`](prove/SHA256SUMS);
**[I]** interpretazione nostra da testi [V], da far validare a un giurista; **[R]** riferito da fonte
secondaria o da pagina web non normativa, non riscontrato nel testo; **da trovare**: fonte non reperita.

## 1. Che cosa dicono le fonti (lettura fatta il 5/11/2026)

- **Elenco chiuso degli avvisi da pubblicare.** Del. ANAC 263/2023, artt. 3.5 e 4.4: i bandi e gli avvisi da
  pubblicare sono quelli **indicati nell'Allegato I** [V, `anac-delibera-2023-263.pdf`,
  `anac-delibera-2023-263-allegato1.pdf`]. L'Allegato I elenca le schede P1.x, P2.x, P7_1, P7_3, P1_15, P3_4/5,
  P4, A3_4-A3_6, A1.29-A1.37, A2.29-A2.37, AD1.25-28, AD2.25-28, **AD3 (AD «di importo pari o superiore a
  cinquemila euro»)**, M1, M2 [V]. **Non** vi compaiono: AD5 (AD < 5.000 €), P3_1-P3_3 (contratti esclusi),
  P5 (sola tracciabilità), schede di adesione ad accordo quadro/convenzione, NAG [V per assenza].
- **Sotto soglia**: la BDNCP pubblica «in estratto riportando il collegamento ipertestuale di cui all'articolo 85
  comma 4» (del. 263 art. 4.1) [V]; art. 50 c.8-9 rinvia all'art. 85 [V, già in `PVL.md`].
- **Regime transitorio dell'interfaccia web PCP** [V]: del. 582/2023 (fino al 30/6/2024: CIG ai soli fini di
  tracciabilità; fattispecie della del. 214/2022, ora 584/2023; **adesione ad AQ e convenzioni** con bando
  entro il 31/12/2023; ripetizioni art. 76 c.6); com. 10/1/2024 (AD < 5.000 € con **scheda AD5** fino al
  30/9/2024); com. 28/6/2024 e 18/12/2024 (proroghe al 31/12/2024 e al 30/6/2025, estensione alle adesioni ad
  AQ/convenzioni pubblicati dal 1/1/2024; A3_6 per l'in house; P5 a regime); com. 18/6/2025 (proroga **senza
  termine** per AD < 5.000 € e fattispecie del. 584, «non è consentito l'inserimento ex post»). Pagina PCP
  aggiornata al 29/9/2025: AD5, P3_1-P3_3, P5 sull'interfaccia web; parla di «procedure non soggette a pubblicità
  a valore legale» per le correzioni CM1/CM2 [V testo della pagina, ma pagina web: valore informativo].
- **Attenzione**: questi comunicati regolano **come si acquisisce il CIG e si trasmettono i dati**, non
  esentano espressamente dalla pubblicità legale. Il com. 10/1/2024 dice anzi che il codice «non prevede ipotesi
  di deroga o di esenzione» dalla digitalizzazione per fattispecie o soglie [V]. L'esenzione dall'avviso nasce
  quindi dall'elenco chiuso dell'Allegato I del. 263 combinato con le norme del codice, non dai comunicati [I].
- **Contratti esclusi**: art. 13 c.2 (il codice non si applica ai contratti esclusi, attivi, gratuiti) [V];
  art. 56 (esclusi nei settori ordinari, lett. a-q, c.2) [V]; art. 7 c.4 (cooperazione tra amministrazioni) [V];
  artt. 136, 139 (difesa/sicurezza, secretati) [V]; artt. 142-144, 149 c.3-4 (settori speciali) [V]. La del.
  584/2023 dice per ciascuna fattispecie se serve il CIG e il contributo (per gran parte delle lettere dell'art.
  56 e per artt. 136, 139, 142: CIG sì) [V]; nessuna di queste ha una scheda di pubblicità nell'Allegato I [V].
- **Settori speciali**: art. 141 c.3 elenca le parti del Libro I-II applicabili e **non** vi include l'art. 50
  [V]; art. 153 c.1 lett. e) applica l'art. 85 [V]; artt. 159 (link ai documenti), 163-164 (avvisi di
  aggiudicazione, con rinvio all'art. 85 per la pubblicazione nazionale) [V]. L'Allegato I ha comunque schede
  sotto soglia per i settori speciali (P2.2, P2.17, A2.30, AD2.26) [V].
- **Negoziata senza bando**: art. 76 [V] e art. 50 c.1 lett. c)-e) (inviti) [V, `dlgs36-art50.html`]: nessun
  bando; resta l'avviso sui risultati (art. 50 c.9; A2.29 nell'Allegato I) [V].
- **Decorrenza**: art. 225 c.2 dà efficacia dal 1/1/2024 a artt. 19-36 (digitalizzazione, artt. 27-28 compresi)
  [V, `dlgs36-art225.html`]; del. 263 art. 9.3 [V]. Il testo che leggiamo dell'art. 225 c.1 indica anche
  «Dal 1° gennaio 2024, acquistano efficacia gli articoli 27, 81, 83, 84 e 85» [V].

## 2. Tabella delle ipotesi

«Esenta» = **A** l'avviso PVL (quindi copre C1-bis), **L** solo il link (copre C1). «Copertura» = CIG del
livello 0 che il riconoscimento nei campi del mirror attribuisce all'ipotesi (famiglie del RAPPORTO, ogni CIG
in una sola famiglia).

| # | ipotesi | esenta | fonte (articolo/punto) | livello | riconoscimento nel mirror | copertura stimata |
|---|---|---|---|---|---|---|
| E1 | **AD < 5.000 €** (scheda AD5, interfaccia web PCP) | A | Del. 263 All. I: AD3 solo da 5.000 € [V]; com. 10/1/2024 (AD5) [V]; com. 18/6/2025 [V] | **[V]** testo; [I] che l'assenza dall'All. I = nessun obbligo | `procedure='AFFIDAMENTO DIRETTO' AND amount<5000` | già fuori (R5: 277.934). Resta da riclassificare R5 da «to_verify» a «non applicabile» |
| E2 | **Contratti discendenti da AQ/convenzione** (adesione, contratto attuativo senza confronto competitivo) | A | All. I del. 263: nessuna scheda di adesione [V per assenza]; del. 582/2023 e com. 28/6/2024, 18/12/2024 li trattano come fattispecie a parte [V]; la pubblicità è quella dell'AQ/convenzione [I]. **1/12 sera:** art. 59 c.2-5 (aggiudicazione tra le parti dell'accordo, senza bando) [V]; **art. 111 c.3: per gli accordi quadro dell'art. 59 nessun avviso sui risultati per ciascun appalto, ma avvisi raggruppati per trimestre** [V] | **[V]** per gli AQ dell'art. 59 nel regime del c.1 (avvisi degli artt. 84-85, sopra soglia): niente avviso per CIG, avviso trimestrale dovuto; **[I]** per le convenzioni (art. 26 l. 488/1999), per il sotto soglia (art. 48 c.4) e per gli AQ del codice precedente | `cig_accordo_quadro<>''` oppure `modalita_realizzazione LIKE '%DISCENDENTE DA ACCORDO QUADRO%'` (nel mirror sono etichettati «AFFIDAMENTO DIRETTO») | **C1-bis 468.980** (72,2%); C1 ~2.400. Per tipo di padre (1/12 notte, `decisions/pending-2026-12/d11-b1-parent-split.csv`): AQ del nuovo codice con lotto ≥ 140.000 € circa **111.310 [V]**; AQ sotto soglia o del codice precedente 103.377, convenzioni 113.878, padre appalto specifico di SDA 24.652, non determinabile 115.763, tutti [I] |
| E3 | **CIG ai soli fini di tracciabilità** (P5) | A | del. 582/2023; com. 28/6/2024 (P5 a regime) [V]; P5 assente dall'All. I [V] | [V] testo; [I] effetto | `modalita_realizzazione='SOLA TRACCIABILITA''` | C1-bis 5.101 |
| E4 | **Contratti esclusi** (art. 13 c.2, art. 56, art. 7 c.4, artt. 142-144, 149 c.3) — schede P3_1-P3_3 | A | artt. citati [V]; del. 584/2023 tabella [V]; P3_1-3 assenti dall'All. I [V]; pagina PCP [V, informativa] | [V] norma; [I] effetto | **nessun campo dedicato** nel mirror CIG. Indizi: procedura «ALTRA PROCEDURA A FASE UNICA/PIÙ FASI», CPV (es. 66 servizi finanziari, 79.1 legali, 70 immobili) | **da stimare**: tetto B7 = 38.050 (non tutto esclusi) |
| E5 | **Difesa/sicurezza esclusi, contratti secretati** (artt. 136 c.1-2, 139) | A | artt. 136, 139 [V]; del. 584 (CIG sì, contributo no) [V] | [V] norma; [I] effetto | nessun flag; indizi: ente «stato/amm. centrali», CPV 35 | non stimabile; CPV 35 in C1-bis: 2.033 |
| E6 | **In house** (art. 7 c.2; scheda A3_6) | L | A3_6 **è** nell'All. I (art. 7) [V]: l'avviso è dovuto; il campo link manca nella scheda [empirico: 0/31.804 CIG con link] | [V] avviso dovuto; [I] link non esigibile | `schemas` contiene A3_6 | già R7 (27.701); C1 con A3_6+altre: 111 |
| E7 | **Negoziata senza bando** (art. 76; art. 50 c.1 c-e) | A per il **bando**, non per l'esito | art. 76, art. 50 [V]; esito: art. 50 c.9 + A2.29 [V] | [V] | `procedure LIKE '%SENZA PREVIA%'`: senza esito (`result=''`) l'avviso di esito non è ancora dovuto [I] | C1-bis 72.782 (71.904 senza esito): **non esenti**, ma non decidibili finché non c'è l'aggiudicazione |
| E8 | **Procedura non conclusa** (nessun esito comunicato), qualunque tipo | A per l'avviso di **esito** | art. 50 c.9 / art. 111 / art. 163 c.2 legano l'avviso alla conclusione [V] | [I] | `result=''` e nessuna `DATA_COMUNICAZIONE_ESITO` | C1-bis con esito vuoto 165.097 (B5-B7 ~154.000) |
| E9 | **Settori speciali sotto soglia** (imprese pubbliche) | A? | art. 141 c.3 non richiama l'art. 50 [V]; ma All. I ha schede SS sotto soglia (P2.17, A2.30, AD2.26) [V] | **[I] dubbio** | `settore='SETTORI SPECIALI'` | C1-bis 4.227 (B3); C1 4.577 |
| E10 | **Avvio PCP gen-feb 2024** (transitorio di fatto, CIG SIMOG/PCP, schede compilate senza link) | L (e A per i pochi AD) | del. 582/2023 (gare avviate entro il 31/12/2023 restano su SIMOG) [V]; nessuna fonte esenta dal link [V per assenza] | **[I]**: non è un'esenzione, è un difetto d'avvio da dichiarare | `published < 2024-03-01` | C1 **76.064** (52%); C1-bis AD gen-mar 2024 ~14.150 (B4) |
| E11 | **Scheda NAG** (avviso senza campo link di fatto) | L | NAG assente dall'All. I [V per assenza]; significato della sigla **da trovare** (prob. «non aggiudicazione») [R] | [R] | `schemas='NAG'` (1 CIG con link su 42.956: per questo R7 non l'ha presa) | C1 **13.003** |
| E12 | **Modifiche contrattuali** (M1/M2) senza altri avvisi | L? | M1_, M2_ nell'All. I [V]; obbligo di link per l'avviso di modifica **da trovare** | [R] | solo schede M1/M2 | C1 2.173 |
| E13 | **Ripetizione servizi analoghi** (art. 76 c.6) di gare pre-2024 | A? | del. 582/2023, com. 28/6/2024 (interfaccia web) [V]; effetto sulla pubblicità [I] | [I] | `IPOTESI_COLLEGAMENTO='RIPETIZIONE DI LAVORI O SERVIZI ANALOGHI'` | C1-bis 324; C1 276 |
| E14 | **Somma urgenza / protezione civile** (art. 140) | nessuna esenzione trovata | art. 140 [V] non deroga agli artt. 27/50 | [V] (nessuna esenzione) | `MOTIVO_URGENZA` | trascurabile (C1-bis < 100) |
| E15 | **Appalti specifici in SDA / lotti di gare multilotto** | A per il **bando** (è sull'istitutivo), **non** per l'esito | art. 32 c.6 lett. a (avviso di indizione del sistema) e c.8 (invito per ogni appalto specifico) [V, letto il 1/12 sera]; art. 111 c.4: avviso di aggiudicazione per ogni appalto basato su SDA, raggruppabile per trimestre [V] | [V] bando; l'avviso di esito resta dovuto | procedure ristretta < 40k, `lotti>1` | in B6: 25.071 CIG di gare multilotto, ma solo 241 con un altro lotto in PVL |

## 3. Che cosa resta, dopo le ipotesi (copertura per famiglia)

| famiglia | CIG | lettura |
|---|---|---|
| C1-bis B1 discendenti da AQ/convenzione | 468.980 | **E2**: da togliere da C1-bis come R4 (stessa natura, etichetta diversa) |
| C1-bis B2 sola tracciabilità | 5.101 | **E3**: esente |
| C1-bis B3 settori speciali | 4.227 | E9, dubbio; 97% senza esito |
| C1-bis B4 AD ≥ 5.000 € non da AQ | 14.159 | 99% pubblicati gen-mar 2024 (E10): difetto d'avvio; dopo marzo 2024 ~10 CIG |
| C1-bis B5 negoziata senza bando | 72.782 | E7/E8: 99% senza esito → «non decidibile» più che violazione |
| C1-bis B6 procedura con bando (aperta, ristretta, …) | 46.626 | **non conformità candidata** (il bando era dovuto); 99,6% senza esito: anche procedure mai avviate o SDA (E15) |
| C1-bis B7 altre procedure (fase unica, più fasi) | 38.050 | E4 possibile (56% enti-società); da scomporre per CPV |
| C1 L1 avvio PCP gen-feb 2024 | 76.064 | E10: difetto d'avvio, da presentare a parte |
| C1 L2 solo NAG | 13.003 | E11: scheda senza link, come A3_6 |
| C1 L3-L4 in house misto, sole modifiche | 2.284 | E6/E12 |
| C1 L5 schede AD dopo feb 2024 | 4.256 | **non conformità candidata** (AD3 nell'All. I, art. 50 c.9) |
| C1 L6 solo esito sotto soglia (A2_x) | 49.263 | **non conformità candidata** (A2.29 nell'All. I; del. 263 art. 4.1 «riportando il collegamento») |
| C1 L7 altre | 2.031 | da vedere |

**Lettura d'insieme.** Delle 649.925 C1-bis, circa **474.000 (73%)** hanno una spiegazione documentale
(E2 + E3) e ~165.000 non hanno esito (E7/E8); le **non conformità candidate robuste** sono B6 (46.626) e la
parte di B4/B7 non spiegata. Delle 146.901 C1, **~89.000 (61%)** sono avvio PCP o schede senza link (E10, E11,
E6, E12); restano **~53.500** (L5 + L6) come non conformità candidate.

## 4. Da fare
- Far validare a un giurista E2, E3, E4 («assenza dall'Allegato I = nessun obbligo») e E8 (avviso di esito non
  ancora dovuto senza aggiudicazione).
- Trovare: significato e campi della scheda **NAG**; schede P3_x e loro tracciamento negli open data; obbligo di
  link nelle schede M1/M2; eventuali versioni aggiornate dell'Allegato I del. 263 dopo giugno 2023 (non trovate: la
  pagina della delibera riporta solo la versione del 20/6/2023); gli **avvisi trimestrali raggruppati** dell'art. 111
  c.3-4 negli open data ANAC (scheda e campi), per controllare E2 ed E15 senza rete.
- **Fatto il 1/12 sera (W1-16):** artt. 32 (SDA), 59 (accordi quadro), 88 e 111 archiviati e letti
  (`prove/dlgs36-art32.html`, `-art59`, `-art88`, `-art111`; URL e ora in `prove/sources.csv`); art. 83 letto per
  intero. Effetti in tabella (E2, E15) e in `PVL.md` §4. Gli stati proposti non cambiano finché Fabio non decide
  (scheda D11).
- Proposte di metodo (non applicate: METODO.md non è stato toccato): estendere R4 a `cig_accordo_quadro`
  valorizzato; riclassificare R5 come «non applicabile [V]»; aggiungere NAG a R7 con soglia «≤ 0,1% con link»;
  separare gen-feb 2024 come «avvio PCP»; separare «senza esito» in C1-bis.
