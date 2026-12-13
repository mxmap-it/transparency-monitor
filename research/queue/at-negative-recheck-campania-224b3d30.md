# at-negative-recheck-campania-224b3d30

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-campania-224b3d30.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-campania-224b3d30.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 82000410645 | Comune di Guardia Lombardi | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 82002270625 | Comune di Castelfranco In Miscano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 83001010616 | Comune di Roccamonfina | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 84001150659 | Comune di Pisciotta | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 93113940618 | Parco Urbano Intercomunale Dea Diana | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 82002270641 | Comunita' Montana Terminio Cervialto | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 92046550627 | Comunita' Montana Titerno e Alto Tammaro | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 95038940631 | Consorzio Interuniversitario Civilta' del Mediterraneo | Consorzi Interuniversitari di Ricerca | `home_unreachable` |
| 01201390638 | Consorzio Intercomunale Servizi Ischia | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 02512200615 | Consorzio Intercomunale Campania 25 Alto Casertano | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 92074600641 | Consorzio dei Servizi Sociali Ambito A4 | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 93138200618 | CONSORZIO DEI SERVIZI SOCIALI DEL MEDIO VOLTURNO C09 | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 80014930632 | Istituto Domenico Martuscelli | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `home_unreachable` |
| 93028470651 | Parco Archeologico di Paestum e Velia | Enti autonomi non presenti in IndicePA | `no_home_url` |
| 95219200631 | Museo Archeologico Nazionale di Napoli | Enti autonomi non presenti in IndicePA | `home_unreachable` |
| 95234870632 | Parco Archeologico di Ercolano | Enti autonomi non presenti in IndicePA | `no_home_url` |
| 95234940633 | Parco archeologico dei Campi Flegrei | Enti autonomi non presenti in IndicePA | `no_home_url` |
| 01019350626 | Consorzio Intercomunale per La Gestione Dei Rifiuti e Dei Relativi Impianti di Smaltimento Bn2 | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `home_unreachable` |
| 92078270623 | Ente D'Ambito per Il Servizio di Gestione Integrata Dei Rifiuti Urbani di Benevento | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `home_unreachable` |
| 94175870636 | Ente D'Ambito Sarnese Vesuviano | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `found_not_linked` |
| 94200620634 | Ato 2 Napoli Volturno | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `home_unreachable` |
| 00170840656 | CSTP AZIENDA DELLA MOBILITA' SPA IN AMMINISTRAZIONE STRAORDINARIA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00934000621 | GESTIONE SERVIZI SANNIO SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01569570631 | COMPAGNIA TRASPORTI PUBBLICI SPA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03780771212 | TERRA DELLE SIRENE SPA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
