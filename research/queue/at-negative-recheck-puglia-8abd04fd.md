# at-negative-recheck-puglia-8abd04fd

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-puglia-8abd04fd.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-puglia-8abd04fd.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 02537290724 | Liquidazione Coatta Amministrativa Ex U.S.L. Ba12 | Aziende Sanitarie Locali | `home_unreachable` |
| 02537310720 | Liquidazione Coatta Amministrativa Ex U.S.L. Ba18 | Aziende Sanitarie Locali | `home_unreachable` |
| 02537850725 | Liquidazione Coatta Amministrativa Ex U.S.L. Ba17 | Aziende Sanitarie Locali | `home_unreachable` |
| 02538430725 | Liquidazione Coatta Amministrativa Ex U.S.L. Ba16 | Aziende Sanitarie Locali | `home_unreachable` |
| 02538530722 | Liquidazione Coatta Amministrativa Ex U.S.L. Ba10 | Aziende Sanitarie Locali | `home_unreachable` |
| 02538960721 | Liquidazione Coatta Amministrativa Ex U.S.L. Ba8 | Aziende Sanitarie Locali | `not_found_from_home` |
| 02539060729 | Liquidazione Coatta Amministrativa Ex U.S.L. Ba11 | Aziende Sanitarie Locali | `not_found_from_home` |
| 02539400727 | Liquidazione Coatta Amministrativa Ex U.S.L. Ba13 | Aziende Sanitarie Locali | `home_unreachable` |
| 02541340721 | Unita' Sanitaria Locale Ba9 | Aziende Sanitarie Locali | `home_unreachable` |
| 02541900722 | Liquidazione Coatta Amministrativa Ex U.S.L. Ba7 | Aziende Sanitarie Locali | `home_unreachable` |
| 90001420729 | Liquidazione Coatta Amministrativa Ex U.S.L. Ba3 | Aziende Sanitarie Locali | `home_unreachable` |
| 90001430728 | Liquidazione Coatta Amministrativa Ex U.S.L. Ba2 | Aziende Sanitarie Locali | `home_unreachable` |
| 90001610725 | Liquidazione Coatta Amministrativa Ex U.S.L. Ba1 | Aziende Sanitarie Locali | `not_found_from_home` |
| 00131190712 | Arca Capitanata | Aziende e Consorzi Pubblici Territoriali per l'Edilizia Residenziale | `home_unreachable` |
| 80000270720 | Unione Regionale Delle Camere di Commercio della Puglia | Camere di Commercio, Industria, Artigianato e Agricoltura e loro Unioni Regionali | `not_found_from_home` |
| 90280330730 | commissario straordinario per la realizzazione dei giochi del mediterraneo 2026 | Commissari Straordinari Governativi | `no_home_url` |
| 01792240747 | Consorzio Volontario Fra I Comuni per La Realizzazione di Un P.A.L. | Comuni e loro Consorzi e Associazioni | `found_not_linked` |
| 04407880758 | Prometeo Srl | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 06682240723 | Consorzio Ato Rifiuti Bacino Ba1 | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 80010970756 | Comune di Neviano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 81000180745 | Comune di Ceglie Messapica | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 81001190719 | Comune di Orta Nova | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 81001370758 | Comune di Specchia | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 83002320717 | Comune di Isole Tremiti | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 84002090714 | Comune di San Paolo di Civitate | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
