# Albo pretorio e indicizzazione (decisione di Fabio, 1/12/2026)

## Decisione

L'albo pretorio può essere chiuso all'indicizzazione dei motori di ricerca senza violare la legge. Quando la mappa
AT trova una sezione di albo pretorio:

- la sezione resta **registrata e visibile** nella scheda dell'ente, con un'etichetta (dal 1/12 sera «albo
  pretorio: non decide lo stato AT»);
- **non conta** per il verdetto AT dell'ente. Un albo chiuso ai motori, o bloccato ai datacenter, non rende l'ente
  «non in regola» per l'art. 9 c.1 del d.lgs. 33/2013.

**Conferma e precisazione di Fabio (1/12/2026, sera), sul caso del Comune di Podenzana nella revisione R1.4:**
«Conta solo AT, albo pretorio può non essere raggiungibile».
- Solo la sezione «Amministrazione trasparente» decide lo stato AT dell'ente.
- Un albo bloccato o irraggiungibile, anche su una piattaforma di terzi chiusa ai datacenter, non lo decide mai.
- Il verso non conta: un albo non rende l'ente «non in regola» e non lo rende nemmeno «in regola». Se l'unica sezione
  viva trovata è un albo, l'ente resta «non ancora misurata».

## Perché

- **Funzione diversa.** L'albo pretorio serve alla pubblicità legale (art. 32 della l. 69/2009): gli atti vi
  restano per un periodo limitato e producono effetti di legge. Non è la sezione «Amministrazione trasparente» del
  d.lgs. 33/2013. L'obbligo di indicizzabilità dell'art. 9 c.1 riguarda solo la sezione «Amministrazione
  trasparente».
- **Il Garante chiede limiti.** Le linee guida del Garante per la protezione dei dati personali del 15/5/2014
  (doc. web n. 3134436), per la pubblicità con finalità diverse dalla trasparenza, chiedono di limitare la
  reperibilità dei dati personali. Tra le misure indicate ci sono il divieto di indicizzazione e la pubblicazione
  solo per il tempo previsto.

## Come si applica

- **Perché Podenzana sfuggiva.** La prima regola (mattina del 1/12) riconosceva l'albo solo da un segmento
  **intero** del percorso: `albo`, `albo-pretorio`, `albopretorio`, `albo-online`. Escludeva di proposito l'host.
  - L'albo di Podenzana sta su `https://albo.studiok.it/podenzana/trasparenza/`: il percorso dice «trasparenza».
    L'albo si vede solo dal nome dell'host (`albo.`) e dal titolo della pagina, «Albo Pretorio - Comune di
    Podenzana», registrato sia dal server sia dalla prova da casa.
  - Lo stesso difetto colpiva i segmenti composti: `dettaglio-albo-pretorio`, `menu-albo-pretorio`,
    `12-albo-pretorio`, `albopretorio.aspx`, `albo-pretorio-online`. Erano 50 pagine d'albo, quasi tutte su
    trasparenza-valutazione-merito.it e trasparenzapa.it, che contavano come sezioni AT. Altre 8 si riconoscono
    solo dal titolo: studiok.it, apkappa.it e altri due gestori.
- **Riconoscimento dell'albo, regola `albo-1`.** In `visibilita_pa/products/at/rules.py`, `resource_rule(url,
  titles)` e `rule_of(risorsa)`. Una risorsa è albo se vale almeno uno di questi segnali:
  1. **Percorso.** L'ultimo segmento che nomina l'albo o la trasparenza nomina l'albo. Per esempio
     `/web/trasparenza/dettaglio-albo-pretorio` è l'albo dentro l'AT, mentre
     `/albopretorio/ita/trasparenza_amministrativa.asp` è l'AT dentro l'albo.
  2. **Titolo.** Il titolo registrato della pagina nomina l'albo pretorio o l'albo online, e nessun titolo nomina la
     trasparenza.
  3. **Host.** Il primo nome dell'host è un nome d'albo (`albo.`, `albo-…`, `albopretorio…`) e il percorso non
     nomina la trasparenza.

  La regola è generale: non ci sono eccezioni per singoli enti.
- **Che cosa non conta come albo.**
  - Un host «albo.» con un percorso di trasparenza e senza titolo d'albo. Per esempio
    `albo.comune.montelupo-fiorentino.fi.it/web/trasparenza/trasparenza` ha il titolo «Amministrazione
    Trasparente» e resta AT.
  - Una pubblicazione del d.lgs. 33: `albo.ipav.it/PubblicazioneFTP/DL33/…` resta AT.
  - Un segmento che nomina sia l'albo sia la trasparenza: `albo-pretorio-e-amministrazione-trasparente` resta AT.
  - Un nome che contiene «albo» solo per caso: Albosaggia, Pralboino, la scuola «G. Albo».
- **Effetto sulla mappa di novembre.**
  - **Prima regola (mattina):** 101 risorse albo su 12.586; 14 enti erano «non in regola» solo a causa dell'albo.
  - **Regola `albo-1` (sera):** 166 risorse albo invece di 109, su 15.294 sezioni (mappa con le misure aggiunte).
- **Effetto nel Monitor:** cambiano 41 enti.

  | da | a | enti |
  |---|---|---:|
  | bloccata ai datacenter | in regola | 4 (Podenzana, Borgonovo Val Tidone, Gattatico, Pezzaze) |
  | bloccata ai datacenter | non ancora misurata | 7 |
  | in regola | non ancora misurata | 29 |
  | non ancora misurata | in regola | 1 (Ciriè: pagina di trasparenza dentro il portale dell'albo) |

  Totali AT dopo la correzione:

  | stato AT | enti |
  |---|---:|
  | in regola | 8.315 |
  | non indicizzabile | 1.156 |
  | bloccata ai datacenter | 733 |
  | solo a browser | 11 |
  | non ancora misurata | 13.680 |
- **Nella scheda dell'ente.** L'albo resta visibile con l'etichetta «albo pretorio: non decide lo stato AT» e con una
  nota che spiega la regola.
- **Due correzioni della revisione R1.4** applicate con la stessa regola:
  - una pagina d'errore (`/error.html`) non è una sezione AT: 309 risorse, quasi tutte trasparenza-pa.net;
  - un URL di risultati di Google pubblicato nella PVL non è una sezione AT: 14 risorse.
  
  Queste risorse escono dalla mappa.
