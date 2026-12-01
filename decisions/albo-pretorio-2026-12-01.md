# Albo pretorio e indicizzazione (decisione di Fabio, 1/12/2026)

## Decisione

L'albo pretorio può essere chiuso all'indicizzazione dei motori di ricerca senza violare la legge. Quando la mappa
AT trova una sezione di albo pretorio:

- la sezione resta **registrata e visibile** nella scheda dell'ente, con un'etichetta «albo pretorio: chiusura ai
  motori ammessa»;
- **non conta** per il verdetto AT dell'ente. Un albo chiuso ai motori, o bloccato ai datacenter, non rende l'ente
  «non in regola» per l'art. 9 c.1 del d.lgs. 33/2013.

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

- **Riconoscimento dell'albo.** `visibilita_pa/products/at/rules.py`, `resource_rule()`: un segmento del percorso
  dell'URL vale `albo`, `albo-pretorio`, `albopretorio` o `albo-online`.
- **Che cosa non conta come albo.** Non basta che la parola «albo» compaia nel nome dell'host o del comune
  (albo.studiok.it/…/trasparenza, comune.albosaggia…): quelle restano sezioni AT normali.
- **Effetto sulla mappa di novembre.** Le risorse riconosciute come albo sono 101 su 12.586. Gli enti che erano
  «non in regola» solo a causa dell'albo erano 14.
- **Due correzioni della revisione R1.4** applicate con la stessa regola:
  - una pagina d'errore (`/error.html`) non è una sezione AT: 309 risorse, quasi tutte trasparenza-pa.net;
  - un URL di risultati di Google pubblicato nella PVL non è una sezione AT: 14 risorse.
  
  Queste risorse escono dalla mappa.
