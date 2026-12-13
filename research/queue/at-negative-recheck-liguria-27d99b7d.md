# at-negative-recheck-liguria-27d99b7d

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-liguria-27d99b7d.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-liguria-27d99b7d.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 01041570993 | Opere Pie Riunite Devoto Marini Sivori | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80001050113 | Asp Pubblica Assistenza della Spezia | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 80030310108 | Unione Delle Camere di Commercio della Liguria | Camere di Commercio, Industria, Artigianato e Agricoltura e loro Unioni Regionali | `home_unreachable` |
| 95252650106 | Commissario Straordinario D.P.C.M. 13 maggio 2025 | Commissari Straordinari Governativi | `home_unreachable` |
| 00098480080 | Comune di Diano Castello | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00246270086 | Comune di Pietrabruna | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00246610083 | Comune di Apricale | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00250170081 | Comune di Dolceacqua | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00250550084 | Comune di Pompeiana | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00266020098 | Comune di Pallare | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00326540093 | Comune di Arnasco | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 00331480095 | Comune di Zuccarello | Comuni e loro Consorzi e Associazioni | `captcha_challenge` |
| 00336110093 | Comune di Calizzano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00358010098 | Comune di Testico | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 80007490107 | Comune di Busalla | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 80044070102 | Comune di Rondanina | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 81004430088 | Comune di Isolabona | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 01537610097 | Comunita' Montana Alta Val Bormida in Liquidazione | Comunita' Montane e loro Consorzi e Associazioni | `no_home_url` |
| 80007950118 | Comunita' Montana della Riviera Spezzina in Liquidazione | Comunita' Montane e loro Consorzi e Associazioni | `no_home_url` |
| 90050610097 | Comunita' Montana Ponente Savonese in Liquidazione | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 90057280100 | Comunita' Montana Fontanabuona | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 90057310105 | Comunita' Montana Valli Aveto Graveglia Sturla | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 90075880089 | Comunita' Montana Argentina Armea | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 90075890088 | Comunita' Montana Intemelia | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 91036980083 | Comunita' Montana dell'Olivo Ed Alta Valle Arroscia in Liquidazione | Comunita' Montane e loro Consorzi e Associazioni | `no_home_url` |
