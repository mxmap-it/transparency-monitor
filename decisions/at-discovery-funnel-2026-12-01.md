# Scoperta della sezione AT dalla home: un imbuto tracciato a livelli (decisione di Fabio, 1/12/2026)

## La decisione

Quando la mappa AT non trova la sezione «Amministrazione trasparente» partendo dalla home di un ente, oggi quella
conclusione poggia su uno scraper statico (curl più lettura dei link). Non basta. Da oggi la scoperta dalla home è un
**imbuto tracciato**, dal metodo più semplice al più costoso:

- un ente si dice «AT non raggiungibile dalla home» **solo dopo che tutti i livelli sono falliti**;
- **ogni tentativo è registrato**: livello, versione del metodo, uscita (datacenter o residenziale), ora, esito,
  prove;
- **la ricetta che ha funzionato si conserva per ente**: livello, URL di partenza, percorso dei clic o selettore,
  tipo di link (testo, immagine, JavaScript, iframe…). Alla rielaborazione si rigioca prima la ricetta più
  economica e si sale di livello solo se fallisce.

L'imbuto fa parte del metodo scientifico e del software: METODO «at-discovery-0.1», codice
`visibilita_pa/products/at/discovery.py`, documentazione e pilota nella sezione «at-discovery» di METODO.md.

## I livelli

| livello | che cosa fa | perché viene a quel punto |
|---|---|---|
| L0 statico | curl della home con lo User-Agent dichiarato del progetto, link per testo, href, title, aria-label, alt e nome file dell'immagine | costa una richiesta; trova la grande maggioranza dei casi |
| L1 statico con conoscenza | URL nell'HTML della home fuori dai link (script, JSON dei menu, `data-*`, `onclick`), indirizzi delle piattaforme AT note, sitemap, percorsi noti | nessun browser; poche richieste |
| L2 browser headless | Chromium di Playwright, DOM dopo JavaScript e rete quieta, shadow DOM e iframe della stessa origine | serve per i menu costruiti da JavaScript |
| L3 interazione da utente | banner dei cookie accettato, menu e hamburger aperti, scorrimento fino al piè di pagina, iframe di altra origine, **clic** sul candidato (gestori JS, `window.open`, redirect) | per i link che esistono solo dopo un gesto |
| L4 Chrome desktop stealth | Google Chrome vero, con finestra sotto Xvfb, profilo desktop it-IT, Europe/Rome, patch anti-rilevamento, mouse e pause umane | per i WAF che respingono i browser automatici |
| L5 residenziale | L4 dalla linea di casa (tunnel SOCKS), solo di notte | per i siti che bloccano l'IP del datacenter |

### Scelte dell'agente, da confermare

1. **L1 diviso in due.** Gli URL presi dall'HTML della home (script, piattaforme note) sono raggiungibili dalla home.
   Quelli trovati da sitemap o da percorsi noti dicono solo che **la sezione esiste**, non che la home la colleghi.
   Per questo:
   - hanno l'esito `found_not_linked` e l'imbuto continua con L2-L4 per cercare il collegamento;
   - L2-L4 riconoscono anche un link verso quell'URL noto, qualunque sia il suo testo.
   Se nessun livello trova il collegamento, l'ente resta «sezione esistente ma non raggiunta dalla home». È la
   condizione già prevista `section_not_linked_from_home`, non una «AT assente».
2. **Niente ricerca interna nell'imbuto.** La via `internal_search` di at-map invia un modulo, e i limiti lo vietano.
3. **Validazione della pagina d'arrivo.** Un candidato vale solo se la pagina d'arrivo è l'indice di una sezione AT.
   Serve il titolo o l'intestazione con «Amministrazione/Società trasparente» più almeno 3 sotto-sezioni dell'all. A
   del d.lgs. 33/2013. In alternativa bastano almeno 5 sotto-sezioni non generiche, oppure una piattaforma AT nota
   con almeno 2 sotto-sezioni. La home stessa non vale mai.
4. **Profilo di L4.** Il profilo è Linux desktop, coerente con il Chrome vero che gira sul server: UA reale senza
   «Headless», `navigator.platform` «Linux x86_64», lingue it-IT, fuso Europe/Rome, 1366×768. Una finta macchina
   Windows renderebbe il profilo incoerente: i caratteri e la pila TLS resterebbero quelli di Linux.
5. **L5 in coda solo per gli irrisolti.** Vanno in coda gli enti con esito `not_found_from_home`, `home_unreachable`,
   `captcha_challenge` e `found_not_linked`. Gli enti già trovati dal datacenter non vanno sulla linea di casa.
   *Ristretta nella 0.2, vedi il punto 12.*

### Revisione 0.2 dopo il pilota (1/12 sera), scelte dell'agente da confermare

La verifica a mano del pilota ha trovato difetti dell'imbuto, non degli enti. METODO «at-discovery-0.2» li corregge:

6. **Tedesco.** In Alto Adige il link può essere solo «Transparente Verwaltung» e la sezione in tedesco
   (piattaforma GVCC). L'imbuto riconosce il link e le sotto-sezioni nella forma tedesca della Provincia di Bolzano.
   `locate.link_score` resta solo italiano, perché lo usano anche at-map e measure.
7. **Sezione in un iframe.** Se la pagina d'arrivo incorpora la sezione da una piattaforma esterna, vale il
   contenuto dell'iframe; la sezione resta la pagina che lo contiene (`iframe_src` nella validazione).
8. **Titolare della pagina.** Una pagina d'arrivo su un altro sito, che non sia una piattaforma AT nota, vale solo
   se porta il codice fiscale dell'ente o una parola distintiva del suo nome (testo o host). Caso del pilota: la
   home di una federazione sportiva rimanda alla sezione AT del CONI.
9. **Piano anticorruzione.** «…prevenzione della corruzione e della trasparenza» nel titolo non fa di una pagina
   l'indice della sezione.
10. **Home che non è la home dell'ente.** Una pagina predefinita del server, un dominio in vendita o parcheggiato
    (`placeholder_page`) e una pagina senza testo, link né script (`empty_page`, es. «Errore connessione all'ente»)
    danno `home_unreachable` con quel `home_access`, non «AT non raggiungibile dalla home». Con `placeholder_page`
    i livelli L1-L4 si saltano, come con il DNS morto.
11. **Muri CAPTCHA dichiarati.** BitNinja («Visitor anti-robot validation… risolvere il CAPTCHA») è
    `captcha_challenge` anche se la pagina è lunga; una home completa servita con un codice d'errore (un 401) conta
    come aperta.
12. **Coda L5 ristretta** (indicazione di Fabio del 1/12 sera, «solo per gli enti con home irraggiungibile o bloccata
    dal datacenter»): entrano `home_unreachable` (non `placeholder_page`), `captcha_challenge` e gli enti il cui link
    AT forte (punteggio ≥ 95) è stato respinto dal datacenter (WAF, timeout, 5xx). Non entrano più gli altri
    `not_found_from_home` e `found_not_linked`. Prima i blocchi, ultimi i domini che non risolvono.
13. **Meno richieste agli host condivisi.** Nello stesso ente e allo stesso livello statico, un host che ha appena
    respinto curl non si riprova, e L1 non riscarica gli URL già provati in L0. Ai livelli col browser lo stesso
    indirizzo si prova una volta. Sono risparmi di richieste: non cambiano gli esiti.

## Perché il Chrome «stealth» (L4)

Fabio lo ha autorizzato in modo esplicito, per una ragione precisa.

- **Il problema.** Molti WAF «stupidi» lasciano passare gli utenti veri e bloccano un browser Playwright
  automatico. Lo riconoscono da segni che un utente non ha: `navigator.webdriver`, l'assenza di plugin, «Headless»
  nello User-Agent, l'assenza di finestra.
- **La conseguenza.** Un fallimento visto solo da un bot senza patch **non è una violazione dell'ente**: il
  cittadino la sezione la vede. Per dire «l'utente non la raggiunge» bisogna presentarsi come un utente.
- **Il confine.** L4 imita un browser desktop, non un motore di ricerca. Resta vietata ogni impersonazione di
  Googlebot, Bingbot e dei crawler IA (AGENTS.md).
- **La misura dell'indicizzabilità resta separata.** La verifica art. 9 (robots, noindex, blocchi ai motori) resta
  in map.py, con le identità dei motori. Che una sezione sia raggiungibile **solo** con Chrome stealth è un dato da
  mostrare, non una violazione di per sé.

## Limiti che restano in vigore

- **Niente CAPTCHA.** Si registra `captcha_challenge` e ci si ferma. Una challenge JavaScript non interattiva si
  aspetta per circa 15 s, senza alcun clic.
- **Niente login e niente moduli.** Si fa clic solo sui pulsanti di consenso dei banner dei cookie, mai su
  «Rifiuta» o sulle impostazioni.
- **Mai il Chrome condiviso della porta 9223**: ha il login Google di Fabio. L'imbuto lancia un Chrome proprio, con
  un profilo temporaneo pulito per ogni tentativo.
- **Ritmo e residenziale.** Almeno 5 s tra due navigazioni verso lo stesso IP (`core/pacing.py`). L5 lavora solo
  tra le 00:00 e le 07:00 Europe/Rome, con al massimo 3 connessioni. Il tunnel si prova con una richiesta vera prima
  di partire e prima di ogni ente; se è giù, L5 si ferma e lo dice (fail closed).
- **Prove fuori dal repository.** PNG, DOM e sha256 vanno in `lavoro/at-discovery/evidence/`, che `.gitignore`
  esclude.

## Che cosa cambia nel Monitor

- **Sezioni trovate.** Entrano nella mappa AT come misure aggiunte (`lavoro/at-map/additions-2026-12.jsonl`), dopo
  la solita misura di indicizzabilità (`map.py build`). Ogni risorsa porta `discovery` con livello, metodo e tipo di
  link.
- **Scheda dell'ente.** Mostra «trovata al livello Lx (metodo)», oppure l'esito dell'imbuto.
- **Panoramica.** Conta gli enti per livello.
- **Pagina Metodo.** Descrive l'imbuto.
- **Mai una violazione.** «Non raggiungibile dalla home» non è oggi una violazione nel Monitor. La classe
  `at_missing` resta «non misurata» finché Fabio non decide sul giro completo.

## Da decidere (Fabio)

- Le scelte 1-5 sopra.
- Il giro completo sugli enti «non trovati», con la stima di tempo del pilota (METODO.md, sezione «at-discovery»).
- Se e quando «AT non raggiungibile dalla home dopo L0-L5» diventa una classe di violazione (artt. 9 e 10
  d.lgs. 33/2013).
