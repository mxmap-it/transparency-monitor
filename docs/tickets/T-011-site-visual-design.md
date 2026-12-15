# T-011 — Grafica del sito e delle statistiche coerente con il design kit

**Richiesta di Fabio (15/12/2026, testuale).** «voglio che rendi le grafiche del sito web e delle statistiche che
presentiamo molto belle e molto ben coerenti con il design kit che utilizziamo, come farebbe uno UX designer
professionista usando il design kit. I risultati devono essere belli e devono essere ben organizzati e accessibili,
con i risultati più importanti prima e che permettono di fare degli approfondimenti man mano che si scende di
livello di approfondimento.»

**Che cosa.** Un solo vocabolario visivo (`visibilita_pa/dashboards/charts.py`) sui token di Bootstrap Italia, usato
da home, statistiche e pagine di pilastro; ogni pagina in tre livelli: sintesi (le cifre chiave con il loro
denominatore), lettura (grafici per tipo, territorio, categoria), approfondimento (tabelle complete, note, metodo in
pannelli richiudibili).

**Regole (metodo dataviz).** Grafici in HTML semantico con i numeri scritti (leggibili senza colore e da lettore di
schermo); confermato e candidato in due barre separate sulla stessa scala, mai sommate (blu pieno e azzurro
tratteggiato, coppia verificata con validate_palette: ΔE CVD 20,3); colori di stato del kit solo per gli stati e
sempre con etichetta; tooltip al passaggio e al fuoco; stampa e contrasto forzato; prova a 390 px di larghezza.

**Piano.**
- [x] Componenti: schede KPI, due cifre, barra al 100%, barre accoppiate, classifica, sezioni, pannelli richiudibili.
- [x] Home: sintesi dei 4 pilastri → stato AT → violazioni AT e PVL per tipo → dove → come funziona → approfondire.
- [x] Avvisi «lavori in corso» e «stati proposti» in un solo riquadro; contrasto del piè di pagina.
- [x] Statistiche: indice in pillole, sintesi, AT, PVL per tipo, regioni e categorie con le due cifre separate, gestori, accesso civico.
- [x] Violazioni e PVL: ogni classe con le due cifre in evidenza e la norma, indice con i conteggi; catena PVL con le cifre per passo.
- [x] Scheda ente: riepilogo in alto con i due pilastri; esiti dei CIG come barre col tono dello stato; note in un pannello.
- [x] Piattaforme: classifica dei 15 gestori da cui partire, tabella completa nel pannello; ricerca degli enti con il campo del kit (verificata sul sito).
- [x] Controllo di accessibilità automatico (`lavoro/ux/a11y.py`: id duplicati, ordine dei titoli, link vuoti,
      immagini senza alt, campi senza etichetta) su home, statistiche, violazioni, PVL, piattaforme, scheda ente,
      come funziona: 0 rilievi. Corretti gli id duplicati dei marcatori SVG e i livelli dei titoli delle schede.
- [x] Metodo e Roadmap: un solo h1 e nessun salto di livello (renderer del Markdown); controllo su 17 pagine: 0 rilievi.
- [x] Cambiamenti: direzione in barra al 100% e cause più frequenti prima della tabella per host.
- [ ] Approfondimento, Articoli e pagine per regione restano tabelle (livello di dettaglio): da rivedere dopo il parere di Fabio sulle pagine nuove.

**Fatto quando.** Ogni pagina dei dati segue i tre livelli con gli stessi componenti e passa la revisione visiva.
