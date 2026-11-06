# Giro residenziale diurno sui casi aperti del pilota (6/11/2026, autorizzato da Fabio)

Origine: linea residenziale di Fabio, browser del pannello Claude (Chromium reale, JS+CSS completi),
ritmo rispettato (host tutti diversi). Obiettivo: distinguere `datacenter_blocked` da «rotto per tutti»
sui casi C/D/E/F/G della revisione. Misure manuali documentate qui; la pipeline formale (A6, con
`case_list` firmata e screenshot di chiusura) le ripeterà per le conferme.

## Blocco datacenter CONFERMATO: da casa il sito è vivo e la sezione AT c'è (10)

| ente / host | dal server | da casa | link AT trovato |
|---|---|---|---|
| aulss3.veneto.it (ULSS 3 Serenissima) | segnaposto «Regione Veneto» | **sito vero** (myPortal) | trasparenza.aulss3.veneto.it |
| clz.bl.it (U.M. Cadore Longaronese Zoldo) | segnaposto «Regione Veneto» | sito vero | clz.maggiolicloud.it/atti/menu.aspx |
| asmbasilicata.it (ASM Matera) | timeout | sito vero | /amministrazione-trasparente/ |
| comune.santannadalfaedo.verona.it | timeout | sito vero | servizionline…/trasparenza |
| comune.emarese.ao.it | timeout | sito vero (HTTP 500 ma rende) | trasparenza.partout.it/enti/Emarese |
| unione.trontovalfluvione.it | timeout | sito vero | /amministrazione-trasparente/ |
| comune.ospitaledicadore.bl.it | timeout | sito vero | servizionline…/trasparenza |
| bimbrentabelluno.it (BIM Brenta) | timeout | sito vero | sac5.halleysac.it/…/trasparenza |
| regione.molise.it | connessione chiusa (TLS) | sito vero | redirect_trasparenza.php |
| aspenna.it (ASP Enna) | connessione chiusa | sito vero | /amministrazione-trasparente |

Per il metodo: **accesso parziale** (probe-0.1 §4) = violazione candidata con causa `datacenter_blocked`
(l'indicizzabilità effettiva va verificata con l'indice dei motori, METODO «indicizzazione effettiva»).
Gli hoster veneti (aulss3, clz) servono un **segnaposto «Regione Veneto»** agli IP datacenter: pattern
d'infrastruttura regionale, non scelta del singolo ente.

## Identico da casa e dal server: il problema è dell'ente (5)

- **trusttechnologies.it**: da casa il sito vero (il datacenter riceve «URL blocked»), ma **nessun link
  trasparenza in home** → partecipata con sezione non raggiungibile dalla home (candidata violazione).
- **sudpla.it**, **veloceindustry.it**: identici da casa, zero «trasparen/società» → assenza confermata
  da due origini.
- **scuolaalfieri.edu.it**: certificato **scaduto anche da casa** (ERR_CERT_DATE_INVALID) → rotto per tutti.
- **ordineavvocatipinerolo.it**, **acquemediotirreno.it**: errore SSL anche da casa → rotti per tutti.

## Da ripetere con l'agente notturno (3)

- dallachiesaspinelli.edu.it, fmsantacecilia.it (challenge «anti-robot»): la navigazione dal pannello è
  stata rifiutata — non distinguo pannello vs sito; il job Playwright notturno con attesa challenge
  lunga decide.
- consiglionazionaleattuari.it: rifiutata dal pannello, da ripetere.

## Conseguenze

1. I 10 `datacenter_blocked` escono dal mucchio «irraggiungibile»: il dato vero è accesso parziale.
2. I 7 timeout del pilota erano in realtà 7 blocchi datacenter su 7 testati: il server è filtrato
   molto più di quanto i soli WAF dichiarati dicessero. La conferma residenziale (A6) non è un lusso,
   è metà della misura.
3. Nessuno screenshot di chiusura ancora: i casi non sono formalmente confermati (3 giorni / 60 min);
   li scatterà la pipeline A6.
