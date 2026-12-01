# Tutto il cruscotto senza password, Transparency Monitor sui dati veri pubblico (decisione di Fabio, 1/12/2026 sera)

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
  - **Denominazioni con nomi di persona** di soggetti privati (società di persone, imprese di famiglia, condomini):
    la riga resta, cercabile per codice fiscale, il nome no (`core/privacy.py`). Monitor: 5 enti di IPA, tutti
    «Gestori di pubblici servizi» senza scheda. indicepa-expand: 11 righe (1 a mano, 10 dalla regola) e 3 siti
    candidati che ripetevano il cognome nel dominio. Gli enti pubblici intitolati a persone (scuole, APSP, caserme,
    navi) tengono il loro nome.
  - **Pagina di sfida anti-bot** nel pilota dell'accesso civico (Regione Marche, `validate.perfdrive.com` con i
    cookie della sfida nella query): l'URL non si mostra e l'esito diventa «non decidibile» (la sezione AT non è
    stata letta). La correzione nel crawler è del lavoro in corso sull'accesso civico (W1-8/W1-9).
  - **Nome della persona** nella nota della controprova residenziale («IP di casa di Fabio»): ora «una connessione
    residenziale».
  - **indicepa-expand, base dati di lavoro**: il registro delle variazioni non mostra nomi, indirizzi, PEC, email
    né righe di persone fisiche.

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
