# at-negative-recheck-lazio-31859700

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-31859700.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-31859700.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 00109720573 | Università Agraria di Vallecupola | Altri Enti Locali | `not_found_from_home` |
| 00734010572 | Amministrazione Separata Beni Civici Santa Rufina di Cittaducale | Altri Enti Locali | `not_found_from_home` |
| 80016750566 | Universita Agraria di Sipicciano | Altri Enti Locali | `home_unreachable` |
| 80017090574 | Universita' Agraria di Colle di Tora | Altri Enti Locali | `not_found_from_home` |
| 80025880560 | Universita Agraria di Mugnano in Teverina | Altri Enti Locali | `no_home_url` |
| 80407910589 | Consorzio Stradale Ceri Tragliatella | Altri Enti Locali | `captcha_challenge` |
| 80427550589 | Consorzio Stradale Comprensorio Diamante | Altri Enti Locali | `not_found_from_home` |
| 86003470589 | Universita' Agraria di Vivaro Romano | Altri Enti Locali | `not_found_from_home` |
| 86005110589 | Universita' Agraria di Civitella di Licenza | Altri Enti Locali | `home_unreachable` |
| 90001150573 | Amministrazione Beni di Uso Civico Delle Frazioni di Corvaro e Santo Stefano | Altri Enti Locali | `home_unreachable` |
| 90016460561 | Consorzio Stradale per La Manutenzione Delle Strade Vicinali del Comune di Capranica | Altri Enti Locali | `home_unreachable` |
| 96456400587 | SOGGETTO ATTUATORE REGIONE LAZIO EMERGENZA SANITARIA COVID- 19 | Altri Enti Locali | `home_unreachable` |
| 97643890581 | Commissario Delegato Emergenza Arsenico nel Lazio | Altri Enti Locali | `no_home_url` |
| 97904800584 | Commissario Straordinario Sin Crotone | Altri Enti Locali | `home_unreachable` |
| 97994440580 | SOGGETTO RESPONSABILE COMPLETAMENTO DEGLI INTERVENTI MALTEMPO 2018 OCDPC 850/2022 | Altri Enti Locali | `home_unreachable` |
| 80204250585 | Commissione Nazionale per Le Societa' e La Borsa | Autorita' Amministrative Indipendenti | `not_found_from_home` |
| 01225340585 | Autorita' di sistema portuale del Mar Tirreno centro-settentrionale | Autorita' Portuali | `not_found_from_home` |
| 00207960568 | Centro Geriatrico Giovanni XXIII | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 02408060586 | Istituto di Santa Margherita | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80002710566 | Ipab Asilo Infantile di Toscanella | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 80009710569 | Ente di Beneficenza Fondazione Agosti | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80015710561 | Casa di Riposo Giuseppe Altobelli | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80016770564 | Istituto Tempesti per L'Educazione Permanente Dei Giovani Casa di Riposo E. Chiassarini | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80089690582 | Ipab Istituto Sacra Famiglia | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 90048580592 | Ipab Ss. Annunziata | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
