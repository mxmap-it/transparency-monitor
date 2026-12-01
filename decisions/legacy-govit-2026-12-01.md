# Domini .gov.it scaduti e host interni (decisione di Fabio, 1/12/2026)

## Decisione

Fabio ha approvato la pulizia dei vecchi domini `.gov.it` degli enti non centrali.

- **Lato IPA.** Un ente non centrale che dichiara in IPA un sito `.gov.it` che non risolve più ha il difetto
  `ipa_site_legacy_govit`.
  - Si cerca il sito che lo sostituisce (`<radice>.edu.it` per le scuole, poi `<radice>.it`) e lo si conferma
    sulla pagina stessa (codice fiscale, codice meccanografico o denominazione).
  - Se confermato, è il sito usato per la mappa AT: «sito dichiarato in IPA scaduto, sostituito da X».
  - Altrimenti: «sito non trovato».
  - **Mai una violazione, e non si segnala:** le correzioni dei siti IPA sbagliati le cura già Pietro.
- **Lato PVL.** Un link a un host `.gov.it` morto o a un host interno o di collaudo (`.int.`, `-val`,
  `redazione-`) è un difetto del link (`invalid_link_legacy_govit`, `invalid_link_internal_host`). Non è una sezione
  AT e non è una nuova categoria di violazione.
- **Comunicazioni sospese:** decisione dopo i risultati aggregati.

## Come si applica

- **Metodo e codice.** METODO.md, sezione «Domini .gov.it scaduti e host interni» (`legacy-govit-0.1`).
- **Elenchi** (in `lavoro/`, fuori dal repository pubblico):
  - `lavoro/ipa/legacy-govit-2026-12-01.csv`;
  - `lavoro/pvl-govit/link-defects-2026-12-01.csv` e `link-hosts-2026-12-01.csv`;
- **Numeri del 1/12.** Sono nei file `.json` accanto agli elenchi e in STATE.md.

## Seconda decisione (Fabio, 1/12/2026 sera, legacy-govit-0.2)

- **Un link PVL scritto male È una violazione**, con un tipo esplicito e mai un semplice «irraggiungibile»:
  - `invalid_link_internal_host`: host interno o di collaudo;
  - `invalid_link_host_typo`: refuso, cioè l'host non risolve e differisce solo per `www.` da un host vivo dello
    stesso ente, oppure è nell'elenco esplicito `visibilita_pa/registry/link_host_typos.csv`, rivisto a mano;
  - `invalid_link_legacy_govit`: `.gov.it` scaduto.

  Ogni tipo compare nelle statistiche, nella pagina delle violazioni, nelle schede degli enti, in `run.json` e
  negli export (`violation_type`), con livello `measured`. Regola precisa: METODO, `legacy-govit-0.2`.
- **Sostituti dei 118 siti IPA «non trovati»** da fonti ufficiali: per le scuole l'anagrafe MIM (`SITOWEBSCUOLA`),
  per gli altri enti l'`indirizzo_internet_sa` dei loro avvisi ANAC. Ogni sito si conferma sulla pagina.
- **Comunicazioni sospese:** decisione dopo i risultati aggregati. Le bozze PEC sono state cancellate e il comando
  `drafts` è disattivato.

### Esito (1/12)

**Link PVL al documento di gara, tutti i CF:**

| tipo | CIG |
|---|---:|
| host interno | 261 |
| refuso | 380 |
| `.gov.it` scaduto | 226 |

Nel perimetro del Monitor sono 7, 214 e 105 CIG. Quattro host che non risolvono restano link irraggiungibili non
tipizzati, perché la variante `www.` non è un host dell'ente: `www.inps.gov.it`, `www.lombardia.cultura.gov.it`,
`www.digifema.mit.gov.it`, `www.sabapimsv.cultura.gov.it`.

**Sostituti:** 13 su 118, tutti scuole dall'anagrafe MIM. Restano 105 «sito non trovato»:

- 61 scuole assenti dall'anagrafe o senza sito lì;
- 18 scuole con un sito MIM non confermato sulla pagina;
- 26 altri enti senza un `indirizzo_internet_sa` diverso dal dominio scaduto.
