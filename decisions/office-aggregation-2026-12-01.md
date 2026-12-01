# Articolazioni di enti già in IndicePA (decisione di Fabio, 1/12/2026)

## Decisione

Molte stazioni appaltanti di ANAC e AUSA hanno un codice fiscale proprio ma sono **uffici di un ente che è già in
IndicePA**. Esempi:

- i reparti di Esercito, Aeronautica e Marina → Ministero della Difesa (IPA `m_d`, CF 80234710582);
- i comandi dei Carabinieri → Arma dei Carabinieri (`cc`, CF 80236190585);
- le Questure e i reparti della Polizia di Stato → Dipartimento della pubblica sicurezza (`XZR4RNHR`);
- le Prefetture e i comandi dei Vigili del fuoco → Ministero dell'Interno (`m_it`);
- e ancora uffici giudiziari, soprintendenze, capitanerie di porto, reparti della Guardia di finanza.

Questi codici fiscali **si aggregano all'ente IPA di appartenenza** e **non sono mai enti a sé**, in tutti i
prodotti.

## Perché

- **Gli obblighi sono dell'ente.** Gli obblighi di trasparenza (d.lgs. 33/2013) e l'iscrizione in IPA (art. 6-ter
  CAD) riguardano l'amministrazione, non il singolo ufficio che fa una gara con un codice fiscale proprio.
- **I numeri erano sbagliati.** Fino al 30/11 questi uffici erano fuori dal perimetro IPA (`not_in_ipa_known`):
  - i loro CIG mancavano dal Monitor;
  - indicepa-expand ne proponeva circa 224 come enti «da aggiungere a IPA» per categoria, e altri circa 123 erano
    «non inclusi» con motivi senza senso (nessuna prova di controllo pubblico, natura non determinabile, cessato).
- **La sezione AT dell'ente è una.** La sezione «Amministrazione trasparente» del Ministero è una sola: contarla
  una volta per ogni reparto la moltiplica.

## Come si applica

- **Fonte primaria: SFE di IndicePA.** Il dataset «Unità organizzative che ricevono fatture elettroniche»
  (`indicepa.gov.it/ipa-dati`, risorsa `57bd2be0-4d3d-41cd-bdb8-2f0a60d6f490`) dà, per ogni ufficio, il CF usato
  per la fatturazione (`Codice_fiscale_sfe`) e l'ente IPA di cui fa parte (`Codice_IPA`, `Codice_fiscale_ente`).
  Scaricato il 1/12/2026 in `lavoro/ipa/sfe-2026-12-01/`, con SHA256SUMS. Verifiche:
  - 80007120399 (15° Stormo) → `m_d`;
  - 80027410481 (7° Reparto Infrastrutture) → `m_d`;
  - 80233350588 (Legione Allievi Carabinieri) → `cc`.
- **Eccezioni riviste a mano**, solo per i CF che SFE non conosce: `visibilita_pa/registry/office_overrides.csv`.
  - Ogni riga ha un motivo.
  - 111 righe `aggregate`: Questure e reparti della Polizia di Stato, comandi provinciali dei Vigili del fuoco,
    uffici scolastici provinciali, pochi reparti militari e uffici ministeriali.
  - 19 righe `separate`, cioè candidati esaminati e respinti (tabella più sotto).
  - I candidati sono stati proposti da una ricerca per nome, poi scelti uno per uno.
- **Mai aggregato** un CF che è esso stesso un ente IPA. Al 1/12 non ce n'è nessuno.
- **Codice.**
  - Modulo: `visibilita_pa/registry/ipa_offices.py`.
  - Mappa: `tools/build_office_map.py` → `lavoro/ipa/office-map-2026-12-01.csv` e `.json`, con sha256 e copertura.
  - Monitor: `tools/make_real_data.py`.
  - indicepa-expand: `tools/indicepa_expand/export_extension.py`.
  - Metodo: METODO.md, sezioni «Articolazioni di enti IPA» (`office-aggregation-0.1`) e «Estensione di
    IndicePA» (`indicepa-expand-extension-0.2`).
- **Nel Monitor.**
  - CIG e stati PVL si sommano all'ente.
  - La scheda dell'ente elenca le articolazioni, ciascuna con i suoi numeri.
  - Le sezioni AT trovate dai link PVL di un ufficio diventano risorse dell'ente e contano solo se stanno sul
    dominio del suo sito istituzionale.
  - La ricerca per CF di un ufficio porta alla scheda dell'ente.
- **In indicepa-expand.** C'è un nuovo motivo di esclusione, `office_of_ipa_entity` («articolazione di un ente già
  in IPA»), che indica l'ente. Prevale su ogni altro motivo.

## Effetto (dati di novembre, misurato il 1/12/2026)

- **Copertura sulle stazioni appaltanti fuori dal perimetro** (3.188 CF, 368.378 CIG):

  | fonte | CF | CIG |
  |---|---:|---:|
  | SFE | 1.747 | 240.418 |
  | eccezioni | 75 | 1.186 |
  | non risolti | 1.366 | 126.774 |

  Contando anche i CF assenti dal file del perimetro, nel Monitor entrano 2.067 articolazioni di 68 enti, per
  254.353 CIG.
- **Monitor.** La differenza C1-bis + C1 con la pagina delle esenzioni scende da 98.482 a 40.658 CIG. Gli enti con
  mappa AT fuori dal perimetro passano da 1.538 a 643.
- **indicepa-expand.** I numeri sono nel README del run `indicepa-expand-extension-2026-11` (metodo 0.2).

## Da rivedere (Fabio)

1. **Organismi con autonomia che SFE mette sotto il ministero.** Si aggregano, perché SFE è la fonte scelta, ma
   hanno una sezione AT propria:
   - Agenzia Industrie Difesa (97254170588, `m_d`, 1.583 CIG): agenzia con personalità giuridica;
   - musei e parchi autonomi del Ministero della Cultura: Parco archeologico del Colosseo (981 CIG), Gallerie
     degli Uffizi (541), Galleria Borghese (435) e altri;
   - commissari delegati presso le Regioni Liguria, Emilia-Romagna, Toscana e Veneto;
   - aziende speciali e istituzioni: PromoFirenze per la Camera di commercio di Firenze, istituzioni comunali di
     Arezzo e L'Aquila;
   - scuole annesse ai convitti nazionali.

   Se vanno tenuti separati, basta una riga `separate` in un elenco di eccezioni che prevalga su SFE. Oggi le
   eccezioni valgono solo dove SFE tace.
2. **Sezioni AT di uffici su altri domini.** 152 risorse non contano per lo stato dell'ente: sono mostrate
   nella scheda con «articolazione …, non conta». Esempi:
   - `guardiacostiera.gov.it` per le capitanerie del Ministero delle infrastrutture;
   - `vigilfuoco.it` per il Ministero dell'Interno;
   - coppie PVL dubbie verso `anticorruzione.it` o `interno.gov.it` per reparti della Difesa.

   Bisogna decidere se le sezioni proprie di un corpo, come la Guardia costiera, debbano contare per l'ente.
3. **Ministero della Difesa senza misura AT propria.** `www.difesa.it` non è nella mappa di novembre e le 4 risorse
   dei reparti stanno su altri domini, quindi lo stato AT resta «non misurato». L'Arma dei Carabinieri ora ha uno
   stato (in regola), grazie alle sezioni su `www.carabinieri.it` trovate dai link PVL dei comandi.
4. **Eccezioni con un margine di dubbio.**
   - «Prefettura Zona telecomunicazioni» (80090690019): aggregata alla Polizia di Stato, perché le Zone TLC sono
     della Polizia di Stato.
   - Museo nazionale del Bargello (94251630482): aggregato al Ministero della Cultura, come gli Uffizi in SFE.
   - Vecchie denominazioni dei reparti celere e dei gruppi guardie di PS: aggregate alla Polizia di Stato.

## Candidati respinti (righe `separate`)

| CF | organizzazione | motivo |
|---|---|---|
| 11345641002 | Difesa Servizi S.p.A. | società in house: soggetto distinto |
| 80094130582 | Cassa ufficiali della Guardia di finanza | gestione propria, appartenenza non verificata |
| 11111111115 | «GdF reparto tecnico logistico Campania» | codice fiscale non valido |
| 93034910724 | «9 Reparto volo» | corpo non determinabile dal nome |
| 97814710584 | MiBACT, Direzione generale turismo | funzioni passate al Ministero del Turismo |
| 80082050016 | Museo nazionale del Risorgimento (Torino) | ente con personalità giuridica propria |
| 00299340174 | Banco nazionale di prova delle armi | ente pubblico distinto |
| 12 CF | corpi dei vigili del fuoco volontari del Trentino | enti locali, non il Corpo nazionale |

## Seconda decisione: l'autonomia prevale (Fabio, 1/12/2026, office-aggregation-0.2)

Se un ufficio ha **autonomia propria**, è un **ente a sé**, qualunque cosa dicano SFE o IPA. Autonomia propria vuol
dire un sito istituzionale proprio e quindi una sezione «Amministrazione trasparente» propria, oppure l'obbligo di
legge di averla anche se manca.

- **Nel Monitor.** Tiene CIG e AT propri e non si somma all'ente. Nella scheda dell'ente compare come «ente
  autonomo collegato», con un link se ha una pagina, ma non è contato.
- **In indicepa-expand.** Se non è in IPA torna alla classificazione normale (metodo 0.3) e non è
  `office_of_ipa_entity`.
- **Sezioni AT su altri domini.** Per Fabio il punto 2 della lista «Da rivedere» qui sotto è lo stesso caso: un
  corpo con AT propria sul suo dominio è autonomo.

**Dove si registra.** In `visibilita_pa/registry/office_overrides.csv`, colonne:

| colonna | contenuto |
|---|---|
| `autonomy` | `autonomous` (oppure `office` per le articolazioni) |
| `group` | corpo o rete |
| `basis` | base dell'autonomia |
| `source` | `legal_basis`, `at_map: <URL>` dalla mappa AT o dalle coppie PVL, `manual_check <data>: <URL>` |

Queste righe prevalgono anche su SFE.

### Enti autonomi (182 CF)

| gruppo | CF | base | prova |
|---|---:|---|---|
| Corpo delle capitanerie di porto - Guardia costiera (sotto `m_inf` in SFE) | 99 | sito `guardiacostiera.gov.it` con AT del Corpo e pagine di trasparenza per capitaneria | mappa AT: `/portale/amministrazione-trasparente` e `legacy?requestUrl=/<capitaneria>/Pages/trasparenza…` |
| Corpo nazionale dei vigili del fuoco (sotto `m_it`: direzioni regionali, uffici centrali, 7 comandi provinciali) | 30 | sito `vigilfuoco.it` con AT propria | mappa AT: `trasparenza.vigilfuoco.it`, `www.vigilfuoco.it/amministrazione-trasparente` |
| Musei, parchi e complessi del Ministero della cultura con autonomia speciale | 37 | DM 23/12/2014 e successivi, DPCM 169/2019 art. 33, ora DPCM 57/2024 | AT su dominio proprio per molti: `colosseo.it`, `pompeiisites.org`, `trasparenza.uffizi.it`, `gallerieaccademia.it`, `barberinicorsini.org`, `museonazionaleromano.it`, `complessopilotta.it`, `palazzorealedinapoli.org`, `gndm.it`, `museonazionaledimatera.it`, `authorityonline.it` (Capodimonte, Villa Giulia, Sibari)… |
| Istituti centrali MiC con autonomia speciale | 10 | DPCM 169/2019 art. 33, ora DPCM 57/2024 | Archivio centrale dello Stato, BNC Roma e Firenze, ICCD, ICCU, ICR, Opificio delle pietre dure, ICPAL, Istituto centrale per la grafica, Soprintendenza speciale di Roma |
| Agenzia Industrie Difesa (97254170588) | 1 | personalità giuridica di diritto pubblico (d.lgs. 300/1999 art. 22, statuto) | AT propria `difesa.it/aid/trasparenza/amministrazione-trasparente/42287.html` (verifica del 1/12) |
| Commissari straordinari del Governo presso la PCM | 4 | sito e AT propri | `sisma2016.gov.it`, `commissarioflegrei.gov.it`, `commissari.gov.it`, `sismaischia.portaletrasparenza.net`; IPA iscrive come enti a sé molti commissari |
| PromoFirenze, azienda speciale della CCIAA di Firenze (06178350481) | 1 | azienda speciale (L. 580/1993 art. 2 c.5) con sito e AT propri | `promofirenze.it/amministrazione-trasparente/` (verifica del 1/12) |

Il testo del DPCM 57/2024 non è stato riletto articolo per articolo: Normattiva non serve gli articoli senza
sessione. L'elenco MiC segue i decreti di istituzione dei musei autonomi e va verificato sul testo vigente. Per
questo la base dice «da verificare sul testo vigente».

### Restano articolazioni (verificato)

- Scuole annesse ai convitti: stessa istituzione scolastica, AT del convitto.
- Istituzioni comunali di Arezzo e L'Aquila: senza personalità giuridica (TUEL art. 114) e senza sito proprio
  trovato.
- Esercito, Marina e Aeronautica: le sezioni AT stanno su sottodomini di `difesa.it` e le Forze armate non hanno
  personalità giuridica propria. Sono sezioni del Ministero della Difesa e contano per `m_d` (vedi sotto).

### Casi incerti (restano articolazioni finché Fabio non decide)

1. **Commissari delegati presso le Regioni** (Liguria 95143700102 e 95209130103, Emilia-Romagna 91352270374,
   Toscana 94200620485, Veneto 94106860276). IPA iscrive come enti a sé molti commissari delegati, ma per questi
   non è stato trovato un sito proprio: le coppie PVL portano a siti di comuni.
2. **Sezione AT su dominio proprio, senza autonomia giuridica documentata.**
   - Archivi di Stato di Cagliari, Trieste e Bologna; SABAP Venezia.
   - Direzione regionale musei Emilia-Romagna; Segretariati regionali di Campania e Basilicata.
   - Biblioteca nazionale di Potenza; Tribunale di Cuneo; Motorizzazione di Verona (`dgtne.it`).
   - Uffici scolastici: `istruzionebrindisi.it`, `istruzionepiemonte.it`, `usptaranto.it`, `csanuoro.it`…
3. **Organi o dipartimenti con sito proprio.** Dipartimento della Protezione civile (`protezionecivile.gov.it`),
   Dipartimento politiche giovanili, Rappresentanza del Governo per la Sardegna, Consiglio di presidenza della
   giustizia tributaria (`giustizia-tributaria.it`).
4. **Uffici del Ministero della cultura forse autonomi dopo il DPCM 57/2024.**
   - Musei nazionali di Genova, Bologna e Perugia (Galleria nazionale dell'Umbria), Lucca, Pisa, Ferrara,
     Ravenna, Siena; Musei del Vomero; Ville e residenze monumentali fiorentine.
   - Parchi della Maremma; Ville monumentali della Tuscia; Musei di Capri, Praeneste-Gabii e Melfi-Venosa; Musei
     archeologici di Venezia; Museo archeologico di Firenze; Pantheon e Castel Sant'Angelo; Parco di Sepino.
   - Altri istituti centrali: archivi, beni sonori, patrimonio immateriale, archeologia, digitalizzazione,
     valorizzazione, gestione dei rischi.
   - Ufficio del Soprintendente speciale per il sisma 2016.
5. **Fondo di assistenza per il personale della Polizia di Stato** (80183070582): ha personalità giuridica, ma
   l'unica sezione trovata è una coppia PVL dubbia.
6. **Livello dell'ente autonomo per i corpi.** Oggi ogni capitaneria e ogni direzione VVF è un ente autonomo a sé,
   collegato al ministero. Si può decidere che l'ente sia il Corpo (Comando generale), con gli uffici come sue
   articolazioni.

## Misura dell'AT del Ministero della Difesa e delle Forze armate (1/12/2026)

`www.difesa.it` non era nella mappa di novembre. Il lock della rimisura di trasparenza-pa.net (`remeasure.lock`) è
tenuto da un lavoro in corso, che al 1/12 alle 09:46 UTC era a 1.000 sezioni su 2.868. Per questo la misura è fatta
in run separati, con `map.py build`, dal server e a ≥5 s per host:

- `difesa-2026-12`: Ministero della Difesa e Arma dei Carabinieri;
- `difesa-forces-2026-12`: Esercito, Marina, Aeronautica e Carabinieri, con la scala di client.

Le sezioni vive sono registrate in `lavoro/at-map/additions-2026-12.jsonl` con `label` `difesa-2026-12-01`
(`tools/at/additions.py`).

| sezione | ente | esito |
|---|---|---|
| `www.difesa.it/amministrazione-trasparente/amministrazionetrasparente/3707.html` | `m_d` (primaria) | indicizzabile da tutti i motori, accesso dal datacenter ok; robots.txt `Allow: /` |
| `www.marina.difesa.it/documentazione/trasparente/Pagine/default.aspx` | `m_d` | indicizzabile, accesso ok |
| `www.aeronautica.difesa.it/amministrazione-trasparente/` | `m_d` | indicizzabile, accesso ok |
| `www.esercito.difesa.it/amministrazione-trasparente/amministrazione-trasparente/83078.html` | `m_d` | `tls_invalid` (vedi sotto) |
| `www.carabinieri.it/in-vostro-aiuto/amm-trasp` | `cc` | `tls_invalid` il 1/12; sezione trovata viva il 18-19/11 dai link PVL dei comandi |
| `www.difesa.it/aid/trasparenza/amministrazione-trasparente/42287.html` | Agenzia Industrie Difesa (autonoma) | AT propria |

**Che cosa vuol dire `tls_invalid` qui.** Sui siti dell'Esercito e dei Carabinieri il server non invia il
certificato intermedio («unable to verify the first certificate»). Le verifiche a mano sono state fatte con la
verifica TLS disattivata, solo per leggere:

- **Esercito:** robots.txt `Disallow` solo su `/assets/allegati/noindex/`, nessun noindex sulla pagina.
- **Carabinieri:** il sito ora è un'app Angular. `/robots.txt` restituisce la pagina HTML, quindi non ci sono
  regole. La sezione AT si vede solo dopo il rendering JavaScript (Chromium: titolo «Amministrazione Trasparente»,
  nessun meta robots).

Un esito di rete di un solo giorno non è un KO (regola dei 3 giorni), quindi queste due sezioni non entrano
nella mappa come vive. Lo stato dei Carabinieri resta quello misurato a novembre: in regola. Il residenziale non è
servito: nessun blocco ai datacenter.

**Struttura.** La sezione AT del Ministero è una sola, su `www.difesa.it`. Marina, Aeronautica ed Esercito hanno
sezioni AT dedicate sui loro sottodomini di `difesa.it`. L'Arma dei Carabinieri, ente IPA a sé (`cc`), ha la sua su
`carabinieri.it`. Le sezioni delle Forze armate si attaccano al Ministero (`m_d`): stesso dominio, nessuna
personalità giuridica propria. L'AID è autonoma.

**Da rivedere (Fabio).** Bisogna decidere se Esercito, Marina e Aeronautica, che hanno sito e AT propri, debbano
diventare enti autonomi secondo la regola sopra. Oggi la sezione sul dominio dell'ente conta come sezione
dell'ente.

## Terza decisione (Fabio, 1/12/2026 sera, office-aggregation-0.3)

1. **Un ente autonomo per corpo.** Le unità si sommano al corpo, e il corpo è separato dal ministero.

   | corpo | CF | ente collegato | unità |
   |---|---|---|---:|
   | Corpo delle capitanerie di porto - Guardia costiera (Comando generale) | 80417530583 | `m_inf` | 98 |
   | Corpo nazionale dei vigili del fuoco (Dipartimento dei Vigili del fuoco) | 80219290584 | `m_it` | 29 |

   **Base:** sito e sezione AT del corpo, `guardiacostiera.gov.it` e `trasparenza.vigilfuoco.it`. Nessuno dei due è
   in IPA, quindi il CF è quello dell'ufficio di vertice in SFE.
2. **Esercito, Marina e Aeronautica sono enti autonomi**, separati dal Ministero della Difesa, ciascuno con il suo
   sito e la sua sezione AT.
   - **CF.** È quello dell'Ufficio generale CRA di ciascuna forza in SFE: Esercito 97175430582, Marina 97447760584,
     Aeronautica 97981460583.
   - **Classificazione dei reparti.**
     - Esercito: 226 dall'albero IPA delle unità organizzative («Stato Maggiore dell'Esercito»), 2 per
       denominazione; 228 in tutto.
     - Aeronautica: 74 dall'albero («Ufficio Generale CRA - Aeronautica Militare»), 5 per denominazione; 79 in
       tutto.
     - Marina: 96, per denominazione, perché nell'albero i suoi reparti sono nodi di primo livello.
   - **Ministero della Difesa.** Restano 75 uffici: interforze e centrali, cioè Segredifesa, Stato maggiore della
     Difesa, giustizia militare, contingenti e rappresentanze all'estero, Circolo ufficiali, Centro alti studi,
     COVI, COFS, Comando cyber. L'AID resta autonoma; l'Arma dei Carabinieri resta `cc`.
   - **Incerti, rimasti al Ministero:**
     - 80011100874, 41° Stormo e Aviazione antisommergibile: componente aerea della Marina, ma «Stormo» è
       dell'Aeronautica;
     - DEPOMUNI Santo Stefano e del Poggio, depositi munizioni probabilmente della Marina;
     - Stazione VLF NATO Tavolara;
     - Reggimento di manovra interforze;
     - Scuola telecomunicazioni delle Forze armate.
3. **Uffici con sezione AT su dominio proprio senza autonomia giuridica documentata: autonomi.** Base: «proprio
   sito con sezione AT». Sono 28 CF:
   - Rappresentanza del Governo per la Sardegna, Dipartimento della Protezione civile, Politiche giovanili;
   - archivi di Stato di Cagliari, Trieste e Bologna, SABAP Venezia;
   - Direzione regionale musei Emilia-Romagna, segretariati di Campania e Basilicata, Biblioteca nazionale di
     Potenza, ICBSA;
   - Tribunale di Cuneo, Consiglio di presidenza della giustizia tributaria, Motorizzazione di Verona;
   - 13 uffici scolastici: Brindisi, Piemonte (3 CF sullo stesso sito), Nuoro, Veneto, FVG, Taranto,
     Emilia-Romagna, Liguria, Abruzzo, Potenza, Calabria.

   **Esclusi:** la prova è solo una coppia PVL verso il dominio di un altro ente o una piattaforma generica.
   - **Dominio di un altro ente:**
     - Fondo assistenza PS e uffici di Polizia, Carabinieri e GdF verso `prefettura.interno.gov.it`;
     - reparti della Difesa e del DAP verso `anticorruzione.it` o `interno.gov.it`;
     - SABAP verso `trasparenza.lavoro.gov.it`; DR musei Lazio verso `trasparenza.mit.gov.it`;
     - prefetture verso `sigeg`, `www1.prefettura.it`, `regione.vda.it`, `sicopat2`;
     - Direzione agenzie MEF verso `finanze.gov.it`; ispettorati MIMIT verso `trasparenza.mise.gov.it` (AT del
       ministero stesso);
     - Ufficio del Soprintendente speciale sisma verso `sisma2016.gov.it` (sito del commissario).
   - **Piattaforma generica:**
     - Autocentro PS Firenze e Tribunale di Lanciano su `trasparenzapa.it`;
     - Istituzione XIX Vestina su `tinnvision.cloud`;
     - scuole annesse ai convitti e uffici scolastici su `trasparenza-pa.net` (Palermo, Ragusa, Caltanissetta).
4. **AT delle Forze armate.** Le sezioni misurate il 1/12 si attaccano alle forze:
   - Marina e Aeronautica sono in regola;
   - Esercito è `tls_invalid` il 1/12, quindi non è una sezione viva e lo stato è «non misurato» (regola dei 3
     giorni).

   Il Ministero della Difesa resta con la sezione AT di `www.difesa.it`, in regola.

## Quarta decisione (risposte di Fabio, 1/12/2026, office-aggregation-0.4)

1. **Gli enti autonomi non presenti in IndicePA entrano nel perimetro del Monitor**: Esercito, Marina,
   Aeronautica, corpi, istituti MiC e uffici con sito e AT propri.
   - Ciascuno ha una pagina con CIG, violazioni e AT. Le sue articolazioni sono sommate.
   - Etichetta «ente autonomo non presente in IndicePA» e riquadro esplicativo, aperto anche dalla panoramica e dal
     Metodo.
   - Al 1/12: 125 enti, 535 articolazioni, 126.659 CIG. La differenza di perimetro scende a 40.658 CIG.
   - Il riquadro è stato verificato nel Chrome condiviso a 390 px, in tema chiaro e scuro: si apre dall'etichetta e
     dalla nota; il primo fuoco va su «Chiudi»; Tab resta nel riquadro; Esc e il clic sullo sfondo lo chiudono; il
     fuoco torna al pulsante; nessuno scorrimento orizzontale.
2. **Reparti incerti** (verifiche del 1/12):

   | reparto | va a | base |
   |---|---|---|
   | 41° Stormo e Aviazione antisommergibile (80011100874) | **Aeronautica** | «Gerarchicamente dipendente dal Comando Forze Mobilità e Supporto di Milano» (aeronautica.difesa.it, notizia del 21/01/2026). In IPA è «Comando 41. Stormo Antisom dell'Aeronautica Militare». Gli equipaggi misti con la Marina dipendono da un collegamento tecnico con l'Ispettorato dell'aviazione per la Marina, non dalla catena di comando |
   | DEPOMUNI Santo Stefano (91052620902) | **Marina** | area organizzativa omogenea della Marina: difesa.it/protocollo/aoo-difesa/marina/mdmunsst |
   | DEPOMUNI del Poggio (93005070425) | **Marina** | difesa.it/protocollo/aoo-difesa/marina/mdepomn |
   | Stazione VLF NATO Tavolara (91030120900) | **Marina** | difesa.it/protocollo/aoo-difesa/marina/mstazvlf |
   | Reggimento di manovra interforze, Scuola telecomunicazioni delle Forze armate | Ministero della Difesa | interforze |

   Gli altri uffici rimasti al Ministero (Segredifesa, Stato maggiore della Difesa, giustizia militare, contingenti
   e rappresentanze all'estero, Centro alti studi, COVI, COFS, comandi interforze) hanno la stessa base:
   «interforze o uffici centrali».
3. **Elenco MiC verificato il 1/12/2026.**
   - **Fonti.**
     - DPCM 15 marzo 2024, n. 57, art. 24, testo vigente su Normattiva, letto nel Chrome condiviso articolo per
       articolo: in vigore dal 18/5/2024, senza modifiche all'art. 24.
     - Pagina MiC https://cultura.gov.it/enti/istituti-dotati-di-autonomia-speciale-2026, filtro «istituto
       autonomo».
   - **Aggiunti** (ogni riga di `office_overrides.csv` cita comma, lettera e numero):
     - c.2: Centro per il libro e la lettura (n. 4), Istituto centrale per gli archivi (n. 5), beni sonori (n. 6,
       prima autonomo per AT propria), patrimonio immateriale (n. 9), Digital Library (n. 11), archeologia (n. 14),
       valorizzazione (n. 15), Soprintendenza nazionale per il patrimonio culturale subacqueo (n. 16), Ufficio del
       Soprintendente speciale sisma 2016 (n. 18);
     - c.3 lett. b): Residenze reali sabaude (n. 1), Musei nazionali di Genova (n. 2), Musei archeologici di
       Venezia (n. 4), Museo dell'arte digitale (n. 6), Musei di Ferrara (n. 9), Ravenna (n. 10), Bologna (n. 11),
       Museo archeologico di Firenze (n. 12), Ville fiorentine (n. 13), Siena (n. 14), Pisa (n. 15), Lucca (n. 16),
       Parchi della Maremma (n. 17), Perugia (n. 18), Pantheon e Castel Sant'Angelo (n. 20), Praeneste e Gabii
       (n. 27), Ville della Tuscia (n. 29), Chieti (n. 31), Sepino (n. 32), Girolamini (n. 34), Vomero (n. 35),
       Capri (n. 36), Castello Svevo di Bari (n. 40), Melfi e Venosa (n. 43);
     - le direzioni regionali Musei nazionali di Calabria, Campania, Lazio, Lombardia, Sardegna, Toscana e Veneto
       (n. 47-53).
   - **Aggiunto con riserva:** Istituto centrale per la gestione dei rischi del patrimonio culturale. È nella pagina
     MiC ma non nel testo dell'art. 24 c.2: va verificato il decreto ministeriale (art. 24 c.4).
   - **Tolto come ente:** Museo nazionale del Bargello (94251630482), confluito nella «Galleria dell'Accademia di
     Firenze e i Musei del Bargello» (c.3 lett. a) n. 5). Ora è una sua articolazione.
   - **Confermati** tutti gli altri dell'elenco precedente, con il riferimento preciso.
