# at-negative-recheck-sicilia-06d506ab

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sicilia-06d506ab.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sicilia-06d506ab.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 97071420836 | Centro per Lo Studio della Patologia Spontanea Degli Organismi Marini | Consorzi Interuniversitari di Ricerca | `not_found_from_home` |
| 00119380889 | Consorzio A.S.I. Ragusa in Liquidazione | Consorzi per l'Area di Sviluppo Industriale | `not_found_from_home` |
| 00121420871 | Consorzio ASI In Liquidazione di Catania | Consorzi per l'Area di Sviluppo Industriale | `not_found_from_home` |
| 80001250895 | Consorzio Asi in Liquidazione Gestione Separata Irsap Siracusa | Consorzi per l'Area di Sviluppo Industriale | `home_unreachable` |
| 80005600814 | Consorzio Asi  di Trapani in liquidazione | Consorzi per l'Area di Sviluppo Industriale | `home_unreachable` |
| 80005730835 | Consorzio Asi di Messina in Liquidazione | Consorzi per l'Area di Sviluppo Industriale | `no_home_url` |
| 82000750859 | Consorzio per L'Area di Sviluppo Industriale di Gela in Liquidazione Gestione Separata Irsap | Consorzi per l'Area di Sviluppo Industriale | `home_unreachable` |
| 01517330898 | Consorzio Universitario Archimede | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 02944890835 | Consorzio Intercomunale di Polizia Municipale e Protezione Civile Delle Valli Joniche | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 02944920830 | Consorzio Intercomunale Uffici Tecnici e Finanziari Delle Valli Joniche | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 06019490827 | Consorzio di Gestione dell'Area Marina Protetta Capo Gallo - Isola Delle Femmine | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 82002220844 | Consorzio Acquedotto Tre Sorgenti | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 92011780886 | Consorzio Universitario della Provincia di Ragusa | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 93042820840 | Consorzio Agrigentino per La Legalita e Lo Sviluppo | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 93045400897 | Consorzio per Il Servizio Idrico della Provincia di Siracusa | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 97083160834 | Consorzio Intercomunale Ufficio Sviluppo Turistico Delle Valli Joniche | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 97083170833 | Consorzio Intercomunale Ufficio Sviluppo Economico Valli Joniche | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 97083190831 | Consorzio Sviluppo Tecnologie Internet Banda Larga Delle Valli Joniche | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 80006930897 | Consiglio Notarile di Siracusa | Enti Pubblici Non Economici | `found_not_linked` |
| 97217020821 | Co.Re.Di. Commissione Amministrativa Regionale di Disciplina Sicilia | Enti Pubblici Non Economici | `no_home_url` |
| 80014020822 | Opera Pia Telesino Ardizzone | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `home_unreachable` |
| 81000550897 | IPAB Orfanotrofio Parisi Zuppelli Santangelo | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `not_found_from_home` |
| 82000010890 | Istituto Educativo Assistenziale Aletta | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `no_home_url` |
| 01282460862 | Assemblea Territoriale Idrica Enna | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `found_from_home` |
| 01665600852 | Ato Ambiente Cl1 Spa in Liquidazione | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `not_found_from_home` |
