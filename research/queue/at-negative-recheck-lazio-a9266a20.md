# at-negative-recheck-lazio-a9266a20

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 25

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-a9266a20.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-a9266a20.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 06092371001 | Italriscossioni Società Italiana di Fiscalità locale Srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 06377691008 | Enel Italia SPA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 06833891002 | ASSOSERVIZI SOCIETA' A SUPPORTO DELLA PUBBLICA AMMINISTRAZIONE SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 07019511000 | ENEL GRIDS S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 07945211006 | InfoCert S.p.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 08225611006 | TTRE S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 08292611004 | Azienda Speciale Servizi Comuni | Gestori di Pubblici Servizi | `home_unreachable` |
| 08395581005 | Energy Green City S.P.A | Gestori di Pubblici Servizi | `not_found_from_home` |
| 10704061000 | Gruppo di Azione Locale Castelli Romani e Monti Prenestini | Gestori di Pubblici Servizi | `not_found_from_home` |
| 12464291009 | Fondazione Vigamus | Gestori di Pubblici Servizi | `home_unreachable` |
| 13032990155 | Aeroporti di Roma S.p.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 14690311007 | Associazione della Conferenza Permanente Dei Presidenti di Consiglio di Corso di Laurea Magistrale in Medicina e Chirurgia Delle Universita' Italiane | Gestori di Pubblici Servizi | `not_found_from_home` |
| 14996981008 | D-flight S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 15844561009 | ENEL GREEN POWER SPA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 16215731007 | MEG TRIBUTI SPA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 16712151006 | I.T.S. ACADEMY LAZIO DIGITAL  | Gestori di Pubblici Servizi | `not_found_from_home` |
| 17185311002 | GREENING ENERGY ITALIA SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80004810562 | Consorzio di Bonifica della Maremma Etrusca | Gestori di Pubblici Servizi | `home_unreachable` |
| 80009210560 | Consorzio di Bonifica della Val di Paglia Superiore | Gestori di Pubblici Servizi | `home_unreachable` |
| 80023510169 | Associazione Italiana per la Donazione di Organi, Tessuti e Cellule | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80069410589 | Patronato Acai | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80161790581 | Consorzio di Bonifica Pratica di Mare | Gestori di Pubblici Servizi | `home_unreachable` |
| 80183350588 | Associazione Guide e Scout Cattolici Italiani APS | Gestori di Pubblici Servizi | `not_found_from_home` |
| 81003650595 | Consorzio Sviluppo Industriale Sud Pontino | Gestori di Pubblici Servizi | `not_found_from_home` |
| 82004190607 | Consorzio di Miglioramento Fondiario del Melfa | Gestori di Pubblici Servizi | `home_unreachable` |
