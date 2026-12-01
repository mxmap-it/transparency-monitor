<!-- Analisi dei gap del 1/12/2026 (workflow measurement-goal-gap-analysis: 5 analisti, 5 verificatori avversari, sintesi e critico di completezza). Le correzioni del critico (§5) prevalgono sul piano. -->
# Piano di sintesi: misura AT, PVL e FOIA (stato del 1/12/2026 sera)

I numeri vengono da `build/real/run.json` rigenerato alle 21:01Z, dopo albo-1, e dai verdetti dei verificatori. Nessun gap era `wrong` o `already_done`, quindi non ne ho scartato nessuno. Alcuni gap sono stati ridotti o fusi con altri:
- **AT-02 e AT-06** erano marcati «coperto da lavoro in corso». Restano solo le parti che quel lavoro non copre.
- **FOIA-04** cambia diagnosi: non è un iframe ma JS o portlet.
- **FOIA-03** cambia diagnosi: è un bug di una riga, non JavaScript.
- **Parti già chiuse da (b):** la pagina Metodo pubblica (PUBLIC-17), la dashboard PVL L1 (PVL-15, PUBLIC-18, OPS-16) e i limiti L5 in discovery (OPS-03).
- **Fusioni:** PVL-16 entra in PVL-01; i gap duplicati fra dimensioni stanno nella stessa riga.

---

## 1. Obiettivo di misura e copertura di oggi

### AT, sezione «Amministrazione trasparente»
**Obiettivo.** Per ciascuno dei 23.895 enti (IPA con gli uffici aggregati al padre, più 125 autonomi) serve uno stato AT aggregato e confermato.
- **Risorse:** sezione primaria dalla home, sottosezione «Bandi di gara e contratti», host dei documenti, piattaforme.
- **Vie:** si raggiungono per tre vie e si confrontano: home con imbuto tracciato L0→L5, ricerca interna, URL L.190/ANAC.
- **Esiti** (tassonomia §5.4): indicizzabile; non indicizzabile (art. 9); solo browser; bloccata ai datacenter; introvabile dalla home (è un dato); assente; fonti discordanti. Ogni esito ha prove sha256 collegate alle tracce.
- **Conferme:** ≥ 60 min per robots, noindex e WAF; 3 giorni e controprova da casa per rete e IP.
- **Ciclo e pubblicazione:** ciclo mensile con diff e tasso di correzione; feed at-map versionato; scheda ente A8.
- **Esclusi dal verdetto:** l'albo pretorio e la catena TLS incompleta non decidono mai lo stato.

**Copertura oggi**
- **Stati:** in regola 8.315; non indicizzabili 1.156; bloccate ai datacenter 733; solo browser 11; **non misurati 13.680 (57%)**.
- **Confidenza:** confirmed 733 (solo i blocchi datacenter); measured 9.482 (un solo passaggio dal server); unknown 13.680.
- **Risorse:** 13.407, tutte `at_section`. Per via di scoperta: pvl_link 13.321, home_link 82, anac_l190 2. Tutte le 15.175 risorse di cross-pvl sono `secondary`.
- **Vie:** ricerca interna e paths_agree «non misurate» per tutti; `at_discovery` è vuoto.
- **Imbuto pilota (180 enti):** 153 trovati dalla home (L0 123, L2 12, L4 18); 27 in coda L5, nessuno fatto.
- **Giro di (a):** in avvio con `targets` su circa 23.813 enti: 13.645 non misurati e 10.168 misurati senza via dalla home.
- **Controprova AT:** 1.253 datacenter_blocked, 369 blocked_everywhere, 148 recovered; 3.006 coppie cross-pvl non provate da casa.
- **Feed:** export at-map del 24/11 (11.341 enti, schema 0.3) non pubblicato. Monitor pubblico ancora con dati finti.

### PVL, link ai documenti di gara
**Obiettivo.** Per ogni CIG BDNCP dal 1/1/2024 (3.734.844 nel mirror, 3.555.257 nel perimetro) si misurano le caratteristiche C1-C9 del link.
- **L0, dal mirror:** C1-bis e C1, con lo stato di esenzione per CIG e la verifica A4.
- **L1, su tutti i 790.235 URL distinti:** C2-C4.
  - Esiti di rete: regola dei 3 giorni.
  - C2/C3 di rete: «confermato» solo dopo la controprova da casa.
  - Link scritti male: violazioni tipizzate.
  - TLS incompleta: avviso tecnico, non violazione.
  - Accesso parziale: registrato con `access_scope`.
  - C4: confronto fra run mensili.
- **L2:** C5-C6.
- **L3:** C8, solo come indicatore.
- **Conteggi e vista pubblica:** violazioni in CIG, misure in URL; la vista pubblica mostra solo «confirmed».
- **Pubblicazione:** feed pvl-level0..3 con manifest e tag; Monitor con esiti per CIG e prove; pagina piattaforma; norme con livello [V]/[I].

**Copertura oggi** (CIG del perimetro, salvo dove indicato)
- **L0:** un solo run (mirror al 1/10). Le esenzioni esistono solo come cubo senza entity_id: 114.304 non conformità candidate sull'universo.
- **L1:** 597.420 URL misurati su 790.235, dal solo server; colonna stability vuota.
- **Conteggi del Monitor:**

| voce | CIG | nota |
|---|---:|---|
| C1-bis | 619.241 | grezzi |
| C1 | 136.927 | grezzi |
| C2/C3 confermati | 67.308 | 16.717 URL |
| candidati | 69.472 | 10.764 URL |
| host interno | 2.227 | tipizzato |
| refuso dell'host | 356 | tipizzato |
| .gov.it scaduto | 214 | tipizzato |
| **totale violazioni** | **895.745** | — |
| unreachable_pending | 115.228 | fuori dai totali; 32.111 URL HTTP/accesso mai confermati |
| datacenter_blocked | 90.793 | fuori dai totali |
| link_unknown | 11.701 | — |
| link_not_sampled | 250.849 | — |

- **Controprova residenziale:** 25.756 URL su 54.353 (47,4%), ultimo verdetto il 30/11 alle 23:02Z.
- **L2, L3:** zero. Nessun feed PVL pubblicato, nessun tag.

### FOIA, accesso civico
**Obiettivo.** Per ogni ente con sezione AT raggiunta dalla home:
- **Elementi da rilevare:** pagina dell'accesso civico; ufficio con `ufficio_tipo` e recapiti; canale online; RPCT e potere sostitutivo; moduli archiviati; registro degli accessi (presenza, formato, ultima voce).
- **Per ente:** instradamento consigliato e confidenza per campo, con prova sha256.
- **Esiti su due assi:** obbligo (conforme / violazione / non verificabile; `foia_not_found` non è mai violazione) e raccomandazione sul registro.
- **Qualità promessa:** gold set ≥ 200 enti; richiamo sull'«ufficio pubblicato» ≥ 85% a precisione invariata; ≥ 90% dei campi.
- **Cadenza e pubblicazione:** giri datati con cambiamenti.csv; open data CC BY 4.0 schema 1.0 ed export per ACO.
- **Vincoli:** priorità sotto PVL e AT; nessuna PEC.

**Copertura oggi.** Solo il pilota su 200 enti (0,8%): 36 conformi, 79 `office_missing`, 57 `not_found`, 28 `not_decidable`.
- **Precisione della «violazione»:** circa 4/10. Il 24% dei casi viene da sotto-pagine non seguite.
- **Conformi:** 14 su 36 reggono solo su header, nav o footer.
- **trasparenza-pa.net:** 20 dei 26 `not_found` si recuperano offline.
- **Richiamo** sull'«ufficio pubblicato»: 8/14.
- **Registro**, sui 115 enti con pagina: aggiornato 22, fermo 37, senza data 14, assente 42.
- **Instradamento:** ipa_pec 110, at_access_page 78, vuoto 12.
- **Partenze:** 10.215 enti hanno una partenza AT viva, quasi tutte da link PVL.
- **Pubblicazione:** niente pubblicato né esportabile.

---

## 2. Gap residui (tabella unica, righe fuse fra dimensioni)

Legenda Rete: `—` nessuna · `server` · `notte` = tunnel residenziale 00-07, massimo 3 connessioni · `Chrome` = Chrome condiviso, poche pagine.

| ID | Titolo | Prio | Taglia | Gate Fabio | Rete | Dipende da | Pacchetti |
|---|---|---|---|---|---|---|---|
| AT-01 | 13.680 enti senza stato AT: dopo il giro di (a) manca la catena export → `map.py build --ladder` → recheck → additions → run.json; semi beta/L.190 non usati | P0 | XL | no | server+notte | export di (a), AT-M1, AT-18, AT-M2 | W1-7, W2-3 |
| AT-02 (residuo) | Sezione primaria dei 10.168 misurati solo da PVL: la cerca (a); restano l'integrazione nel Monitor e il robots dell'host istituzionale per le sezioni PVL | P0 | L | no | server | (a), AT-M2 | W1-2, W2-2, W2-3 |
| AT-M2 | additions: stesso URL scartato, falsi «non misurato →», sezioni non vive perse, `home_link_path="/"` | P1 | M | no | — | W2-0 | W2-2 |
| AT-M1 | `map.py --ladder` usa il tunnel a ogni ora e fino a 8 connessioni | P1 | S | no | — | W1-0 | W1-2, W2-3 |
| AT-03 | Nessuna conferma AT: 9.482 measured da un passaggio; manca `recheck`, mancano confirmation e ko_days | P0 | L | no | server | W1-0 | W1-2, W2-2 |
| AT-18 | `active_block` legge le firme WAF anche sui 200: 11 solo-browser falsi, errore replicato nel giro completo | P1 | S | no | server | — | W1-2 (prima di W2-3) |
| AT-04 | 733 «bloccate ai datacenter confermato» con prove deboli: 182 enti passati solo col browser, 1 notte, nessun hash, nessuna seconda origine | P1 | M | no (VPNGate sì) | server+notte | W1-0, fine controprova | W1-2, W1-1, W2-2 |
| AT-M3 | robots.txt 5xx o timeout letto come «nessun divieto» (RFC 9309); stato non registrato (2.283 risorse senza robots) | P2 | S | no | server | — | W1-2, W2-2 |
| AT-05 | Mappa PVL poco validata: 8 google.com/url, AT di enti terzi (anticorruzione.it 12…), 12 PDF + 8 XML + 1 ZIP, 2.473 pagine profonde, precisione mai stimata | P1 | L | no | server (offline se c'è il blob) | validate_landing di (a) committato, W1-12 | W2-4a |
| AT-06 (residuo) | Coppie cross-pvl: avanzano da sole col cron; resta il conflitto sul tunnel con L5 | P2 | — | no | notte | W1-1 | W1-1 |
| AT-M4 | 3.006 coppie candidate (2.754 enti) invisibili; 0 enti «candidate» | P2 | M | no | — | W2-0 | W2-2 |
| AT-07 | Via L.190 e paths_agree: `l190_url=""` nell'export, paths_agree scritto fisso | P1 | S-M | no | server | W1-7, (a) | W2-3, W2-2 |
| AT-08 + PUBLIC-11 + OPS-15 + FOIA-14 | Prove non collegabili: manca `traccia_sha256`; robots.txt non salvato; controprova senza sha256 né screenshot; 89.244 blob in archivio senza indice | P1 | M | sì solo per pubblicare il contenuto | —/notte | — | W1-12, W1-2, W1-1, W1-9, W2-2, W2-5 |
| AT-09 + PUBLIC-07 | Export at-map fermo al 24/11 (schema 0.3 con 4 campi non dichiarati), senza regole, additions, uffici né imbuto | P1 | M | no | — | W1-11, W2-2, W2-3, fine controprova | W1-11, W2-7 |
| AT-10 + OPS-08 | Nessun ciclo mensile AT (`at_run.sh`, diff per risorsa ed ente, tasso di correzione) | P1 | L | sì (giro, cron) | server | primo giro completo | W2-9, W3-2 |
| AT-11 + PUBLIC-03 + PUBLIC-26 | Monitor pubblico ancora dummy; scheda A8 senza mappa, vie, livello dell'imbuto e prove; Mappa AT inesistente | P0 | M | sì (go-live, D1, D9) | Chrome | W2-1, W2-2, W2-5, W2-7 | W2-5, W3-4 |
| AT-12 + PVL-06 | Indicizzazione effettiva e crawler IA non misurati; accesso parziale contato in AT (733 enti) ma non in PVL (90.793 CIG) | P1 | M | sì (qualificazione, D3) | Chrome+server | — | W1-7, W1-16, W2-2, W3-5 |
| AT-13 | Mancano la sottosezione «Bandi di gara e contratti», doc_host, portali tipizzati e sources_disagree | P2 | L | no | server | build di W2-3 finito | W2-4b |
| AT-14 | at_missing count=null; nessun ricontrollo a 3 giorni di home_unreachable e not_found | P2 | M | sì solo per «violazione» (D7) | notte | L5 di (a) | W2-3, W2-2 |
| AT-15 | 756 enti senza sito IPA (602 senza URL, 154 con L.190) più 105 .gov.it scaduti | P2 | M | no | Chrome+server | — | W1-7, W2-3 |
| AT-16 | 409 enti confermati in controllo pubblico fuori dal Monitor | P3 | M | sì (D13) | server | — | W3-5 |
| AT-17 | Difformità (at_label_nonstandard, link immagine o JS, anac_l190_stale) non arrivano al Monitor; link_kind delle ricette non tradotto | P2 | S | no | — | W2-3 | W2-3, W2-2 |
| AT-19 + PVL-15 + PUBLIC-18 + OPS-16 | Incoerenze residue (dettaglio sotto la tabella) | P2 | M | no | — | (b) chiuso | W1-5, W1-15, W2-6 |
| AT-20 | Ricerca interna esclusa dall'imbuto, contro SPECIFICA §5.3 | P2 | M | sì (D6) | server | — | W3-5 |
| AT-21 | 49 risorse di uffici su altri domini (24 enti) | P3 | S | sì (D13) | — | — | W1-16, W3-5 |
| PVL-01 + PUBLIC-14 + PVL-16 + PVL-M2 | 32.111 URL HTTP o di accesso mai confermati (115.228 CIG) e verdetti negativi ignorati (dettaglio sotto) | P0 | M | no | server | W1-0 | W1-3, W2-1 |
| PVL-03 + OPS-M1 | Confermati per inferenza dai campioni del tunnel conteso (dettaglio sotto) | P0 | M | no | notte+server | W1-0 | W1-1, W1-3, W2-1 |
| PVL-04 + OPS-01 | Controprova al 47,4%: restano 8.563-14.200 URL su 7.249 host (3-5 notti utili); tunnel fermo dal 27 al 29/11 senza allarme | P0 | M | no | notte | — | W1-1 |
| OPS-04 | Il watchdog non vede i job vivi ma fermi (notte 30/11 persa) | P1 | S | no | — | — | W1-1 |
| PVL-M1 + PVL-17 | ~2.250 link malformati misurati come tool_error o dns_error, più 2.981 CIG con URL non normalizzabile, invece di C2 `invalid_url`; da rimisurare circa 100 tool_error veri e 421 discordanze OONI | P1 | S | sì solo il nome del tipo (D4) | —/server | — | W1-3, W2-1 |
| PVL-02 + PUBLIC-01 | C1-bis e C1 grezzi (756.168 CIG) nei totali; esenzioni senza stato per CIG | P0 | M | sì per la regola dei totali (D2) | — | — | W1-4, W2-1, W3-5 |
| PVL-05 | 250.849 CIG mai misurati (192.800 URL): misura completa in circa 2 giorni nel giro di dicembre | P1 | M | sì (D8) | server | W1-0, W1-3 | W3-1 |
| PVL-07 | Livello 2 (C5 e C6) assente; il dummy pubblico mostra C5/C6 | P1 | XL | in parte (D5) | server | W1-0 | W1-6, W3-5 |
| PVL-08 | Livello 3 (C8) assente | P2 | L | no | server | — | W1-6, W3-1 |
| PVL-09 + PUBLIC-05 + PUBLIC-06 + OPS-10 | Nessun feed PVL (dettaglio sotto) | P0 | M | no | — | PVL-01, PVL-03, PVL-04 | W1-4, W1-11, W2-5, W2-7 |
| PVL-10 + PUBLIC-M1 | Nessun esito per CIG con prove; la scheda ente non elenca i CIG | P1 | M | no | — | W2-0 | W2-1, W2-7 |
| PVL-11 + PUBLIC-13 | Norme sbagliate (C5 e C1-bis attribuiti alla del. 529, C1 all'art. 88), anche in pagina pubblica; nessun livello V/I/R | P1 | S | no | — | — | W1-13, W2-1 |
| PVL-12 + OPS-06 + OPS-07 + PUBLIC-M3 | Nessuna cadenza: mirror al 1/10, link_cig del 4/11, level0 sovrascrive, `pvl_level1.sh` senza `sample` né `--previous`, C4 vuoto | P1 | L | sì (D8) | server | W1-3, W1-4, W1-15 | W3-1 |
| PVL-13 | Verifica A4 mai fatta (B6 46.626, L5+L6 53.519, B4 14.159) | P2 | M | no | server (API ANAC) | — | W1-4 |
| PVL-14 | pvl-0.2 «nessuna applicata»: D1-D9, artt. 32 e 59 non archiviati, 83 non letto | P2 | L | sì (D11) | server | — | W1-16, W3-5 |
| PVL-18 | Refusi «senza www» fuori .gov.it: ≤ 190 URL su 128 host | P2 | S | no | server (DNS) | — | W1-5, W2-1 |
| PVL-19 | Manca la pagina piattaforma e hoster PVL | P2 | M | no | — | W2-0 | W2-1 |
| PVL-20 | C7 e C9 non calcolati; R2.2 segnato «fatto» | P3 | S | no | — | — | W1-4, W1-15 |
| PVL-M3 + PUBLIC-16 | Sintesi pubblica del 7/11 superata | P2 | S | sì per il ritiro (D10) | — | — | W1-15 |
| FOIA-01 | 79 «omessa pubblicazione» con precisione circa 4/10, testo già nel repo pubblico | P0 | M | no | server (rifare il pilota) | — | W1-8, W1-10, W2-6 |
| FOIA-M1 | Sotto-pagine «semplice» e «generalizzato» mai aperte (19 dei 79) | P0 | M | no | server | W1-12 | W1-9 |
| FOIA-07 + FOIA-M2 | Estrazione da header, nav e footer (14 conformi su 36, 55 PEC su 78); nomi d'ufficio dal menu; nessun LLM | P0 | M | no | — | — | W1-8 |
| FOIA-03 | trasparenza-pa.net: il filtro `path=='/'` scarta `/?codcli&node=26178` (20 casi recuperabili) | P0 | S | no | — | — | W1-8 |
| FOIA-02 (residuo) | `at_start` sceglie il primo URL alfabetico; deve leggere `recipes.at_url` e registrare la provenienza | P0 | S | no | — | ricette di (a) | W1-9, W2-8 |
| FOIA-05 | Gold set ≥ 200 enti con schede per campo | P0 | L | no | Chrome | W1-12 | W1-10 |
| FOIA-06 + OPS-22 | Codice non pronto al giro completo (SAMPLE e DB fissi, TODAY=1/12, niente run_id, eccezioni come esito, universo da run.json, circolare) | P0 | M | sì solo il lancio (D8) | server | — | W1-9, W3-3 |
| FOIA-M5 | Nessun replay offline sulle 169 pagine archiviate su 172 | P1 | S | no | — | W1-12 | W1-9 |
| FOIA-08 + FOIA-M3 | Registro cercato in un solo posto, `files[0]`, data presa dal testo; errori tecnici diventano «assente» o «non trovato» | P1 | M | no | server | — | W1-8, W1-9 |
| FOIA-04 | trasparenza-valutazione-merito.it (652 enti): contenuto via JS o portlet | P1 | M | no | server | L2 di W2-8 | W1-9, W2-8 |
| FOIA-09 | Nessun imbuto L2-L5 per «Accesso civico», nessuna lettura oltre TLS non valido, nessuna ricetta | P1 | L | no | server+notte | (a) chiuso | W2-8 |
| FOIA-10 + FOIA-M4 | Universo: 13.680 enti senza AT misurata; regole solo in italiano (466 enti a Bolzano) | P1 | S | no | server | W2-3 | W1-8, W2-8 |
| FOIA-11 | Instradamento senza `ufficio_tipo`, catena di regole né ENT-R34 (UO SFE già in locale) | P1 | M | no | — (AOO: server) | — | W1-9 |
| FOIA-12 + PUBLIC-25 | Schema 1.0 ed esportatore assenti; collocazione dell'open data non decisa | P1 | L | sì solo pubblicazione e collocazione | — | W1-9 | W1-9, W3-3 |
| FOIA-13 | Moduli non scaricati né tipizzati | P2 | M | no | server | — | W1-8, W1-9 |
| FOIA-15 | Nodi normativi aperti | P1 | S | sì (D12) | — | — | W1-16 |
| FOIA-16 | Pagine condivise (Difesa ×3, MiC ×5) | P2 | S | sì per il titolare (D12) | — | — | W1-9 |
| FOIA-17 + FOIA-21 | Dashboard non scalabile (circa 22 MB all'universo, 300 righe); percentuali non estrapolabili | P2 | M | no | — | — | W1-10 |
| FOIA-18 + FOIA-20 | Niente giri datati, cambiamenti.csv, Last-Modified né canale di ritorno da ACO | P2 | M | sì solo il cron | — | W1-9 | W1-9, W3-3 |
| FOIA-19 | FOIA-PILOT dice «143» (sono 115) e ha stime vecchie; FOIA assente da README e ROADMAP; la spec esterna cita uno script inesistente | P2 | S | no (l'altro repo: con ok) | — | — | W1-10, W1-15 |
| PUBLIC-02 + OPS-09 | run.json non rigenerabile: 21-22 ingressi vivi, nessun commit, sha256 o argomenti, method_version scritto a mano | P0 | L | no | — | W2-0, W1-11 | W2-7 |
| PUBLIC-04 | Regola pubblica sulla confidenza non decisa (con «solo confirmed»: AT 733 enti su 1.900, PVL 67.308 CIG su 895.745) | P0 | S | sì (D1) | — | — | W1-16, W3-4 |
| PUBLIC-12 | Builder pubblico: dice «solo confermato» ma somma tutti i livelli; card PEC; Approfondimento e RUP pubblici nel dummy | P1 | M | no | — | W2-0 | W2-5 |
| PUBLIC-10 + OPS-11 + PUBLIC-M4 | Run «immutabile» riscritto 5 volte; versione 0.1 ancora nel repo archivio; 3 sezioni d'albo da correggere in un r1 | P1 | S | no (nota nel repo archivio: sì) | — | — | W1-11, W2-7 |
| PUBLIC-08 | Nessuna release né credenziale gh (i file grandi stanno comunque sotto 95 MB) | P1 | S | sì (token, D14) | server | — | W1-11, W3-6 |
| PUBLIC-09 | 0 tag `run/<id>` | P1 | S | no | server (push) | — | W1-11 |
| PUBLIC-15 | Ingressi congelati di indicepa-expand non pubblicati | P1 | S | no | — | W1-11 | W2-7 |
| PUBLIC-17 + OPS-12 | Versioni disallineate (titolo METODO letto da `publish_run.sh`, indexability 0.2, legacy-govit 0.2, confidence-0.1 fuori registro, at-discovery-0.2, dummy 1.2.1) | P2 | S | no | — | — | W1-14, W1-5, W1-13, W2-6 |
| PUBLIC-19 + OPS-20 | README «privato», nucleo e profili, `giro.sh`; SPECIFICA §1; data/README; PROBING-METHOD | P2 | S | no | — | — | W1-15, W1-11 |
| PUBLIC-20 + PUBLIC-21 + PUBLIC-27 | LATEST punta al pilota; schemi fuori posto; niente schema_version, NDJSON, entity_id né site_id | P2 | M | no | — | — | W1-11 |
| PUBLIC-22 + OPS-17 | changes/ e series/ citati ma inesistenti; campaigns/ vuoto | P2 | L | no | — | serie: secondo run | W1-11, W2-9, W3-1 |
| PUBLIC-23 | Nessun controllo automatico di coerenza | P2 | M | no | — | — | W1-14, W2-6 |
| PUBLIC-24 | Articoli senza link alle misure; flusso di approvazione aperto | P2 | S | sì per la pubblicazione (D10) | — | — | W2-5 |
| PUBLIC-28 | noindex (Caddy e meta in `build.py`), titolo, dominio, file .bak pubblici | P3 | S | sì in parte (D9) | — | — | W2-6, W3-4 |
| PUBLIC-M2 | Dummy pubblico con piattaforme reali e numeri inventati | P2 | S | no | — | — | W1-13 |
| OPS-02 + OPS-21 (budget) | Pacer solo dentro il processo (rimisura e FOIA insieme su trasparenza-pa.net il 1/12); nessun budget né verifica della blacklist | P1 | M | no | — | — | W1-0 |
| OPS-03 + OPS-M3 | Tetto di 3 connessioni non comune a tutti i job; L5 a capacità zero fino a fine controprova; imbuto senza watchdog | P1 | S | sì per le nuove righe del watchdog (D8) | — | W1-0 | W1-0, W1-1, W2-3, W3-2 |
| OPS-05 + OPS-18 | Pipeline cablata su novembre (39 file con date fisse), nessun runbook, IPA e SFE senza comando datato | P1 | L | no | server (IPA) | — | W1-15, W1-1..4, W2-7 |
| OPS-13 | Fixture d'invarianza solo per la 1.2.x | P2 | M | no | — | — | W1-14 |
| OPS-14 | 1.061 errori rc97 del 26/11 (tunnel conteso) tenuti come esito | P2 | S | no | notte | fine controprova | W1-1 |
| OPS-M2 | Pagine pubbliche rigenerate ogni ora dall'albero di lavoro sporco | P2 | S | no | — | (b) chiuso | W2-6 |
| OPS-19 | Nessun backup di `lavoro/` (5,1 GB, misure non ripetibili) | P2 | S | sì (D14) | — | — | W1-15, W3-6 |
| OPS-23 | Niente CI; 9 test Playwright saltati; 11 test scrivono in `lavoro/` | P3 | S | no | — | — | W1-14, W1-11 |
| OPS-24 / OPS-25 / OPS-21 (VPNGate) | UA vecchio; vecchio `tunnel.ps1` (dalle 17:52 nessun accesso: verificare); seconda origine | P3 | S/M | sì (D14) | — | — | W1-1 (verifica), W3-6 |

**Dettaglio delle righe più lunghe**
- **AT-19 + PVL-15 + PUBLIC-18 + OPS-16:**
  - FINALIZATION §2 (fase 1 stimata «1,5–2 giorni»);
  - hub: 38.297 invece di 54.353, cross-pvl «fermo» nonostante il `.finished`, `tunnel.ps1`;
  - ROADMAP con R0.1, R0.7 e R1.4 ancora ⛔; STATE dice «privato»;
  - Esito della decisione legacy-govit;
  - `docs/AT-DISCOVERY-FUNNEL.md` mancante.
- **PVL-01 + PUBLIC-14 + PVL-16 + PVL-M2:**
  - 24.155 URL con esito indipendente dall'origine (404, login, redirect, soft-404) vanno trattati come C2/C3 measured e diventano confirmed con un secondo passaggio;
  - 6.450 URL con esito di accesso restano candidate; 1.534 KO anche da casa diventano confirmed;
  - circa 750 URL `not_reproduced` contati «ok» nonostante un esito finale KO.
- **PVL-03 + OPS-M1:**
  - 6.318 URL confermati con campioni presi solo il 25-26/11: Esercito 3.472, Aeronautica 693, Marina 598, difesa.it 567;
  - 255 URL di rete confermati da campioni WAF;
  - 3.493 `tls_invalid` su 60 host oggi validi;
  - certificato FortiWEB su acquistinretepa.it.
- **PVL-09 + PUBLIC-05 + PUBLIC-06 + OPS-10:**
  - staging del 24/11 su commit sporco a3305c4 (6 run su 7);
  - mancano violation_type, tls_subtype, url_state e cig_url;
  - nessuno sha256 delle fonti; parquet d64078b3 diverso da quello pubblicabile 760adca4;
  - exemptions.html cita ancora il vecchio repo.

---

## 3. Pacchetti di lavoro

### Regole comuni a tutti i pacchetti
- **Repo e test.** Repo `/home/mxmap.it/visibilita-pa`. Test con `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider <file>`. La suite di base oggi dà 211 passati e 9 saltati.
- **Commit e push come mxmap.it, solo sui file del pacchetto:**
  `sudo -u mxmap.it -H bash -lc 'cd /home/mxmap.it/visibilita-pa && git add <file> && git commit -m "…" && git push'`
  - Mai `git add -A`.
  - Prima di iniziare, `git status --short <file del pacchetto>` deve essere vuoto.
- **File vietati in ondata 1.**
  - **Di (a):** `products/at/discovery.py`, `tests/test_at_discovery.py`, `tests/fixture/discovery/`, `scripts/at_discovery_{run,l5}.sh`, `scripts/residential_night_stop.sh`, `decisions/at-discovery-funnel-2026-12-01.md`.
  - **Di (b):** `tools/make_real_data.py`, `dashboards/{build,exemptions,pvl_level1}.py`, `products/pvl/home_check.py`, `products/at/{rules,indexability}.py`, `tools/at/additions.py`, `tools/build_hub.py`, `tools/indicepa_expand/{build_public_page,build_dashboard}.py`, `METODO.md`, `STATE.md`, `docs/FINALIZATION-2026-11.md`, `docs/REVIEW-R1.4-2026-12.md`, `tests/{test_real_data,test_home_check,test_at_rules}.py`, `build/public/*`.
- **Registro METODO.**
  - In ondata 1 ogni pacchetto che cambia una misura alza la costante di versione nel codice.
  - Scrive riga di registro e paragrafo in `docs/metodo-pending/<pacchetto>.md`, un file per pacchetto.
  - W2-6 li unisce in METODO.md. Il ritardo di un'ondata rispetto a SPECIFICA §0-bis va dichiarato nel file.
- **API importate da (a) e (b): non cambiarne la semantica in ondata 1.** Si aggiungono solo funzioni nuove.
  - `map.access_outcome` (usata da discovery.py);
  - `dedup.normalise`, `INVALID`, `url_id` (usate da make_real_data);
  - `exemptions.FAMILIES` (usata da dashboards/exemptions.py);
  - le funzioni esistenti di `core/confirmation` (usate da level1, scanner, run).
- **Risorse condivise.**
  - Ogni job di rete parte dopo W1-0 (Pacer fra processi, ≥ 5 s per IP).
  - Il tunnel si usa solo con uno slot di `core/tunnel.py`, dalle 00 alle 07.
  - Chrome condiviso: un pacchetto alla volta (`flock lavoro/locks/chrome.lock`), solo sedute brevi.
  - Niente cron nuovi, nessuna PEC.
- **Coordinamento con (a)**, da inviare subito:
  1. dopo il commit di W1-0, riavviare il runner dell'imbuto, perché adotti il Pacer condiviso;
  2. non cambiare `access_outcome`;
  3. scrivere `docs/AT-DISCOVERY-FUNNEL.md` (altrimenti lo scrive W2-3);
  4. rendere esplicita la priorità: la controprova occupa le 3 connessioni, quindi L5 parte solo dopo il suo `.finished`.

**Cosa resta fuori da (a) e (b)**, preso in carico qui:
- **Da (a):** misura dell'indicizzabilità delle sezioni trovate, additions e run.json (W2-3); via L.190 e semi (W1-7, W2-3); difformità link_kind (W2-3); ricontrollo a 3 giorni (W2-3); tunnel e watchdog (W1-0, W3-2); consumo FOIA (W2-8).
- **Da (b):**
  - conferma degli esiti HTTP (W1-3, W2-1);
  - esenzioni nel Monitor (W1-4, W2-1); norme (W1-13);
  - builder pubblico (W2-5); sintesi del 7/11 (W1-15);
  - «Come riprodurre» delle esenzioni (W2-5); contatori dell'hub e FINALIZATION residua (W2-6);
  - method_version (W2-6, W2-7).

---

### ONDATA 1: subito, senza toccare i file di (a) e (b)

Ordine: W1-0 e W1-1 subito. W1-1 deve fare il requeue entro la sera del 2/12, prima della notte 2-3/12. I pacchetti con rete dal server partono dopo il commit di W1-0 e il riavvio di (a). Gli altri pacchetti possono partire subito.

**W1-0 OPS-PACE: ritmo e tunnel condivisi fra processi** (S-M, mezza giornata)
- **Gap:** OPS-02, OPS-21 (budget e verifica della blacklist), OPS-03 (helper), AT-M1 (helper).
- **File:** `visibilita_pa/core/pacing.py`, `visibilita_pa/core/tunnel.py` (nuovo), `tests/test_pacing.py`, `tests/test_tunnel.py` (nuovo), `tools/ops/blacklist_check.py` (nuovo).
- **Lavoro:**
  1. `Pacer` con stato condiviso in `lavoro/pacing/pacing.sqlite` (chiave IP → `next_ts`, `BEGIN IMMEDIATE`), trasparente per tutti i chiamanti; se il DB non è disponibile si ripiega sul ritmo in memoria.
  2. Budget per chiave e giorno configurabile e registrato.
  3. `core/tunnel.py`:
     - `in_night_window()`;
     - `acquire_slot(job)` su 3 lock `lavoro/residential/tunnel-slot-{1,2,3}.lock`;
     - `slots_in_use()`;
     - una tabella di priorità: countercheck > cross-pvl-residential > recheck indicepa > L5 > ladder di map.
  4. `blacklist_check.py`: campione di host sensibili dal server e da casa, prima di ogni giro, con esito scritto in un file.
- **Rete:** nessuna.
- **Verifica:** `pytest tests/test_pacing.py tests/test_tunnel.py`, poi la suite completa.
- **Chiusura:**
  - con 2 processi sullo stesso IP finto e 20 richieste, l'intervallo minimo misurato è ≥ 5,0 s;
  - il quarto slot viene rifiutato;
  - fuori finestra `acquire_slot` restituisce None;
  - la suite completa resta a ≥ 211 passati.

**W1-1 RES: controprova residenziale, sorveglianza, ripassi** (M; codice di giorno, notti dal 2/12)
- **Gap:** PVL-04, OPS-01, OPS-M1, PVL-03 (requeue dei campioni, Difesa, FortiWEB), OPS-04, OPS-03 (adozione degli slot), OPS-15, OPS-14, AT-06, AT-04 (parte da casa, dopo il `.finished`), OPS-05 (parametri), OPS-25 (verifica).
- **File:** `tools/residential/countercheck.py` (toccato da (b) per 2 righe nel commit 7bbbd82: verificare che sia pulito), `scripts/jobs_watchdog.sh`, `tools/indicepa_expand/confirm_sites.py`, `tools/indicepa_expand/validate_control.py`, `tests/test_residential_countercheck.py`, `tests/test_watchdog.py` (nuovo).
- **Passi:**
  1. **Mattina del 2/12, ore 07:05.** Controllare la notte appena passata, la prima con la correzione 5fa4d40. Le righe per ora: `sqlite3 -readonly lavoro/residential/countercheck-2026-11.sqlite "select substr(ts,1,13),count(*) from results where ts>='2026-12-02' group by 1"`. Nessun «attendo fino a 20 min» ripetuto nel log.
  2. **Requeue del periodo conteso**, fuori dalla finestra 00-07 e dopo una copia `countercheck-2026-11.pre-requeue-20261202.sqlite`:
     - comando `requeue-contested` che sposta in `results_requeued` le righe con motivo;
     - criteri: `verdict='blocked_everywhere'`, esito dal server di rete o http_5xx, `ts` fra 2026-11-25T00:00Z e 2026-11-30T16:43Z;
     - prima i campioni dei 64 host coinvolti, fra cui i 4 della Difesa: circa 130-700 URL.
  3. **FortiWEB:** i `tls_hostname_mismatch` con CN di un WAF (per esempio «FortiWEB») entrano nella controprova, con una riga in metodo-pending.
  4. **Slot del tunnel:** adozione di `core.tunnel.acquire_slot` in countercheck e confirm_sites.
  5. **Prove:** sha256 del corpo e `store_blob` della risposta da casa e della riprova dal server; `origin_snapshot` per notte (IP e ASN, senza esportare l'IP di casa).
  6. **Watchdog:** se il processo è vivo ma il DB non avanza da 40 min dentro la finestra, scrivere un allarme in `lavoro/residential/health.json`, fermare e rilanciare.
  7. **Parametri:** `--run`, `--level1-run`, `--cross-run`.
  8. **Ripasso indicepa:** dopo il `.finished` della controprova e di cross-pvl-residential, requeue dei 1.061 rc97 di `expand.sqlite` (dopo una copia), con una riprova sola.
  9. **AT-04 da casa:** 2 notti sui 1.106 datacenter_blocked, con noindex, page_sha256 e traccia.
  10. **Vecchio tunnel:** controllare in `auth.log` il 2/12 se `tunnel.ps1` ha smesso di collegarsi.
- **Rete:** notte, con le righe di cron già approvate (si modifica lo script, non il crontab).
- **Verifica:**
  - `.venv/bin/python tools/residential/countercheck.py status`;
  - `sqlite3 -readonly … "select count(*) from results where verdict='blocked_everywhere' and ts between '2026-11-25' and '2026-11-30T16:43' and server_outcome in ('timeout','connection_closed','dns_error','http_5xx')"` deve dare 0 dopo il requeue;
  - `cat lavoro/residential/health.json`;
  - `pytest tests/test_residential_countercheck.py tests/test_watchdog.py`.
- **Chiusura:**
  - esiste `countercheck-2026-11.finished`;
  - i 64 host contesi sono ricampionati con data ≥ 2/12;
  - il test di stallo genera l'allarme;
  - i 1.061 rc97 sono riprovati;
  - le 1.106 sezioni AT hanno 2 notti da casa.

**W1-2 AT-MAP: misura at-map corretta e confermabile** (M-L; codice 1-2 giorni, poi recheck per almeno 3 giorni)
- **Gap:** AT-18, AT-03 (misura), AT-M1 (parte map), AT-M3 (registrazione), AT-04 (scala dal server), AT-08 (parte map), AT-02 (robots dell'host istituzionale), OPS-05 (date fisse in map.py).
- **File:** `visibilita_pa/products/at/map.py` (senza cambiare `access_outcome`), `visibilita_pa/core/clients.py`, `visibilita_pa/core/confirmation.py` (solo aggiunte), `tests/test_at_map.py`, `tests/test_clients.py`, `tests/test_confirmation.py`.
- **Lavoro:**
  1. `active_block` legge le firme solo sulle risposte respinte.
  2. `residential_countercheck` usa `core.tunnel`; fuori finestra o senza slot mette il caso in coda.
  3. `fetch_robots` restituisce status, errore e content-type; 5xx e rete diventano `robots_unreachable`, senza però cambiare `indexability`.
  4. `clients.normalize` passa `traccia_sha256`; le risorse salvano `traccia_sha256` di pagina, robots e gradini della scala, più il testo del robots.txt.
  5. Nuovo comando `recheck`, con i risultati in un DB separato `lavoro/at-map/recheck-2026-12.sqlite` (cross-pvl non si tocca sul posto):
     - secondo passaggio a ≥ 60 min per robots, noindex e WAF;
     - regola dei 3 giorni per gli esiti di rete;
     - campi confirmation, ko_days, storia.
  6. Comando `ladder-recheck` dal server (bot, browser_ua, headless) sulle 1.106 datacenter_blocked e sulle 10 URL solo-browser; Chrome vero solo su un campione di al massimo 50 casi, col lock.
  7. `robots_home` dell'host istituzionale dell'ente nel recheck.
- **Rete:** server, dopo W1-0.
- **Verifica:**
  - `pytest tests/test_at_map.py tests/test_clients.py tests/test_confirmation.py`;
  - test nuovi: un 200 con l'header `x-iinfo` non dà blocco; robots 503 dà `robots_unreachable`; alle 12:00 `residential_countercheck` mette in coda;
  - `sqlite3 -readonly lavoro/at-map/recheck-2026-12.sqlite "select count(*) from rechecks where traccia_sha256=''"` deve dare 0.
- **Chiusura:**
  - secondo passaggio su ≥ 95% delle 13.407 sezioni vive;
  - tre passaggi in 3 giorni diversi sugli esiti di rete;
  - scala dal server registrata per il 100% delle 1.106 e delle 10;
  - un campione di 100 `traccia_sha256` si ritrova tutto in `archivio/blobs`;
  - nessun uso del tunnel fuori finestra nei log.

**W1-3 PVL-L1: classificazione e seconde misure del livello 1** (M; 1-2 giorni di rete)
- **Gap:** PVL-M1, PVL-01 (seconda misura), PVL-03 (TLS e Difesa dal server), PVL-17, OPS-07.
- **File:** `visibilita_pa/products/pvl/level1.py`, `visibilita_pa/products/pvl/dedup.py` (aggiungere `normalise_strict`, lasciando invariato `normalise`), `scripts/pvl_level1.sh`, `tests/test_pvl_level1.py`, `tests/test_pvl_dedup.py`.
- **Lavoro:**
  1. In `classify`: curl rc=3 e rc=1 diventano `invalid_url` (C2) con sottotipo; `normalise_strict` rifiuta spazi, virgole, backslash e schemi diversi da http/https.
  2. Riclassificazione offline del run di novembre in `lavoro/pvl-level1/2026-11-pvl/level1-reclass.csv`, metodo pvl-L1-0.4 (in metodo-pending).
  3. Nuovo run `2026-12-recheck` dal server:
     - i 24.155 URL con esito indipendente dall'origine, in un giorno diverso;
     - i 3.493 `tls_invalid` sui 60 host oggi `tls_ok`;
     - un campione Difesa di circa 50 URL;
     - circa 100 tool_error veri e le 421 discordanze OONI.
  4. Opzione di export `--confirm-with 2026-12-recheck`: lo stesso esito vale come conferma, un esito diverso è un cambiamento C4.
  5. `pvl_level1.sh RUN PREV`: `sample --seed sizing-2026-11-05` idempotente, poi measure, recheck, `export --previous`.
- **Rete:** server, dopo W1-0.
- **Verifica:** `pytest tests/test_pvl_level1.py tests/test_pvl_dedup.py`; `.venv/bin/python -m visibilita_pa.products.pvl.level1 status --run 2026-12-recheck`; un conteggio di `level1-reclass.csv` per esito.
- **Chiusura:**
  - `invalid_url` aumenta di circa 2.245 URL, i tool_error residui sono ≤ 120;
  - ≥ 95% dei 24.155 URL ha la seconda misura;
  - i 3.493 TLS sono rimisurati;
  - `pvl_level1.sh` in prova a secco passa `--previous`.

**W1-4 PVL-L0: esenzioni per CIG, A4, C7 e provenienza** (M)
- **Gap:** PVL-02 e PUBLIC-01 (parte dati), PVL-13, PVL-20, PUBLIC-06 (provenienza e parquet), OPS-06 (parte codice).
- **File:** `visibilita_pa/products/pvl/level0.py`, `visibilita_pa/products/pvl/exemptions.py` (`FAMILIES` invariato), `tools/pvl/a4_sample.py` (nuovo), `tests/test_pvl_level0.py`, `tests/test_pvl_exemptions.py`, `tests/test_pvl_a4.py` (nuovo).
- **Lavoro:**
  1. Tabella `cig_status.parquet` (cig, entity_id, family, status, hypothesis) in `esiti/pvl-exemptions/2026-12-02/`, senza toccare 2026-11-05.
  2. Esenzioni ricalcolate sul parquet pubblicabile 760adca4, oppure differenza dichiarata.
  3. `level0 --out lavoro/pvl-level0/<ciclo>/` (il file letto da make_real_data non si sovrascrive), con sha256 dei 31 CSV e di link_cig nel summary.
  4. Colonne di finestra C7 e decorrenza C9.
  5. A4: campione deterministico di ≥ 1 CIG per mese e per famiglia candidata (B4, B6, L5, L6), solo via API open data ANAC (mai la scheda dietro CAPTCHA), con sha256 delle risposte.
- **Rete:** solo per A4, dal server.
- **Verifica:** `pytest tests/test_pvl_*.py`; con duckdb `select status,count(*) from 'esiti/pvl-exemptions/2026-12-02/cig_status.parquet' group by 1`.
- **Chiusura:**
  - candidate = 114.304, system_defect = 76.064, C1-bis non decidibili = 115.059, esenti C1-bis = 474.081, cioè uguali al cubo;
  - campione A4 di ≥ 88 CIG con tasso di conferma;
  - summary con 32 sha256.

**W1-5 PVL-TYPO: link scritti male** (S)
- **Gap:** PVL-18, PVL-15 (etichetta 0.3 ed Esito), PVL-M1 (mappatura del tipo, il nome dipende da D4).
- **File:** `tools/legacy_govit.py`, `visibilita_pa/registry/legacy_govit.py`, `tests/test_legacy_govit.py`, `decisions/legacy-govit-2026-12-01.md` (sezione Esito).
- **Lavoro:** regola (a) estesa a tutti i domini, con DNS della variante e verifica «host vivo dell'ente» (usato in altri link ok oppure dichiarato in IPA); metodo legacy-govit-0.4 in metodo-pending; nuovo file `lavoro/pvl-govit/link-defects-2026-12-0X.csv`.
- **Rete:** server, solo DNS.
- **Verifica:** `pytest tests/test_legacy_govit.py`; conteggio delle righe `host_typo` nuove con la colonna di prova.
- **Chiusura:** ≤ 190 URL nuovi, tutti con la prova; etichetta del metodo uguale al registro; Esito con i numeri datati di run.json.

**W1-6 PVL-L23: corpo delle pagine, livello 2 deterministico e livello 3** (L, solo campione)
- **Gap:** PVL-07 (parte non vincolata), PVL-08.
- **File:** `visibilita_pa/products/pvl/level2.py` (nuovo), `visibilita_pa/products/pvl/level3.py` (nuovo), `tests/test_pvl_level2.py`, `tests/test_pvl_level3.py`, `tests/fixture/pvl_level2/` (tutti nuovi).
- **Lavoro:**
  1. Lettura del corpo con `checks.curl`, che archivia la traccia.
  2. Regole: CIG o oggetto nella pagina, PDF presenti, `redirect_to_home`.
  3. L3: robots.txt per host (importando `at/indexability`), meta robots e X-Robots-Tag dallo stesso corpo.
  4. Campione stratificato di ≤ 3.000 URL ok_reachable.
  5. Metodi pvl-L2-0.1 e pvl-L3-0.1 in metodo-pending.
- **Rete:** server, dopo W1-0.
- **Verifica:** `pytest tests/test_pvl_level2.py tests/test_pvl_level3.py`; report del campione.
- **Chiusura:** 200 casi verificati a mano con precisione e richiamo C5/C6 e intervallo di Wilson; indicatore L3 per tutti gli host del campione.

**W1-7 AT-CHROME: enti senza sito, semi, indicizzazione effettiva** (M; Chrome col lock)
- **Gap:** AT-15, AT-01 (semi), AT-07 (semi), AT-12 (misura a campione).
- **File:** `tools/at/seeds_from_beta.py`, `tools/at/missing_sites.py`, `tools/at/index_effective.py`, `tests/test_at_seeds.py` (tutti nuovi).
- **Lavoro:**
  1. `lavoro/at-discovery/seeds-2026-12.jsonl` dalla beta: 10.369 at_url e 20.218 url_l190, con le regole di METODO «Fonti degli URL».
  2. Per i 154 enti con L.190, sito dedotto dall'host L.190.
  3. Per i 602 senza URL, sedute brevi in Chrome (motori e LLM) per trovare un candidato, poi conferma su CF o nome riusando `confirm_sites` (importato, non modificato), con esito in `lavoro/at-map/missing-sites-2026-12.csv`.
  4. Campione di verifiche site: (Google e Bing/DDG) e ai_fetch su circa 100 sezioni datacenter_blocked e not_indexable, in 2 giorni diversi, in `lavoro/at-map/index-effective-2026-12.jsonl`. Mai risolvere CAPTCHA.
- **Rete:** Chrome + server.
- **Verifica:** `pytest tests/test_at_seeds.py`; conteggi dei file prodotti.
- **Chiusura:** 756 enti con stato (confermato / candidato / non trovato) e prova; semi con il 100% degli URL beta e L.190; campione di indicizzazione con due date.

**W1-8 FOIA-ESTR: regole d'estrazione** (M, offline)
- **Gap:** FOIA-03, FOIA-07, FOIA-M2, FOIA-M4, FOIA-01 (stato candidato ed etichette), FOIA-08 e FOIA-13 (parte regole).
- **File:** `visibilita_pa/products/foia/rules.py`, `tests/test_foia_rules.py`, `tests/fixture/foia/`.
- **Lavoro:**
  1. `find_access_link` esclude solo la radice senza query; node=26178 e node=68 come regola di conoscenza, da verificare su un campione.
  2. Solo contenuto principale (via header, nav, footer); ufficio e recapiti cercati nello stesso blocco; lista nera di etichette di menu; formule più ampie; soft-404.
  3. `outcome` usa `mentions_access`; `foia_office_missing_candidate` al posto di «omessa pubblicazione».
  4. Forme tedesche.
  5. `has_form` solo con link, con tipo semplice o generalizzato; registro cercato anche in «Altri contenuti».
  6. Fixture reali dai blob.
  7. Contratto con W1-9: le firme di `page_facts` e `outcome` restano uguali, si aggiungono solo chiavi (`subpage_links`, `contact_block`, `content_scope`).
- **Rete:** nessuna.
- **Verifica:** `pytest tests/test_foia_rules.py` con ≥ 30 test su HTML reale; report del replay di W1-9.
- **Chiusura:** sul replay dei 200 enti, i 20 `not_found` di trasparenza-pa.net trovano la pagina e i 14 conformi «da footer» non sono più conformi; FOIA-M4 coperto dalla fixture GVCC.

**W1-9 FOIA-PIPE: pipeline, replay, instradamento, open data (senza pubblicare)** (L)
- **Gap:** FOIA-M5, FOIA-14, FOIA-06 (codice), OPS-22 (FOIA), FOIA-M3, FOIA-M1, FOIA-02, FOIA-08 (scelta del file), FOIA-11, FOIA-12 (schema ed esportatore), FOIA-13 (download), FOIA-16 (flag), FOIA-18, FOIA-20, FOIA-04 (prova della CSV del portlet).
- **File:** `visibilita_pa/products/foia/crawl.py`, `visibilita_pa/products/foia/routing.py` (nuovo), `visibilita_pa/products/foia/export.py` (nuovo), `schemas/accesso_civico/1.0.schema.json` e `datapackage.json` (nuovi), `tests/test_foia_crawl.py`, `tests/test_foia_routing.py`, `tests/test_foia_export.py` (nuovi).
- **Lavoro:**
  1. Comando `replay --run` sui blob, tramite `core/evidence` di W1-12.
  2. `traccia_sha256`, errore e codice curl per ogni passo; registri e moduli archiviati con `store_blob`.
  3. Comando `universe` dal perimetro congelato (sha256 del run.json di partenza); `run --run-id` con un DB per giro e la data reale di misura (via `TODAY`); esito `foia_error`; ripresa del giro.
  4. Secondo livello semplice, generalizzato e documentale, con provenienza per campo.
  5. `at_start` da `recipes.at_url` validato, poi home_link, poi pvl_link (discovery.sqlite aperto in sola lettura).
  6. `fetch_file` controlla lo status; il file del registro scelto è il più recente.
  7. `routing.py`:
     - ufficio_tipo e catena dedicato > indicato > URP > PEC IPA;
     - ENT-R34 sulle PEC di `lavoro/ipa/sfe-2026-12-01/unita-organizzative-sfe.csv`;
     - enti autonomi senza fonte: `non_instradabile`.
  8. Esportatore che valida sullo schema, con mappa degli enum.
  9. Moduli in `moduli.csv`; flag `shared_page`; Last-Modified; `cambiamenti.csv` fra giri; formato `signals`.
  10. Poi si rifà il pilota: `run --run-id foia-pilot-2026-12b` sugli stessi 200 enti.
- **Rete:** server, solo pilota, dopo W1-0, W1-8 e W1-12.
- **Verifica:**
  - `pytest tests/test_foia_*.py`;
  - `crawl.py replay --run foia-pilot-2026-12` con le regole vecchie dà 200 esiti su 200 identici;
  - `export --run foia-pilot-2026-12b --validate` dà 0 errori;
  - `grep -n "date(2026" visibilita_pa/products/foia/crawl.py` non trova nulla.
- **Chiusura:** sul gold set (W1-10) il richiamo sull'«ufficio pubblicato» è misurato con intervallo, obiettivo ≥ 85%; ogni passo ha una traccia ritrovabile; il test a tabella dell'instradamento è verde.

**W1-10 FOIA-QUAL: gold set, dashboard, documento** (L; Chrome col lock)
- **Gap:** FOIA-05, FOIA-01 (FOIA-PILOT: togliere subito «omessa pubblicazione»), FOIA-17, FOIA-19 (FOIA-PILOT), FOIA-21, FOIA-M2 (documentazione).
- **File:** `visibilita_pa/dashboards/foia.py`, `docs/FOIA-PILOT.md`, `lavoro/foia/gold-2026-12.json`, `tests/test_foia_gold.py`, `tests/test_foia_dashboard.py` (nuovi).
- **Lavoro:**
  1. Gold set di ≥ 200 enti stratificati per piattaforma e categoria: etichetta per campo e per esito, provenienza del recapito (corpo o piè di pagina), sha256 dell'HTML; vista statica dai blob, vista resa in Chrome su al massimo 60 pagine.
  2. Script di precisione e richiamo per campo, con intervallo di Wilson.
  3. Dashboard a JSON caricati a pezzi, con filtri, imbuto di copertura e qualità per campo.
  4. In FOIA-PILOT: 143 diventa 115; stime con 10.215 enti e 2.013 partenze trasparenza-pa.net; diagnosi dell'errore 1 corretta; limite «non estrapolabile».
- **Rete:** Chrome, poche pagine.
- **Verifica:** `pytest tests/test_foia_gold.py tests/test_foia_dashboard.py`; `stat -c %s build/foia/index.html` ≤ 300 KB; screenshot a 390 px in chiaro e in scuro.
- **Chiusura:** gold ≥ 200 enti con verità conservata; report di qualità per campo; nessuna «omessa pubblicazione» in FOIA-PILOT.

**W1-11 RELEASE: export, schemi, immutabilità, tag** (M)
- **Gap:** PUBLIC-10, OPS-11, PUBLIC-09, PUBLIC-21, PUBLIC-20, PUBLIC-27, PUBLIC-22 (changes/), PUBLIC-08 (strumenti), AT-09 (schema at_map 0.4), PUBLIC-05 e PUBLIC-07 (colonne e regole), PUBLIC-M4 (codice), PUBLIC-15 (pulizia degli ingressi), OPS-23 (test in `lavoro/`), PUBLIC-19 (data/README).
- **File:** `tools/release/export_runs.py`, `scripts/publish_run.sh`, `schemas/{pvl_level0,pvl_level1,pvl_exemptions,residential_countercheck,at_map,run_manifest,indicepa_expand_extension}/`, `visibilita_pa/core/contracts.py`, `tools/indicepa_expand/export_extension.py`, `data/README.md`, `data/LATEST.json` (nuovo), `tests/test_release_export.py`, `tests/test_indicepa_extension.py`, `tests/test_contracts.py`.
- **Lavoro:**
  1. Manifest con `status: draft|closed`, `closed_at` e `published`; guardia contro la riscrittura di un run chiuso.
  2. Schemi `schemas/<name>/<ver>.schema.json`; `contracts.validate` in ogni export; run_manifest 0.2 con `release_assets`.
  3. Colonne:
     - pvl-level1: `url_state` da `home_check.final_state` (importato, non modificato), `tls_subtype`, `tls_incomplete_chain`, `violation_type`, `residential_verdict`, tabella `cig_url`;
     - at-map: `rules.rule_of`, changes, additions, office-map, esiti dell'imbuto, livello di confidenza.
  4. Exporter `changes/<run_id>.csv`; formati CSV + Parquet + NDJSON per le prove; alias `entity_id`, `site_id`.
  5. `export_extension` applica `rule_of` (per il futuro r1).
  6. Pulizia di email e PEC dagli ingressi congelati di indicepa-expand.
  7. `publish_run.sh` generico: tag, LATEST.json, `gh release` solo se c'è il token.
  8. Tag `run/2026-11-pilot` su d1942c0 e `run/indicepa-expand-extension-2026-11` su 487cbf7, con push come mxmap.it.
  9. Nota sulle riscritture in data/README.md.
- **Rete:** solo push.
- **Verifica:**
  - `pytest tests/test_release_export.py tests/test_indicepa_extension.py tests/test_contracts.py`, che non devono più creare `lavoro/pytest-*`;
  - da un commit pulito, `.venv/bin/python tools/release/export_runs.py --out lavoro/release/2026-12-dryrun`;
  - `git ls-remote --tags origin`.
- **Chiusura:** dryrun con `dirty:false` e 0 campi non dichiarati; il test della guardia fallisce su un run chiuso; 2 tag sul remoto.

**W1-12 EVIDENCE: indice delle prove** (S)
- **Gap:** PUBLIC-11, AT-08 (risoluzione dell'esistente), FOIA-14 (indice retroattivo).
- **File:** `visibilita_pa/core/evidence.py`, `tools/evidence/build_index.py`, `tests/test_evidence.py` (nuovi). `store_blob` non si tocca.
- **Lavoro:** indice sha256 del corpo → blob della traccia su `archivio/blobs` (89.244 blob), in `lavoro/evidence/body-index.sqlite`, incrementale per mtime; funzione `find_trace(body_sha)`.
- **Rete:** nessuna.
- **Verifica:** `pytest tests/test_evidence.py`; `.venv/bin/python tools/evidence/build_index.py --stats`.
- **Chiusura:**
  - il 100% dei blob è indicizzato;
  - `find_trace('88fdea8f…')` restituisce ec024cd6…, il robots di trasparenza-pa.net prima del 29/11;
  - è riportata la quota di `page_sha256` e `robots_sha256` di run.json che si ritrovano.

**W1-13 NORME-DUMMY: tabella delle norme e dummy pulito** (S)
- **Gap:** PVL-11, PUBLIC-13, PUBLIC-M2, PUBLIC-17 (dummy «1.2.1»).
- **File:** `visibilita_pa/core/norms.py` (nuovo), `tools/make_dummy_data.py`, `tests/test_norms.py` (nuovo), `build/dummy/run.json`.
- **Lavoro:**
  1. Una norma per `violation_type`, con livello [V]/[I]/[R], derivata da normativa/PVL.md:
     - C1-bis: art. 27 c.1-2 e artt. 84-85, con la del. 529 come precedente;
     - C1: art. 85 c.4, art. 50 c.8-9, del. 264 All. 1;
     - C5: art. 85 c.4 [I].
  2. Nel dummy le piattaforme diventano «Piattaforma A/B…».
  3. Versione del metodo letta dal registro.
  4. Rigenerare `build/site` dummy con il `build.py` attuale solo quando (b) conferma di non ricostruirlo.
- **Rete:** nessuna.
- **Verifica:** `pytest tests/test_norms.py`; `grep -cE "Halley|Spaggiari|trasparenza-pa\.net" build/dummy/run.json` = 0; nessuna «529/2025» come norma di C5.
- **Chiusura:** ogni `violation_type` del dummy e del reale ha una norma con livello; sito dummy rigenerato.

**W1-14 OPS-TEST: invarianza, coerenza, versioni, CI** (M)
- **Gap:** OPS-13, PUBLIC-23 (strumento), OPS-12 e PUBLIC-17 (registro delle versioni), OPS-23.
- **File:** `tests/fixture/invariance/`, `tests/test_invariance.py`, `tools/check_coherence.py`, `tests/test_coherence.py`, `visibilita_pa/core/versions.py`, `tests/test_versions.py`, `.github/workflows/tests.yml` (tutti nuovi).
- **Lavoro:**
  1. Campioni reali anonimizzati con esito atteso congelato: 200 righe L1, 100 risorse at-map, 50 righe di controprova, i 180 del pilota dell'imbuto, un mini-ingresso di make_real_data (importato, non modificato).
  2. `check_coherence.py` confronta run.json, cubo e families, manifest, FINALIZATION, hub e pagine pubbliche, con le eccezioni dichiarate.
  3. `test_versions` confronta in entrambe le direzioni le costanti del codice e il registro di METODO; le differenze note sono `xfail` con elenco.
  4. CI con `playwright install chromium`.
- **Rete:** nessuna (la CI gira su GitHub).
- **Verifica:** `pytest tests/test_invariance.py tests/test_coherence.py tests/test_versions.py`; `.venv/bin/python tools/check_coherence.py --report`.
- **Chiusura:** invarianza verde sul codice attuale; il report elenca le discrepanze note (esenzioni e Monitor, 38.297, FINALIZATION…); CI verde sul push.

**W1-15 DOCS-RUNBOOK: documenti senza proprietario e runbook** (M)
- **Gap:** PUBLIC-19, OPS-20, AT-19 (README), FOIA-19 (README e ROADMAP), PUBLIC-16 e PVL-M3 (riquadro «superata»), PVL-20 (R2.2), OPS-05 (runbook e `cycle.sh`), OPS-03 (piano di capacità), OPS-18 (`fetch.py`), OPS-19 (script e ripristino, senza cron).
- **File:** `README.md`, `SPECIFICA.md`, `ROADMAP.md`, `PROBING-METHOD.md`, `docs/web/monitoraggio-2026-11-07.html`, `docs/RUNBOOK-MONTHLY.md` (nuovo), `scripts/cycle.sh` (nuovo), `tools/ipa/fetch.py` (nuovo, riusa `sources_it.scarica_ipa`), `scripts/backup.sh` (nuovo).
- **Lavoro:**
  - **README:** repo pubblico, struttura attuale, data/, pagine pubbliche, pipeline, FOIA sperimentale.
  - **SPECIFICA:** §1 repo unico; nota che §5.1 è superata dalla decisione sul perimetro.
  - **ROADMAP:** chiudere R0.1, R0.7 e R1.4; R2.2 C7 «non fatto»; prodotto FOIA con i criteri di chiusura.
  - **Runbook:** ordine del ciclo mensile, comandi, ingressi, durate, gate; notti necessarie (circa 2.800 URL per notte) per controprova, L5 e ripassi; procedura di ripristino.
- **Rete:** server solo per la prova di `fetch.py`.
- **Verifica:** `grep -n "privato\|nucleo/\|profili/" README.md` non trova nulla; `bash scripts/cycle.sh 2026-12 --dry-run` termina con 0 ed elenca le precondizioni mancanti.
- **Chiusura:** nessun ⛔ chiuso resta in ROADMAP; il riquadro «superata» è in pagina; il runbook copre tutti i passi del ciclo.

**W1-16 DOSSIER: schede di decisione e normativa** (S-M)
- **Gap:** PVL-14 (archiviare gli artt. 32 e 59, leggere l'83, dossier per il giurista), FOIA-15, AT-21 (elenco), PUBLIC-04, AT-12 e PVL-06, AT-20, AT-14 (preparazione), più le schede D1-D14.
- **File:** `decisions/*-2026-12-02.md` (nuovi, uno per domanda), `normativa/PVL.md`, `normativa/FOIA-ACCESSO-CIVICO.md`, `normativa/ESENZIONI-PVL.md`, `normativa/prove/`, `decisions/pvl-0.2.md`.
- **Rete:** server, per archiviare poche pagine di norme.
- **Chiusura:** ogni scheda ha domanda chiusa, opzioni, proposta e numeri datati di run.json; `normativa/prove` contiene gli artt. 32 e 59 con sha256.

---

### ONDATA 2: dopo (a) e (b)

**Condizioni di partenza:**
- (b) è chiuso: nessuna modifica non committata sui suoi file e chiusura dichiarata.
- Per W2-3: c'è l'export L0-L4 del giro completo di (a), `lavoro/at-discovery/<run>-measure-entities.json`.
- Per W2-7: esiste anche `countercheck-2026-11.finished`.

Partono per primi W2-0 e W2-6a. Poi W2-1, W2-2, W2-3, W2-4a e W2-8 in parallelo. Infine W2-5, W2-4b, W2-6b, W2-7 e W2-9.

**W2-0 MON-SPLIT: separare il Monitor senza cambiare l'uscita** (M, bloccante)
- **File:** `tools/make_real_data.py`, `visibilita_pa/monitor/{inputs,common,pvl,at,articles}.py` (nuovi), `visibilita_pa/dashboards/build.py` diviso in `dashboards/pages/{common,overview,pvl,at,articles}.py` (nuovi), `tests/test_real_data.py`.
- **Verifica:** sulla stessa copia congelata degli ingressi,
  - `diff <(jq -S 'del(.generated)' old.json) <(jq -S 'del(.generated)' new.json)` è vuoto;
  - `diff -r` di `build/site-real`, a meno dei timestamp, è vuoto.
- **Chiusura:** differenza zero; test verdi.

**W2-1 MON-PVL** (M)
- **Gap:** PVL-01, PUBLIC-14, PVL-16, PVL-M2, OPS-M1 (inferenza da campioni dello stesso tipo), PVL-M1 (consumo), PVL-03 (etichetta TLS), PVL-02 e PUBLIC-01 (divisione per stato, flag `--c1-count all|candidate` con default all fino a D2), PVL-10 e PUBLIC-M1, PVL-11 (`core/norms`), PVL-18 (consumo), PVL-19.
- **File:** `visibilita_pa/monitor/pvl.py`, `visibilita_pa/dashboards/pages/pvl.py`, `visibilita_pa/products/pvl/home_check.py`, `tests/test_home_check.py`, `tests/test_monitor_pvl.py` (nuovo).
- **Verifica:** `pytest tests/test_home_check.py tests/test_monitor_pvl.py tests/test_real_data.py` (incluso `test_pvl_totals_agree`); `jq '.violations' build/real/run.json`.
- **Chiusura:**
  - gli esiti HTTP stanno in C2/C3 measured o confirmed;
  - `ko_pending` contiene solo esiti di accesso non provati da casa (circa 6.450 URL);
  - 0 URL `not_reproduced` con esito finale KO contati «ok»;
  - i 1.534 KO di accesso anche da casa sono confirmed;
  - i 255 URL inferiti da campioni WAF escono dai confermati;
  - 2.981 CIG con tipo «malformato»;
  - un file di CIG per ente in `build/site-real/enti/<cf>-cig.json`;
  - sezione PVL nella pagina Piattaforme.

**W2-2 MON-AT** (M-L)
- **Gap:** AT-M2, AT-03 (confidenza), AT-M3 (classificazione), AT-18 e AT-04 (riclassificazione), AT-07 (paths_agree), AT-14 (at_missing come dato), AT-M4, AT-17 (scheda), AT-11 (contenuti della scheda), AT-12 (colonne IA ed esiti di indicizzazione), AT-02 (residuo).
- **File:** `visibilita_pa/monitor/at.py`, `visibilita_pa/dashboards/pages/at.py`, `tools/at/additions.py`, `visibilita_pa/products/at/indexability.py`, `visibilita_pa/core/confidence.py`, `tests/test_monitor_at.py` (nuovo), `tests/test_confidence.py`.
- **Verifica:** `pytest tests/test_monitor_at.py tests/test_confidence.py`; test sui 10 enti di controllo del pilota con lo stesso URL.
- **Chiusura:**
  - enti AT confirmed > 733, derivati da confirmation e ko_days;
  - at_missing ha un conteggio, non null;
  - circa 2.754 enti con sezioni candidate visibili;
  - 0 cambiamenti «non misurato →» per enti già misurati;
  - ruolo primary e via home_link sostituiti nella stessa risorsa;
  - paths_agree calcolato per gli enti con ≥ 2 vie.

**W2-3 AT-CHAIN: dalla discovery al Monitor** (XL, rete)
- **Gap:** AT-01, AT-02, AT-07 (l190 nell'export), AT-M1 (discovery passa a `core.tunnel`), AT-14 (ricontrollo a 3 giorni), AT-15 (siti di W1-7 nei target), AT-17 (link_kind diventa difformità), OPS-22 (entità congelate), OPS-12 (riga at-discovery-0.2), OPS-M3 (proposta per il watchdog in decisions).
- **File:** `visibilita_pa/products/at/discovery.py`, `tests/test_at_discovery.py`, `tests/fixture/discovery/`, `scripts/at_discovery_{run,l5}.sh`, `scripts/residential_night_stop.sh`, `decisions/at-discovery-funnel-2026-12-01.md`, `docs/AT-DISCOVERY-FUNNEL.md`. `map.py` si esegue, non si modifica.
- **Passi:**
  1. `discovery export` con `l190_url` e i semi.
  2. `.venv/bin/python -m visibilita_pa.products.at.map build --run at-home-2026-12 --entities lavoro/at-discovery/<run>-measure-entities.json --ladder --parallel 4`.
  3. `map.py recheck`, a ≥ 60 min e su 3 giorni.
  4. `tools/at/additions.py --run at-home-2026-12 --label home-2026-12`.
  5. `tools/make_real_data.py`.
  6. `dashboards.build --data build/real/run.json --out build/site-real`.
  7. L5 notturno dopo il `.finished` della controprova.
- **Rete:** server + notte.
- **Chiusura:**
  - `at_not_measured` resta solo per gli enti senza sito, home irraggiungibile dopo L5 e 3 giorni, o introvabili;
  - `at_discovery` è popolato per livello;
  - `section_not_linked_from_home` resta solo per chi non ha una sezione primaria;
  - coda L5 completata.

**W2-4a AT-VALID: rivalidare la mappa da PVL** (L)
- **Gap:** AT-05.
- **File:** `visibilita_pa/products/at/rules.py`, `tests/test_at_rules.py`, `tools/at/revalidate.py` (nuovo), `tests/test_at_revalidate.py` (nuovo).
- **Lavoro:**
  1. `validate_landing` e `owner_evidence` di (a), importati, sui corpi ritrovati con W1-12; riscaricare dal server solo quelli che mancano.
  2. In `rules.py`: `google.com/url` e host AT di enti terzi.
  3. Kind: at_section, at_subsection o documento.
  4. Campione stratificato verificato a mano.
- **Chiusura:** tasso di falsi positivi dichiarato con intervallo; 0 risorse google.com/url e 0 PDF, XML o ZIP contati come sezione.

**W2-4b AT-SUB: sottosezioni e piattaforme** (L, dopo il build di W2-3)
- **Gap:** AT-13.
- **File:** `visibilita_pa/products/at/map.py`, `visibilita_pa/core/platforms.py`, `schemas/at_map/0.5`, `tests/test_at_map.py`.
- **Chiusura:** «Bandi di gara e contratti» misurata per ≥ 90% degli enti con sezione primaria; doc_host e piattaforme tipizzati; sources_disagree calcolato su un campione.

**W2-5 UI-PUBLIC: builder pubblico e pagine** (M)
- **Gap:** PUBLIC-12, PUBLIC-22 (testi), PUBLIC-24 (link), PUBLIC-28 (flag per il meta robots), AT-11 (vista interna Mappa AT), PVL-09 e PUBLIC-06 (sezione «Come riprodurre» delle esenzioni), PUBLIC-M2 (ricostruzione del dummy).
- **File:** `visibilita_pa/dashboards/build.py`, `visibilita_pa/dashboards/pages/{common,overview,articles}.py`, `visibilita_pa/dashboards/exemptions.py`, `tests/test_build_public.py` (nuovo).
- **Verifica:** il test confronta le card con la somma dei livelli dichiarati; `grep -c "PEC preparate\|approfondimento\|rup.html" build/site/*.html` = 0 in modalità pubblica.
- **Chiusura:** modalità `public` coerente col proprio testo; exemptions.html cita `data/runs/pvl-exemptions-2026-11` e il tag.

**W2-6 HUB-DOCS-2** (6a subito, 6b alla fine dell'ondata)
- **Gap:** unione di `docs/metodo-pending`, FOIA-01 (METODO §foia, per primo), OPS-16, OPS-M2, PUBLIC-18, PVL-15, AT-19 (residui), PUBLIC-23 (collegamento all'hub), PUBLIC-28 (.bak), PUBLIC-17 (rigenerazione automatica e method_version), PVL-04 (allarme da `health.json`), gate FOIA nell'hub.
- **File:** `tools/build_hub.py`, `METODO.md`, `STATE.md`, `docs/FINALIZATION-2026-11.md`, `docs/REVIEW-R1.4-2026-12.md`, `docs/metodo-pending/`, `tools/indicepa_expand/{build_public_page,build_dashboard}.py`.
- **Lavoro:** pagine pubbliche generate da un `git worktree` a HEAD pulito, con il commit del codice in pagina; registro dei job; un solo denominatore per la controprova (54.353).
- **Chiusura:** `check_coherence.py` esce con 0; `test_versions` senza xfail; l'hub mostra lo stato `done` di cross-pvl.

**W2-7 RUN-PUBLISH: run del Monitor e pubblicazione dei dataset** (L)
- **Gap:** PUBLIC-02, OPS-09, PVL-09, PUBLIC-05, PUBLIC-06, OPS-10, AT-09, PUBLIC-07, PUBLIC-10 e PUBLIC-M4 (`indicepa-expand-extension-2026-11r1`), PUBLIC-15, PVL-10 (export `cig_violations`).
- **File:** `tools/release/export_runs.py`, `visibilita_pa/monitor/provenance.py` (nuovo), `config/cycles/2026-11.json` (nuovo), `data/`, `scripts/publish_run.sh`, `tools/indicepa_expand/export_extension.py`.
- **Lavoro:**
  1. Blocco `provenance` in run.json: commit, dirty, argomenti, e per ogni ingresso sha256, byte e mtime.
  2. Ingressi congelati in `lavoro/release/2026-11/inputs/`, con un estratto `cig_url` al posto di link_cig.
  3. Run `monitor-2026-11`.
  4. Nuovo export dei 6 dataset da un commit pulito.
  5. Pubblicazione in `data/runs`, tag e LATEST.json. I file ≤ 95 MB vanno in git, quindi il token non blocca.
- **Verifica:** da un clone pulito con DATA uguale agli ingressi congelati, `make_real_data --config config/cycles/2026-11.json` dà un run.json identico salvo `generated`; `git ls-remote --tags origin`.
- **Chiusura:** 7 run e il Monitor pubblicati e taggati; 0 manifest sporchi; LATEST.json per prodotto.

**W2-8 FOIA-FUNNEL** (L, rete e notte)
- **Gap:** FOIA-09, FOIA-04, FOIA-10, FOIA-M4 (test sulle sezioni tedesche trovate da (a)), FOIA-02 (ricette pronte).
- **File:** `visibilita_pa/products/foia/*`, `visibilita_pa/dashboards/foia.py`, `tests/test_foia_*.py`, `docs/FOIA-PILOT.md`.
- **Lavoro:** riuso dei livelli L2-L4 di discovery; L5 con uno slot di `core.tunnel` dopo L5 AT; lettura oltre il TLS non valido come avviso; ricette per la pagina d'accesso.
- **Chiusura:** `foia_not_found` solo dopo L0-L4 (L5 di notte), tracciato per tentativo; un campione di 30 enti su trasparenza-valutazione-merito.it rivisto senza falsi `office_missing`.

**W2-9 CICLO-R6: preparazione del ciclo** (L, senza rete)
- **Gap:** OPS-17 (casi e metriche), AT-10 (codice di `at_run.sh`, diff per risorsa ed ente, tasso di correzione), PUBLIC-22 (strumento delle serie).
- **File:** `visibilita_pa/campaigns/cases.py`, `scripts/at_run.sh`, `tools/series/build_series.py`, `tests/test_cases.py` (tutti nuovi).
- **Chiusura:** casi calcolati sui dati di novembre; `at_run.sh 2026-12 --dry-run` idempotente con flock e `.finished`; nessuna riga cron aggiunta.

---

### ONDATA 3: dopo le decisioni di Fabio

| Pacchetto | Decisioni | Gap | Contenuto | Chiusura |
|---|---|---|---|---|
| **W3-1 PVL-DIC** | D8 | PVL-05, PVL-12, OPS-06, OPS-07, PVL-08 (pieno), PUBLIC-22 (serie) | Mirror ANAC e link_cig aggiornati in analisi-spesa-ict; L0 di dicembre; L1 su tutti i 790.235 URL (circa 2 giorni, asmecomm 43 h); `export --previous 2026-11-pvl`; controprova dei nuovi KO; changes/ e series/ | stability piena; 0 `link_not_sampled`; run 2026-12 pubblicati |
| **W3-2 AT-CICLO** | D8 | AT-10, OPS-08, OPS-M3 | `at_run.sh` lanciato a mano; replay delle ricette; righe del watchdog per imbuto e L5 | diff di dicembre per risorsa ed ente; tasso di correzione |
| **W3-3 FOIA-GIRO** | D8, D12 | FOIA-06, FOIA-12, PUBLIC-25, FOIA-18 | Giro completo, circa 7 h più il residuo; open data schema 1.0 nella sede scelta; export per ACO | copertura dichiarata; precisione della «violazione» ≥ 95% sul gold prima di pubblicare |
| **W3-4 MONITOR-PUBBLICO** | D1, D9, D10 | AT-11, PUBLIC-03, PUBLIC-04, PUBLIC-26, PUBLIC-28 | `PUBLIC_LINKS` dal dummy al run pubblicato; noindex tolto; verifica a 390 e 1440 px in chiaro e scuro (Chrome, poche pagine) | `check_coherence` a 0; ok di Fabio |
| **W3-5 REGOLE** | D2-D7, D11-D13 | PVL-02, PUBLIC-01, PVL-06, AT-12, AT-20, AT-14, AT-21, AT-16, PVL-14, PVL-07 (C5 statica e giro L2), FOIA-15, FOIA-16, PUBLIC-16, PUBLIC-24 | Applicare le regole decise in Monitor, METODO e test | numeri ricalcolati, riga di registro |
| **W3-6 OPS-FABIO** | D14 | PUBLIC-08, OPS-19, OPS-24, OPS-25, OPS-21, AT-04 (seconda origine) | Token per le release; cron di backup su `secondario`; nuovo UA; tunnel vecchio; seconda origine | release con gli asset; backup verificato con sha256 |

**Percorso critico:**
1. La controprova chiude in 3-5 notti utili, 5-7 di calendario se il tunnel regge, più il requeue di W1-1. Finché non finisce, L5 dell'imbuto, la parte da casa di AT-04 e la pubblicazione dei dataset (W2-7) sono ferme.
2. L'export L0-L4 di (a), con W1-2 già chiuso, sblocca W2-3.
3. D1, D2, D8 e D9 sbloccano l'ondata 3.

---

## 4. Decisioni che servono da Fabio (domande chiuse, con proposta)

1. **D1, vista pubblica e confidenza** (PUBLIC-04, AT-03). Si approva confidence-0.1 con «solo confirmed» nei numeri pubblici, e measured come riga separata non sommata? Per l'AT, «confirmed» vale come seconda misura a ≥ 60 min per robots, noindex e WAF, e 3 giorni più casa per rete e IP, cioè METODO 1.2.0/1.3.0 al posto dei «≥ 3 misure» di SPECIFICA §5.4? **Proposta: sì a entrambe.**
2. **D2, C1-bis e C1 nei totali** (PVL-02, PUBLIC-01). Nel totale «CIG con violazione» entrano solo le `candidate_non_compliance` (114.304 sull'universo); esenti, non decidibili e difetto di sistema restano righe informative? **Proposta: sì, fino alla validazione R2.5.**
3. **D3, accesso parziale** (PVL-06, AT-12). Oggi l'AT conta 733 enti come violazione dell'art. 9 e la PVL esclude 90.793 CIG. A) In entrambi una classe «accesso parziale (solo datacenter)», violazione [I] contata a parte, solo dopo la scala di client e 2 notti da casa. B) In entrambi un indicatore, non una violazione. **Proposta: A**, coerente con la decisione del 6/11.
4. **D4, link malformati** (PVL-M1). Un quarto tipo esplicito `invalid_link_malformed` (C2), accanto a host_typo, legacy_govit e internal_host, per circa 2.250 URL e 2.981 CIG? **Proposta: sì.**
5. **D5, livello 2** (PVL-07). Si approvano la regola «C5 statica» (63.885 CIG con il link alla dashboard ANAC = link generico, C5 [I]) e il passaggio LLM sul residuo, con campione umano e tasso d'errore dichiarato? **Proposta: sì.**
6. **D6, ricerca interna AT** (AT-20). È ammessa come invio di un modulo di ricerca (GET, senza login né CAPTCHA), con una query per ente e un CIG reale, solo su pagine accettate? L'alternativa è togliere il secondo accesso da SPECIFICA §5.3. **Proposta: ammessa.**
7. **D7, «AT non trovata dalla home»** (AT-14). Dopo L0-L5 e il ricontrollo a 3 giorni resta un dato e non una violazione, con decisione sui conteggi a fine giro? **Proposta: sì.**
8. **D8, giri e cron.** Si dà il via, lanciati a mano, a:
   - il giro PVL di dicembre su tutti i 790.235 URL, con aggiornamento del mirror ANAC in analisi-spesa-ict;
   - il run AT di dicembre;
   - il giro FOIA completo dopo le correzioni del pilota;
   - le righe del watchdog esistente per imbuto L0-L4 e L5, solo dopo la controprova.

   Il /goal vale già come questo via? **Proposta: sì ai tre giri lanciati a mano; per il cron, solo le righe del watchdog, nessun orario nuovo.**
9. **D9, Monitor pubblico** (PUBLIC-03, PUBLIC-28). Si dà l'ok a pubblicarlo su /public dai run pubblicati, a fine ondata 2, col nome «Transparency Monitor» e togliendo il noindex dalle pagine pubbliche, con dominio provvisorio fino a nuova decisione? **Proposta: sì.**
10. **D10, pagine accessorie.**
    - (i) Ritirare dall'indice pubblico la sintesi del 7/11 quando esce il Monitor? Oggi ha il riquadro «superata».
    - (ii) PVL L1 e Mappa AT come sezioni del Monitor invece che dashboard separate?
    - (iii) Approvazione articolo per articolo, con un link a ogni misura?

    **Proposta: sì a tutte e tre.**
11. **D11, esenzioni pvl-0.2** (PVL-14). Si approvano l'ordine delle domande D1-D9 e l'invio del dossier al giurista, con B1 e B2 «esenti [I]» nel frattempo? **Proposta: sì.**
12. **D12, accesso civico** (FOIA-15, FOIA-16, FOIA-12). **Proposta: sì a tutti i punti.**
    - (i) Il potere sostitutivo mancante è un elemento mancante, non una violazione.
    - (ii) Nessuna colonna `*_nome` di persone nell'open data.
    - (iii) Per «recapiti» bastano PEC o email; il telefono si registra ma non è richiesto.
    - (iv) Enti dell'art. 2-bis inclusi come strato a parte.
    - (v) Per gli istituti MiC che rinviano al ministero, l'omissione va al titolare della pagina.
    - (vi) Open data in `data/runs/foia-<mese>` di transparency-monitor, con un link da analisi-spesa-ict, pubblicato solo con precisione della «violazione» ≥ 95% sul gold set.
13. **D13, perimetro e aggregazione.**
    - (i) Entrano nel perimetro AT i 409 enti confermati in controllo pubblico, con etichetta indicepa-expand?
    - (ii) Le 49 risorse di uffici su altri domini (24 enti) contano per il verdetto del padre quando l'ufficio non è autonomo?

    **Proposta: sì a entrambe.**
14. **D14, operatività.**
    - (i) Un token GitHub fine-grained con contents:write per le release di mxmap-it/transparency-monitor. Non blocca: i file stanno sotto 95 MB.
    - (ii) Backup notturno di `lavoro/` (sqlite `.backup` più prove) su `secondario`, con 14 giorni di conservazione; contiene l'IP di casa.
    - (iii) Nuovo UA `transparency-monitor/1.3 (+https://github.com/mxmap-it/transparency-monitor)`.
    - (iv) Togliere il task `tunnel.ps1` dal vecchio PC, se la verifica del 2/12 lo trova ancora attivo.
    - (v) Niente VPNGate; Tor solo per diagnosi.
    - (vi) Una nota nel README del repo archivio sulla versione 0.1 di indicepa-expand-extension (serve togliere temporaneamente l'archiviazione).

    **Proposta: sì a tutti i punti.**
---

## 5. Correzioni del critico di completezza (vincolanti per l'esecuzione)

Ho trovato 30 correzioni, divise in quattro gruppi. Le più urgenti sono le prime quattro del gruppo A: due gate mancanti, una regola di Fabio del 1/12 contraddetta e il tunnel che può superare le 3 connessioni. I percorsi sono relativi a `/home/mxmap.it/visibilita-pa`, salvo dove sono assoluti.

**A. Vincoli e gate violati o mancanti**

- **Giro AT completo senza il via di Fabio.** La riga AT-01 e il pacchetto W2-3 hanno gate «no», ma `map.py build` su circa 23.800 enti è il giro completo. AGENTS.md (Operatività), ROADMAP-AT A7 ⛔ e `decisions/at-discovery-funnel-2026-12-01.md` («Da decidere: il giro completo») chiedono il suo via. Anche il run `full-2026-12` di (a) è partito il 1/12 alle 22:11 senza via: STATE lo segna ⛔ e il PID 2665789 è vivo.
  - D8 deve chiedere a Fabio, con domande separate: ratifica o stop di `full-2026-12` e delle notti L5; il build di W2-3; il recheck di W1-2 (13.407 sezioni per 3 giorni), dichiarato come conferma e non come giro.
- **PVL-01, W1-3 e W2-1 contraddicono la decisione del 1/12.** Il piano rende «confirmed» i 24.155 URL HTTP «indipendenti dall'origine» con un secondo passaggio dal server. Fabio ha deciso «confermato solo dopo la controprova da casa, ovunque»: REVIEW §7.1 ammette una sola eccezione scritta, il TLS. Due strade:
  - mettere questi URL nella controprova (fonte `pvl-level1-http`, campione di 2 URL per host già approvato);
  - oppure una nuova domanda a Fabio.

  Finché non decide restano «candidato». La chiusura di W2-1 va corretta di conseguenza.
- **Il tunnel può superare le 3 connessioni.** L5 di (a) conta solo i processi `TUNNEL_JOBS` con `pgrep` sullo stesso utente (`visibilita_pa/products/at/discovery.py:1603`). Non vede i nuovi lavori via casa:
  - AT-04 da casa (W1-1 passo 9);
  - la coda residenziale di `map recheck` (W1-2);
  - `blacklist_check` da casa (W1-0).

  Servono tre cose:
  - tutti i lavori via casa girano come mxmap.it, con nomi che rientrano nei pattern, oppure (a) aggiunge subito `core.tunnel.slots_in_use()` al suo conteggio (va nel messaggio di coordinamento);
  - AT-04 da casa, `blacklist_check` e L5 FOIA entrano nella tabella di priorità di W1-0;
  - il percorso critico diventa un calendario delle notti con tutta la domanda: controprova, cross-pvl-residential, 1.061 rc97, coda L5, AT-04 per 2 notti, L5 FOIA.
- **Lavori via casa di massa senza approvazione.** `/opt/residenziale/LEGGIMI.md` dice «decine di richieste, mai migliaia; linea di 30 Mbit, IP personale». L'approvazione del 24/11 copre solo la controprova. AT-04 per 2 notti sulle 1.106 sezioni, L5 FOIA (W2-8) e la coda residenziale di W1-2 vanno in D8 o D14, con la stima per notte.
- **Chrome condiviso** (`/opt/browser-condiviso/LEGGIMI.md`):
  - la porta CDP 9223 è aperta solo agli utenti ubuntu e browser, quindi un job lanciato come mxmap.it non può usarla;
  - Google esce dal tunnel di casa via PAC, quindi le ricerche `site:` e le ricerche di W1-7 sono traffico via casa (finestra notturna e slot);
  - circa 1.110 enti per motori più LLM è crawling massivo.

  W1-7 deve partire dai candidati offline: host dei link PVL del CF in `link_cig`, dominio della PEC IPA, AUSA, MIM, host L.190. Il Chrome serve solo per il residuo, in sedute brevi come ubuntu, con un tetto giornaliero.
- **Lavori lunghi senza watchdog.** W1-2 (3 giorni), W1-3, W1-6 e W1-9 non hanno watchdog. AGENTS.md lo richiede, e il piano vieta righe nuove senza ok. Le righe di `jobs_watchdog.sh` per questi lavori vanno in D8 prima che partano, oppure va scritta la procedura di ripresa a mano in STATE.
- **Albero di lavoro e indice git condivisi** da 16 pacchetti più (a) e (b).
  - `git add <file> && git commit` committa anche i file già aggiunti da altri pacchetti, perché l'indice è uno solo.
  - `jobs_watchdog` (ogni 30 min), `build_hub` (ogni ora), `at_discovery_run.sh` e L5 importano codice a metà modifica.

  Correzione: un `git worktree` per pacchetto e merge su main sotto `flock lavoro/locks/git.lock`, con `git commit -m … -- <file>`. Chi tocca moduli importati da lavori in corso attende il loro `.finished` oppure alza la versione.
- **`/tmp` vietato** (AGENTS.md):
  - la suite scrive già in `/tmp/pytest-of-mxmap.it` e `/tmp/pytest-of-ubuntu`: 8 file di test usano `tmp_path`;
  - la chiusura di OPS-23 e W1-11 («non creare più `lavoro/pytest-*`») spinge anche gli ultimi due test in `/tmp`.

  Il comando standard diventa `--basetemp=lavoro/.pytest/<pacchetto>`, uno per pacchetto: pytest cancella la `basetemp` all'avvio e due pacchetti in parallelo si cancellerebbero a vicenda. La chiusura chiede la pulizia, non l'uscita da `lavoro/`.
- **METODO e STATE rimandati.** `docs/metodo-pending/` rimanda METODO a W2-6, contro la regola «nello stesso commit» di SPECIFICA §0-bis e AGENTS.md. Anche STATE.md è vietato in ondata 1, mentre AGENTS.md lo vuole aggiornato a ogni passo chiuso.
  - Va chiesto a (b) di liberare METODO.md e STATE.md, con aggiunte in coda serializzate da `flock lavoro/locks/docs.lock`.
  - Se non si può, la deroga va chiesta a Fabio, e nessuna uscita con versioni non registrate entra in `run.json` o nei feed.
  - Il nome è comunque italiano: va rinominato `docs/method-pending/`.
- **Nomi tecnici in italiano** (AGENTS.md): `schemas/accesso_civico/`, `moduli.csv`, `cambiamenti.csv`, `ufficio_tipo`. Serve uno schema interno inglese (per esempio `schemas/civic_access/1.0`) e un export compatibile con ACO, le cui chiavi italiane si dichiarano come eccezione di contratto esterno.
- **Cambio di User-Agent (D14 iii) solo a inizio ciclo (W3).** Le passate di conferma di W1-2 e W1-3 devono usare lo stesso client della prima misura, perché i WAF filtrano anche per UA.
- **Query «in sola lettura» come ubuntu sui DB in WAL** (`discovery.sqlite`, nuovo DB di recheck). Possono ricreare `-shm`/`-wal` con permessi sbagliati: è l'incidente «readonly database» registrato in STATE. Le verifiche vanno fatte come mxmap.it.

**B. Promesse pubbliche e fonti non lette**

- **Il contratto FOIA pubblico è diverso dal piano.** Le fonti sono `/home/mxmap.it/analisi-spesa-ict/sito/content/progetto/opendata-accesso-civico.md` (spec 0.1, #87) e `/home/ubuntu/accessociviconline/docs/spec/06-mappatura-enti.md`.
  1. La spec pubblica dice che il potere sostitutivo mancante è una «violazione»: è l'opposto della proposta D12(i).
  2. Lo schema 1.0 ha i campi `rpct_nome` e `potere_sostitutivo_nome`, contro D12(ii).
  3. La collocazione è già decisa (DECISIONI di analisi-spesa-ict, 1/12). L'URL `https://analisi-spesa-ict.mxmap.it/dati/accesso-civico/` con `ultimo/enti.json`, `moduli/<sha256>`, `giri/` e `cambiamenti.csv` è letto da ACO (ENT-R51). FOIA-12 e PUBLIC-25 non sono «da decidere», e D12(vi) va riscritta come proposta di cambio con l'aggiornamento delle due spec (altri repo, con ok).
  4. ACO vuole una `confidenza` numerica 0-1 per campo, con soglia 0,7 (ENT-R52), ricavata dal gold set.
  5. La spec promette l'estrazione con LLM sul residuo (§5.2), ma nessun pacchetto la fa. Serve un W1-8b (modello e prompt registrati, solo pagine salvate, PROBING P6) oppure il cambio della spec.
  6. W1-9 deve rispettare i limiti di ENT-R12: al massimo 30 pagine, 10 documenti e 20 MB per ente; stop di 7 giorni per host su 403, 429 o CAPTCHA.
  7. La dashboard deve avere i filtri per regione e categoria (ENT-R43).
  8. Il richiamo ≥ 85% e il ≥ 90% dei campi devono essere criteri di chiusura di W3-3, non solo obiettivi.
- **Decisione del 11/11 non letta** (`decisions/perimetro-2026-11-11.md`).
  - Il punto 2 ha già approvato l'estensione ai 779 enti in controllo pubblico. AT-16 e D13(i) non vanno chiesti: i 409 confermati entrano nell'universo AT e PVL e nei target di (a) o di W2-3.
  - Il punto 5 ha già approvato la ricerca dei siti con LLM e motori, ma vuole «report, rendiconto e dashboard propri» in indicepa-expand («site discovery») e i livelli candidato → misurato → confermato. Vanno nella chiusura di W1-7.
  - Il perimetro di W1-7 è 1.110 enti `no_home_url` di (a) (879 non misurati più 231 misurati senza home), non 756.
- **Issue non lette.**
  - mxmap-it/transparency-monitor #1: validare R45 e R46 (sottosezioni «Bandi di gara e contratti» bloccate, ice.patisweb.it Seeweb 428, unito e unifi 403, Radware su regione.marche). Va nel campione di `ladder-recheck` di W1-2 o in W2-4b, con esito riportato in analisi-spesa-ict.
  - #3: analisi-spesa-ict importa dal clone vivo `core.robots`, `core.platforms.riconosci`, `core.probes.extended.riconosci_blocco` e `locate.link_at` (`tools/acquisizione/piattaforme_cig.py`, `tools/archivia.py`, `tools/accesso_civico/rpct_destinatari.py`). Vanno tra le API da non cambiare: W2-4b modifica `core/platforms.py`.
  - analisi-spesa-ict #85 (3 prove in ≥ 7 giorni, 2 origini) va allineata con la regola dei 3 giorni di AT-14, oppure la differenza va dichiarata.
- **Elenco delle API protette incompleto.** Mancano:
  - `registry.legacy_govit.internal_host`, importata da `rules.py` di (b) alla riga 106; W1-5 la modifica;
  - `export_extension`, importata da `build_public_page.py` di (b) e rigenerata ogni ora su `/public/indicepa-expand`; W1-11 la modifica e romperebbe la riproduzione «byte per byte»;
  - `foia.rules` e `crawl.DB`/`WORK`, lette ogni ora da `dashboards/foia.py`;
  - `core.clients`, usata dalla controprova in corso: W1-2 non cambia scala e classificazione prima del `.finished`;
  - `dashboards.build.inline`/`md_min`, usate da `build_hub`: W2-0 deve mantenerle.
- **«Enti coinvolti» per classe di violazione.** SPECIFICA §2.5 e la pagina pubblica dummy li promettono; il Monitor vero mostra solo i «primi 20». L'elenco completo, scaricabile, va in W2-1 e W2-2.
- **Prove promesse e non pianificate.**
  - Lo screenshot di chiusura (PROBING-METHOD §4 e P8: WebP < 80 KB, due immagini per l'accesso parziale) manca in W1-1.
  - Il WARC di C6 (SPECIFICA) manca in W1-6.
  - Le prove FOIA [V] stanno in `lavoro/normativa/foia/`, fuori da git: W1-16 le sposta in `normativa/prove/foia/` con SHA256SUMS. La spec pubblica chiede di verificare il testo della del. 1310/2016 all. 1 prima di pubblicare.

**C. Numeri, pubblicazione e decisioni da correggere**

- **Numeri superati in §1.** Il pilota dell'imbuto alla 0.2 dà 154 trovati (L0 124) e coda L5 di 18, non 153 e 27.
- **D10(i) parte da un fatto falso.** La sintesi del 7/11 non ha il riquadro «superata»: 0 occorrenze in `docs/web/monitoraggio-2026-11-07.html`. Il riquadro è lavoro di W1-15.
- **D14(i) «il token non blocca» è falso.**
  - `data/README.md` e STATE dicono che i file grandi vanno come allegati di release.
  - `level1.csv.gz` è già 89,5 MB, e W1-11 aggiunge 5 colonne più la tabella `cig_url` (circa 3,5 milioni di righe): supererà il limite di 100 MB di GitHub.
  - D14(i) blocca quindi W2-7, oppure i file si dividono sotto i 50 MB e `data/README` si cambia con l'ok di Fabio.
  - Va detto esplicitamente di non usare `gh` dell'utente ubuntu: è il login personale di Fabio.
- **Tag e puntatore in W1-11.**
  - `run/2026-11-pilot` su d1942c0 punta al commit di pubblicazione; il manifest dice che il run ha girato con la 1.2.0 del 4/11 (circa 35f7e06). Va taggato il commit di esecuzione, o almeno un tag annotato che lo spieghi.
  - `data/LATEST` va mantenuto accanto al nuovo `LATEST.json`, perché è il puntatore pubblicato.
- **W2-7 «monitor-2026-11» mescola i mesi.** Unisce misure di novembre, rimisure di dicembre (W1-2, `2026-12-recheck`) e versioni nuove del metodo, contro SPECIFICA §1 (un run per giro, immutabile). I run di novembre vanno pubblicati come misurati, le rimisure con un `run_id` proprio (o `r1`), e il Monitor si nomina per data di taglio.
- **W1-4 incoerente.** La chiusura chiede numeri uguali al cubo, ma il passo 2 ammette il ricalcolo su 760adca4. Correzione: numeri uguali su d64078b3 e differenza dichiarata su 760adca4.
  - `cig_status.parquet` deve avere sia il CF grezzo sia l'`entity_id` aggregato (office-aggregation-0.4).
  - A4 va scritto con l'endpoint esatto: PIANO §RUP vieta l'API della scheda CIG e Superset; meglio il mirror locale.
- **D3 e D4 chiedono di nuovo cose già decise.**
  - «Accesso parziale = violazione con `access_scope`» è del 6/11 (PROBING-METHOD §1, ROADMAP R3.5). PVL-06 si applica senza gate, come classe [I] a parte. D3 resta solo per la «prova d'esito» di ANALISI A2 (la sezione non risulta indicizzata); il campione di 100 di W1-7 non basta per i 733 enti.
  - D4 è coperta dalla decisione del 1/12 «link scritto male = violazione tipizzata»: serve solo il nome del tipo.
- **W1-2 indipendente da D1.** Se le passate sulle 13.407 sezioni si fanno in 3 giorni UTC diversi, l'esito soddisfa sia METODO (≥ 60 min) sia SPECIFICA §5.4 (≥ 3 misure in giorni diversi), qualunque sia la risposta a D1.

**D. Dipendenze e criteri di chiusura**

- **Dipendenze non dichiarate.**
  - W1-13 legge la versione dal registro di W1-14 (`core/versions.py`) e le norme da W1-16 (`normativa/PVL.md`).
  - W1-7 importa `confirm_sites`, che W1-1 modifica.
  - Il passo 5 di W1-1 (sha256 dalla scala) dipende da `clients.normalize` di W1-2.
  - Il passo 4 di W2-3 (`additions`) aspetta la correzione AT-M2 di W2-2, ma il piano li mette in parallelo.
  - Con il Pacer condiviso, i job di rete di W1-2 e W1-3 rallentano (a), che ha un gruppo di 1.403 enti sullo stesso IP: vanno dopo il `.finished` L0-L4 di (a), oppure escludono gli host della sua coda.
- **Criteri di chiusura non misurabili.**
  - W1-6: manca una soglia di precisione per C5 e C6.
  - W1-15: «il runbook copre tutti i passi» diventa «ogni passo di `cycle.sh --dry-run` compare nel runbook».
  - W2-4b: il campione di `sources_disagree` non ha dimensione.
  - W1-9 e W1-10: 85% e 90% sono solo obiettivi.
- **Esclusioni da dichiarare.** Rendiconto ANAC per ciclo (SPECIFICA §6, R6.4), stato delle notifiche nella scheda ente e RUP vanno scritti come esclusi per la decisione «nessuna comunicazione», così il controllo di coerenza non li segnala come mancanti.