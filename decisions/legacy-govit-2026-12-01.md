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
- **Segnalazioni.** Solo per gli enti con link PVL sbagliati si preparano **bozze**: una per ente, all'RPCT,
  alla PEC istituzionale dell'ente in IPA. **Non si invia niente.** Per gli uffici aggregati si scrive all'ente di
  appartenenza, oppure all'ente autonomo secondo `decisions/office-aggregation-2026-12-01.md`.

## Come si applica

- **Metodo e codice.** METODO.md, sezione «Domini .gov.it scaduti e host interni» (`legacy-govit-0.1`).
- **Elenchi** (in `lavoro/`, fuori dal repository pubblico):
  - `lavoro/ipa/legacy-govit-2026-12-01.csv`;
  - `lavoro/pvl-govit/link-defects-2026-12-01.csv` e `link-hosts-2026-12-01.csv`;
  - bozze in `lavoro/notifiche-pvl-govit-2026-12/`, con `index.csv`.
- **Numeri del 1/12.** Sono nei file `.json` accanto agli elenchi e in STATE.md.
