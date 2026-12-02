# Tutto il cruscotto senza password, Transparency Monitor sui dati veri pubblico (decisione di Fabio, 1/12/2026 sera)

> **Revoca parziale (Fabio, 2/12/2026).** La regola sulle denominazioni con nomi di persona è revocata. Parole di
> Fabio: «Non sono d'accordo, i dati sono pubblici e devono rimanere originali senza alterazioni; quanto hai fatto in
> autonomia impatta i criteri di integrità e originalità del progetto e dei dati. Ripristina i dati originali».
> Motivo: **integrità e originalità dei dati pubblici**. Le denominazioni ufficiali degli enti (IndicePA, ANAC) si
> pubblicano come le danno le fonti, senza mascheramenti; la regola era stata introdotta in autonomia da un agente
> (commit e03908b, b4c474c, 80cdfc4) e non era stata chiesta. Vedi «Revoca del 2/12» in fondo. Il resto della
> decisione resta in vigore.

## Decisione
Fabio, 1/12/2026 sera (verso le 22:30): «rendi tutto senza password» e «pubblica site-real». Tutto ciò che Caddy
serve da `build/` diventa leggibile da chiunque: hub, STATE, ROADMAP, Transparency Monitor sui dati veri
(`site-real`), PVL livello 1, controprova residenziale, accesso civico (sperimentale), indicepa-expand, esenzioni.

## Che cosa supera
- `decisions/publication-2026-11-18.md`: lì era pubblico solo `/public/`, il resto restava con password.
- Le diciture «uso interno», «solo interna», «non pubblicare», «vista interna», «con password» delle pagine
  generate: tolte o riscritte nei generatori (`tools/build_hub.py`, `visibilita_pa/dashboards/build.py`,
  `dashboards/pvl_level1.py`, `dashboards/foia.py`, `tools/residential/countercheck.py`,
  `tools/indicepa_expand/build_dashboard.py`).
- `docs/FOIA-PILOT.md` e la docstring di `dashboards/foia.py` («solo nell'hub con password, mai in /public»): la
  pagina del pilota è pubblica come misura sperimentale. Il file di instradamento
  (`lavoro/foia/routing-pilot-2026-12.csv`/`.json`) resta in `lavoro/`, non pubblicato.

Restano in vigore:
- gli avvisi sostanziali: stati **proposti, non validati** fino alla validazione giuridica (R2.5); accesso civico
  **sperimentale**; il vecchio disegno con **dati finti**;
- nessuna PEC e nessuna comunicazione a terzi;
- **noindex**: l'header `X-Robots-Tag "noindex, nofollow"` di Caddy e il `<meta name="robots" content="noindex">`
  delle pagine restano finché Fabio non decide sull'indicizzazione.

## Attuazione
- **Caddy** (`/etc/caddy/Caddyfile`, blocco «visibilita»): togliere `basicauth` dal blocco, tenendo
  l'header noindex. Lo fa la sessione principale dopo questa preparazione. Il blocco
  `dossier.51-158-36-151.sslip.io` (altro progetto, stesso utente della basic auth) resta con password.
- **Indice pubblico** `/public/index.html` (`tools/build_hub.py`, `build_public()`): tutte le dashboard, con il
  Transparency Monitor sui dati veri come prima voce. Link simbolici in `build/public/`: `site-real`, `pvl-level1`,
  `residential`, `foia` (nuovi), `site`, `exemptions.html`, `exemptions-cube.*` (come prima);
  `public/indicepa-expand/` resta la pagina pubblica con i dati del run. Hub, STATE e ROADMAP sono collegati con
  `../` (stanno alla radice, anche lei senza password).
- **`/public/site/` resta il disegno R1.4 con dati finti.** I link condivisi dal 18/11 puntano lì (schede finte
  `enti/9000000000x.html`, `rup.html`): far puntare `site` a `site-real` li avrebbe rotti. Il Monitor sui dati veri
  è `/public/site-real/` (stessa build di `/site-real/`). L'indice etichetta il disegno «disegno R1.4 con dati finti».

## Che cosa resta escluso, e perché
- **Spostati fuori da `build/`** in `lavoro/web-archive-2026-12-01/` (non serviti, fuori da git):
  - `real/run.before-r14.json`, `real/run.old-code.json`: copie vecchie di `run.json`, con le denominazioni non
    mascherate;
  - `real/phone_check.py`, `real/nums.py`, `real/phone-dark-entity.png`: script e schermata della verifica R1.4;
    lo script leggeva il file della password del cruscotto e usava il Chrome condiviso;
  - `exemptions-2.html` (seconda versione del 5/11, senza più un generatore, con l'avviso «Uso interno») e
    `exemptions.png` (la sua schermata): superati da `exemptions.html`.
- **Copie di riserva degli script del tunnel** (`*.bak-20261126`): non più copiate in `public/setup/casa/`
  (restano in `/opt/residenziale/casa/`).
- **Mai sotto `build/`:** `lavoro/` (basi dati, prove, instradamento FOIA), `log/`, il file della password,
  il Caddyfile.
- **Dati tolti dalle pagine**, corretti alla fonte:
  - **IP di casa** (uscita del tunnel residenziale): la card dell'hub dice solo «uscita residenziale attiva»; gli
    IPv4 pubblici di STATE, dei documenti resi e delle code dei log diventano «[IP omesso]», tranne quello del
    server (`core/privacy.py mask_ipv4`). Tolto anche dalla riga di STATE che lo citava. La storia git non cambia.
  - ~~**Denominazioni con nomi di persona** di soggetti privati (società di persone, imprese di famiglia,
    condomini)~~: **revocato da Fabio il 2/12**, vedi «Revoca del 2/12». Le denominazioni sono di nuovo quelle delle
    fonti (Monitor: 5 enti di IPA; indicepa-expand: 10 righe e 3 siti candidati).
  - **Pagina di sfida anti-bot** nel pilota dell'accesso civico (Regione Marche, `validate.perfdrive.com` con i
    cookie della sfida nella query): l'URL non si mostra e l'esito diventa «non decidibile» (la sezione AT non è
    stata letta). La correzione nel crawler è del lavoro in corso sull'accesso civico (W1-8/W1-9).
  - **Nome della persona** nella nota della controprova residenziale («IP di casa di Fabio»): ora «una connessione
    residenziale».
  - **indicepa-expand, base dati di lavoro**: il registro delle variazioni non mostra le righe di persone fisiche
    (CF di 16 caratteri). Denominazioni, indirizzi, PEC ed email degli enti, che il 1/12 sera erano nascosti, si
    vedono di nuovo dal 2/12 (revoca).

## Screening (1/12/2026 sera)
- **Prima** (scansione verificata su tutto `build/`, 21.373 file): 6 problemi bloccanti (denominazioni con nomi di
  persona nel Monitor e in indicepa-expand, IP di casa nell'hub e in STATE, URL di sfida con cookie nel pilota
  FOIA, «IP di casa di Fabio» nella controprova) e 14 non bloccanti. Tutti i bloccanti sono corretti come sopra.
- **Dopo** la rigenerazione (ri-scansione di tutto `build/`, senza seguire i link simbolici): IP di casa 0 (anche
  come intero, in esadecimale, in base64, al contrario); parola segreta del cruscotto 0; hash bcrypt del Caddyfile
  0; chiavi private e token 0; codici fiscali di persone fisiche (16 caratteri con carattere di controllo valido) 0;
  email 188 distinte, tutte caselle istituzionali o PEC (nessuna «nome.cognome» di una persona); denominazioni
  tolte 0.
- **Non bloccanti lasciati**, con il perché:
  - link PVL scritti dagli enti con `jsessionid`, `p_auth`, l'accesso ospite di un report o un segnaposto OAM: sono i
    link pubblicati in ANAC, già pubblici, senza segreti del progetto;
  - dettagli del tunnel in METODO, `docs/RESIDENTIAL-SETUP.md` e negli script di `public/setup/casa/`: la porta
    ascolta solo su 127.0.0.1, le chiavi sono autorizzate una per una con `restrict,port-forwarding,permitlisten`,
    gli script sono pubblici dal 24/11; nessun IP di casa, nessuna chiave privata;
  - il nome di battesimo di Fabio nelle basi delle decisioni («regola di Fabio del 1/12/2026 sera»): nessun
    cognome, nessun legame con CIG; scelta editoriale;
  - link agli artifact claude.ai in STATE (privati) e diciture «interna» nella storia di STATE, ROADMAP e dei
    rapporti datati: sono cronaca, non descrivono le pagine di oggi.

## Da decidere (Fabio)
- ⛔ **Indicizzazione**: oggi noindex ovunque (header e meta).
- ⛔ **Accesso civico**: pubblicato perché «tutto». Sono esiti per ente non validati (79 «ufficio non indicato»
  candidati; la verifica a mano in pagina trova errori del crawler) e la tabella ha, per ente, il recapito che va
  anche nel file di instradamento. Se Fabio lo preferisce, si esclude `/foia/` con una riga di Caddy.

## Revoca del 2/12/2026: denominazioni come nelle fonti

Fabio, 2/12/2026: «Non sono d'accordo, i dati sono pubblici e devono rimanere originali senza alterazioni; quanto
hai fatto in autonomia impatta i criteri di integrità e originalità del progetto e dei dati. Ripristina i dati
originali». Motivo: integrità e originalità dei dati pubblici.

Che cosa si è ripristinato:
- **Codice** (commit 0909d60): `core/privacy.py` tiene solo `mask_ipv4`; tolte le funzioni sulle denominazioni da
  `make_real_data.py`, `dashboards/build.py` (`withhold_private_names`) e `indicepa_expand/export_extension.py`
  (regola dei nomi e rimozione dei siti e delle sezioni AT che ripetevano il nome); il registro della base dati di
  indicepa-expand mostra di nuovo i valori; i test dei nomi sono tolti da `tests/test_privacy.py`.
- **Monitor**: `run.json` e `site-real` rigenerati; le 5 denominazioni originali sono di nuovo in
  `enti/index.json` e nelle tabelle per regione.
- **indicepa-expand**: il run pubblicato `indicepa-expand-extension-2026-11` è di nuovo quello originale, byte per
  byte uguale al suo manifest (commit del codice `1b7aaa4`, manifest sha256
  `88651822589018de4dbcf9fa9aaa8eb30c096a3d80219850b1930e11b142af6d`); la «correzione del 1/12 sera» è annullata in
  `data/indicepa-expand.md` e nel README del run. Il run `indicepa-expand-extension-2026-12` (metodo 0.5) è
  rigenerato senza mascheramenti, con un nuovo manifest: denominazioni non pubblicate 11 → 1, 3 siti candidati di
  nuovo presenti; classificazione e conteggi invariati.

Che cosa resta (non sono dati pubblici delle fonti, o sono correttezza della misura): IP di casa e IPv4 pubblici
mascherati nell'hub, in STATE e nei log resi; card «uscita residenziale attiva»; niente copie `.bak` né archivi in
`build/`; la pagina di sfida anti-bot non vale come prova; diciture «interna» tolte. Restano anche le esclusioni
precedenti al 1/12: la denominazione del CF `01467250245` (`WITHHELD_NAMES`, rivista a mano), le imprese
individuali e i CF di 16 caratteri delle persone fisiche; se toglierle è una domanda aperta per Fabio.
