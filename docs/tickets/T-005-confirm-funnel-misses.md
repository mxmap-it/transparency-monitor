# T-005 · Sezioni AT che l'imbuto non ha visto, trovate dall'imbuto di conferma (D7)

- **Aperto:** 8/12/2026, dal primo passaggio di `tools/at/confirm_negatives.py` (at-confirm-0.1/0.1.1) su 1.203 enti
  «non trovata dalla home» (decisione di Fabio del 7/12: ogni caso così è un bug del software).
- **Dati:** `lavoro/at-confirm/confirm-2026-12.jsonl`, cause in `lavoro/at-confirm/found-causes-2026-12.txt`.

## Esito del primo passaggio

| esito | enti |
|---|---:|
| negativo confermato | 517 |
| parola «trasparen…» presente, nessun link valido (rifatto con 0.1.2) | 496 |
| home irraggiungibile | 129 |
| **sezione trovata** | **46** |
| CAPTCHA | 13 |
| errore | 2 |

## Cause dei 46 casi trovati

| causa | enti | correzione |
|---|---:|---|
| il link non è mai diventato candidato dell'imbuto | 24 | 7 sono **falsi positivi del controllo**: enti fuori IndicePA il cui «sito» in indicepa-expand è quello del fornitore (`www.patrasparente.it`) e la pagina è la sua demo (`demo.php`); corretto in at-confirm-0.1.3 (sulle piattaforme la pagina deve nominare l'ente) e **difetto di dati di indicepa-expand** da segnalare (sito del fornitore al posto di quello dell'ente). Gli altri: link senza testo (immagine), etichette diverse («Bilanci», «Portale Anticorruzione», «Consiglio trasparente»), piattaforme `at.serviziperlapa.it`, `amm-trasparente.<dominio>` → regola di estrazione più larga dell'imbuto: **fatto** (8/12, `RX_LINK_BROAD`, punteggio 40, livelli L0-L5 0.3) |
| prova del titolare fallita | 12 (+23 complete scartate fra i `text_hit`) | **fatto in parte** (8/12): piattaforme aggiunte a `RX_PLATFORM_HOST` (urbi.it, pa33.it, enti33.it, onlinepa.info, harnekinfo.it, tisviluppo.net, comuneweb.it, aprilascuola.provincia.tn.it); restano scuole `.berufsschule.it`, `cnpi.eu`, siti propri con nome diverso.  soprattutto scuole `.edu.it` e `trasparenza-pa.net`: da capire caso per caso (dominio della scuola diverso da quello in IndicePA?) |
| certificato TLS non valido sul candidato | 5 | **fatto** (L0-static-0.3, 8/12) |
| timeout (piattaforme Halley Sardegna) | 3 | rete: si rifà |
| WAF | 2 | scala/browser |

## Poi

- misura delle sezioni trovate (mappa) e ingresso nel Monitor;
- regola larga nell'imbuto e nuova misura dei 1.203 per verificare che i casi passino;
- stato «sezione presente senza struttura» (decisione dell'8/12) dai casi `text_hit` rifatti con 0.1.2.

## Verifica della regola larga (9/12, imbuto 0.3.1)

Nuovo giro dell'imbuto (`t005-regress-2026-12`, L0-L4 dal datacenter) sui 38 dei 46 casi presenti nel run completo:
31 trovati con le regole 0.3. Dei 7 mancati, 4 avevano come home IndicePA la pagina dell'ente su `trasparenza-pa.net`
(scartata come «la home stessa») e 1 la sezione su una rotta `#!` di una pagina a una via (`ingegneri.fr.it`, stessa
causa): corretti nella 0.3.1, ora 35 su 38. Restano 3:

- `06977030722`: la pagina accettata dal D7 è una notizia con parole delle sottosezioni, non la sezione: probabile falso
  positivo della conferma, da ricontrollare a mano;
- `92017760692`: il D7 è partito da una home diversa (alternativa), l'imbuto dalla home IndicePA non la vede;
- `84003190166`: la sezione su `trasparenza-pa.net` non è collegata dalla home in modo che l'imbuto la segua.

Stessa correzione applicata ai 12 enti del run completo con home su una piattaforma AT e sezione non trovata.

Nel misurarle è emerso un difetto della mappa: sulle pagine di piattaforma il link «Amministrazione Trasparente Dlgs
33/2013» al testo della legge (normattiva.it) era preso come sezione e misurato conforme (8 righe in additions, 5 enti).
Corretto in at-map-0.4.2 (link della home e ricerca col browser), enti rimisurati, righe tolte dalle additions.
