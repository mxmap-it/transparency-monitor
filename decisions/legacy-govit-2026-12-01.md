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

- **Metodo e codice.** METODO.md, sezione «Domini .gov.it scaduti, link scritti male e host interni»
  (`legacy-govit-0.1` … `legacy-govit-0.4`).
- **Elenchi** (in `lavoro/`, fuori dal repository pubblico):
  - `lavoro/ipa/legacy-govit-2026-12-01.csv`;
  - `lavoro/pvl-govit/link-defects-<giorno>.csv` e `link-hosts-<giorno>.csv` (1/12, 2/12);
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

### Esito (numeri datati)

**Nel Monitor oggi.**
- **Fonte.** `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z, metodo legacy-govit-0.3,
  elenco `lavoro/pvl-govit/link-defects-2026-12-01.csv`.
- **CIG ed enti** (link ai documenti di gara, perimetro del Monitor, uffici aggregati al padre):

| tipo | CIG | enti |
|---|---:|---:|
| host interno | 2.227 | 70 |
| refuso dell'host | 356 | 15 |
| `.gov.it` scaduto | 214 | 34 |

- **Lato IPA** (nota di `run.json`): 254 enti dichiarano in IPA un sito .gov.it che non esiste più (149 con il sito
  nuovo trovato e confermato, 105 senza: «sito non trovato», mai una violazione).

**legacy-govit-0.4, elenco del 2/12** (W1-5).
- **Fonte.** `lavoro/pvl-govit/link-defects-2026-12-02.json`, DNS del server il 2026-12-01T23:38:45Z con la controprova
  di un resolver pubblico (1.1.1.1, 8.8.8.8).
- **Che cosa cambia.** I refusi «senza `www.`» valgono su ogni dominio: 384 URL nuovi su 184 host, 4.768 CIG di
  411 CF, ognuno con la prova (host scritto che non risolve per i due resolver, host corretto vivo, legame con
  l'ente).
- **Confronto** (link ai documenti di gara; «tutti i CF» = elenco intero, «perimetro» = stessa logica di
  `make_real_data`, a sola lettura):

| tipo | tutti i CF, 1/12 | tutti i CF, 2/12 | perimetro, 1/12 (= run.json) | perimetro, 2/12 |
|---|---:|---:|---:|---:|
| host interno | 2.433 | 2.433 | 2.227 | 2.227 |
| refuso dell'host | 380 | 5.148 | 356 | 4.404 |
| `.gov.it` scaduto | 225 | 223 | 214 | 213 |

- **Quando entra nel Monitor.** Con W2-1, che porta `make_real_data` sull'elenco del 2/12. Fino ad allora `run.json`
  resta sui numeri della prima tabella.
- **Non tipizzati.** Restano link irraggiungibili non tipizzati i `.gov.it` che non risolvono e la cui variante
  `www.` non è un host dell'ente: `www.digifema.mit.gov.it`, `www.lombardia.cultura.gov.it`,
  `www.sabapimsv.cultura.gov.it`. Restano fuori anche gli host con un errore DNS non definitivo o in disaccordo fra
  i due resolver (26 e 1 il 2/12).

**Sostituti dei siti IPA.**
- **Esito.** 13 su 118, tutti scuole dall'anagrafe MIM.
- **Restano 105 «sito non trovato»:**
  - 61 scuole assenti dall'anagrafe o senza sito lì;
  - 18 scuole con un sito MIM non confermato sulla pagina;
  - 26 altri enti senza un `indirizzo_internet_sa` diverso dal dominio scaduto.
