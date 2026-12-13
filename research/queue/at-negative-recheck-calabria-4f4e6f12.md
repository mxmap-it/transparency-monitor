# at-negative-recheck-calabria-4f4e6f12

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-calabria-4f4e6f12.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-calabria-4f4e6f12.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 00121900781 | Agenzia Regionale per Lo Sviluppo e per I Servizi in Agricoltura | Agenzie ed Enti Regionali di Sviluppo Agricolo | `home_unreachable` |
| 01969100799 | Azienda Forestale della Regione Calabria (A.FO.R.) in liquidazione coatta amministrativa | Altri Enti Locali | `found_not_linked` |
| 03488280797 | Ufficio del Commissario Straordinario per La Progettazione Affidamento e Realizzazione Dei Lavori Relativi alla Depurazione Delle Acque Reflue Nei Comuni di Crotone Castrovillari Montebello Ionico Pizzo Ionadi | Altri Enti Locali | `home_unreachable` |
| 88000730783 | Casa Serena Santa Maria di Loreto | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 02638720801 | Azienda Sanitaria Provinciale N. 5 di Reggio Calabria | Aziende Sanitarie Locali | `not_found_from_home` |
| 03901280796 | Commissario ad acta art. 3, comma 3, D.L.150_2020 | Commissari Straordinari Governativi | `found_not_linked` |
| 92043220794 | COMMISSARIO STRAORDINARIO DEL GOVERNO DELLA ZES CALABRIA | Commissari Straordinari Governativi | `home_unreachable` |
| 00168290799 | Comune di Staletti' | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00240690792 | Comune di Palermiti | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00256290784 | Comune di Verbicaro | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00260620786 | Comune di Carolei | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00279600795 | Comune di Magisano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00281270801 | Comune di Melito di Porto Salvo | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00284250800 | Comune di Serrata | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00298040791 | Comune di Motta Santa Lucia | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00323400796 | Comune di Zaccanopoli | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00323430793 | Comune di San Costantino Calabro | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00394620785 | Comune di Maiera' | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00407150788 | Comune di Tortora | Comuni e loro Consorzi e Associazioni | `captcha_challenge` |
| 00433700788 | Comune di Santa Maria del Cedro | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 00887360790 | Sistema Bibliotecario Vibonese | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 01489910800 | Sistema Bibliotecario Territoriale Jonico | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 03484480797 | Consorzio Tra Comuni per La Gestione del Servizio Idrico Integrato nel Crotonese | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 80005990785 | Comune di Belsito | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 80006030789 | Comune di Santa Caterina Albanese | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
