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
