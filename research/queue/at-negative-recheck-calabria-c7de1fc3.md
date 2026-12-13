# at-negative-recheck-calabria-c7de1fc3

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-calabria-c7de1fc3.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-calabria-c7de1fc3.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 81000870808 | Comune di Placanica | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 81000970806 | Comune di Palizzi | Comuni e loro Consorzi e Associazioni | `found_from_home` |
| 82001330800 | Comune di San Pietro di Carida' | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 86000750785 | Comune di Cleto | Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 99332730789 | Sistema Bibliotecario Territoriale Silano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00132430802 | Comunità Montana Versante dello Stretto | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 00382630796 | COMUNITA MONTANA DEI MONTI REVENTINO TIRIOLO MANCUSO | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 02627630797 | Comunità Montana Alto Mesima Monte Poro | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 80007370788 | Comunita Montana Silana | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 80010010785 | Comunita' Montana Media Valle Crati - Serre Cosentine | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 81003950805 | Comunita' Montana Aspromonte Orientale | Comunita' Montane e loro Consorzi e Associazioni | `no_home_url` |
| 81007080799 | Comunita' Montana Alto Crotone | Comunita' Montane e loro Consorzi e Associazioni | `no_home_url` |
| 82000350809 | Comunità Montana Versante Tirrenico Settentrionale | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 82001610805 | Comunita' Montana Versante Tirrenico Meridionale | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 83002220784 | Comunita' Montana del Pollino | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 85000110784 | COMUNITA' MONTANA SILA GRECA DESTRA CRATI | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 90015620801 | Comitato di Gestione Atc | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 90021530804 | COMUNITA MONTANA STILARO ALLARO LIMINA | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 92032690809 | Comunità Montana dell'Area Grecanica | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 01050260791 | Consorzio Provinciale per I Servizi Sociali | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 01752750784 | Consorzio Ca.Ve.Sa. | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 02070670787 | Consorzio dell'Acquedotto Sant'Angelo | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 03823760792 | Consorzio ATO Rifiuti Catanzaro | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 90011760809 | Consorzio Locride Ambiente | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 95001410794 | Consorzio Intercomunale di Promozione e Sviluppo della Costa Tirrenica in Liquidazione | Consorzi tra Amministrazioni Locali | `no_home_url` |
