# at-negative-recheck-basilicata-bd7244a6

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-basilicata-bd7244a6.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-basilicata-bd7244a6.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 93048880772 | Commissario Straordinario Delegato per La Realizzazione Degli Interventi di Mitigazione del Rischio Idrogeologico per La Regione Basilicata | Altri Enti Locali | `home_unreachable` |
| 96085080768 | Commissario Straordinario Depurazione Acque Reflue Basilicata Ex Dpcm 16 Ottobre 2015 | Altri Enti Locali | `home_unreachable` |
| 96048380768 | Autorita' di Bacino della Basilicata | Autorita' di Bacino | `home_unreachable` |
| 80001670761 | Unione Regionale Delle Camere di Commercio di Basilicata | Camere di Commercio, Industria, Artigianato e Agricoltura e loro Unioni Regionali | `home_unreachable` |
| 80001800772 | Comune di Grottole | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 80002070763 | Comune di Laurenzana | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 80004110765 | Comune di Savoia di Lucania | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 80004220762 | Comune di Acerenza | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 80008580765 | Comune di Corleto Perticara | Comuni e loro Consorzi e Associazioni | `captcha_challenge` |
| 82000990760 | Comune di San Costantino Albanese | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 82001290772 | Comune di Colobraro | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 80003990761 | Comunita' Montana Alto Basento | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 80004410769 | Comunita' Montana del Melandro | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 80005430766 | Comunita' Montana Alto Agri | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 80011250760 | Comunita' Montana Marmo Platano | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 82000030765 | Comunita' Montana Val Sarmento | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 82002080776 | Comunita' Montana Basso Sinni | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 83000910766 | Comunita' Montana Lagonegrese | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 85001410761 | Comunita' Montana del Vulture | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 90000780768 | Comunita' Montana Alto Sinni | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 96043190766 | Ex Apofil | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 96088290760 | Consorzio Andromeda | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 01075670776 | ACQUA S.P.A. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80003950765 | Ordine dei Chimici e dei Fisici della Provincia di Potenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80004690766 | Collegio Dei Periti Industriali e Dei Periti Industriali Laureati della Provincia di Potenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
