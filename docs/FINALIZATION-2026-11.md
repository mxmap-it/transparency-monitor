# Chiusura del ciclo di novembre 2026: ritest, dataset, dashboard

Aggiornato il 24/11/2026. Piano per chiudere il ciclo di misure di novembre: che cosa si sta ritestando, quali dataset
sono pronti per il repo dati `transparency-monitor`, quali dashboard pubblicare e che cosa deve decidere Fabio.

## 1. Ritest dall'IP di casa (in corso, automatico)

Il tunnel residenziale è stabile dal 24/11 alle 17:26 UTC (PC nuovo). Il 24/11 sono stati corretti due difetti:

- **Falsi allarmi «tunnel perso».** Bastava una risposta lenta di google.com via tunnel per fermare la controprova
  per 30 minuti. Ora il controllo fa 3 prove su 2 siti, aspetta il tunnel fino a 20 minuti e poi riprova l'URL.
- **Fonte mancante.** Gli accessi negati del PVL livello 1 (WAF, 401/403/429, CAPTCHA, pagina vuota, errore
  dello strumento) non erano mai stati riprovati da casa. Sono 17.211 URL su 3.973 host, i blocchi del datacenter
  più probabili. Ora sono una terza fonte della controprova: `pvl-level1-access`.

| Fase | Che cosa | Dimensione | Quando |
|---|---|---|---|
| 1 | controprova `residential-countercheck-0.1` sulle 3 fonti (cross-pvl, PVL L1 KO confermati, PVL L1 accessi negati) | 55.500 URL, 11.356 host | in corso; circa 1,5–2 giorni, il limite sono i grandi host (web.spaggiari.eu 4.041 URL, esercito.difesa.it 3.497) con almeno 5 s tra le richieste |
| 2a | `cross-pvl-residential`: le coppie PVL→AT viste solo da casa entrano nella mappa AT | ~1.200+ coppie | parte da sola dopo la fase 1 |
| 2b | ripasso degli errori «anche da casa» di indicepa-expand del 18/11, quando il tunnel non veniva verificato | 1.811 siti + 90 controlli | parte da sola dopo la fase 1 (1 connessione) |

Il progetto non supera mai 3 connessioni sul tunnel (`/opt/residenziale/LEGGIMI.md`). Avanzamento sull'hub
(«Controprova residenziale» e lavori lunghi).

## 2. Dataset candidati al rilascio

Il formato è quello del repo dati (SPECIFICA §1): `runs/<run_id>/` immutabile, con `manifest.json` (sha256, metodo,
commit), schema versionato e licenza CC BY 4.0. Oggi nel repo c'è solo `2026-11-pilot`.

| Dataset (run_id proposto) | Contenuto | Numeri chiave | Stato | Che cosa manca |
|---|---|---|---|---|
| `pvl-level0-2026-11` | CIG senza avviso PVL (C1-bis) o senza link (C1), dal mirror ANAC | 3.734.844 CIG; C1-bis 649.925; C1 146.901; 303.165 troppo recenti | pronto | stati **proposti**: validazione giuridica R2.5 ⛔ |
| `pvl-exemptions-2026-11` | esenzioni E1-E15 per CIG (cubo + dimensioni) | 487.084 esenti; 114.304 non conformità candidate | pronto | come sopra (R2.5) |
| `pvl-level1-2026-11` | raggiungibilità dei link PVL dal server, conferma su 3 giorni, OONI | 597.420 URL; 56.315 KO confermati | pronto, senza colonna residenziale | colonna `residential_verdict` dopo la fase 1 |
| `at-map-2026-11` | sezioni «Amministrazione trasparente» trovate dai link PVL (cross-pvl) | 11.341 enti con sezione; 8.183 aggiunte dal cross-pvl | in chiusura | fase 2a; schema `at_map` 0.1 da allineare |
| `indicepa-expand-2026-11` | enti fuori IPA: perimetro esteso, controllo pubblico, siti | 6.933 enti; 779 in controllo pubblico (409 confermati); 1.237 siti misurati | in chiusura | fase 2b |
| `residential-countercheck-2026-11` | per ogni URL: esito dal server, esito da casa, verdetto | 55.500 URL | in corso | fase 1 |

## 3. Dashboard

| Dashboard | Oggi | Proposta |
|---|---|---|
| Transparency Monitor | pubblica, **dati finti** (revisione R1.4 ⛔ mai fatta) | rifarla con i dati veri dei run sopra, dopo la revisione con Fabio |
| indicepa-expand | pubblica | aggiornare a fine fase 2b |
| Esenzioni PVL | pubblica (stati proposti) | invariata |
| PVL livello 1 | interna | versione pubblica con la distinzione dei blocchi del datacenter (dopo la fase 1) |
| Controprova residenziale | interna | resta interna, oppure diventa una sezione della dashboard PVL L1 |
| Mappa AT | non esiste | nuova: enti con sezione AT, come è stata trovata, accessi (motori/AI/datacenter) |

## 4. Decisioni di Fabio

1. **Repo dati.** `transparency-monitor` resta privato o diventa pubblico? Quali dataset del §2 entrano nel primo
   rilascio?
2. **R2.5.** I dataset con stati giuridici proposti (livello 0, esenzioni) escono prima della validazione del
   giurista, come le dashboard del 18/11, oppure aspettano?
3. **Dashboard pubbliche.** Quali dashboard del §3 diventano pubbliche, e se il Transparency Monitor passa ai dati
   veri.
4. **Campione della controprova.** Si provano 2 URL per host e si estende a tutti gli URL dell'host solo se uno
   passa da casa. È una scelta dell'agente, da confermare.

## 5. Lavoro che si può fare subito, senza decisioni

- Uno script di export per ogni dataset, che scrive `runs/<run_id>/` più manifest in una cartella di prova, non
  nel repo dati.
- Dashboard interna della mappa AT.
- Colonna residenziale nella dashboard PVL L1, che si riempie man mano che la fase 1 avanza.
