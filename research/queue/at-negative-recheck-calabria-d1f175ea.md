# at-negative-recheck-calabria-d1f175ea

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-calabria-d1f175ea.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-calabria-d1f175ea.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 96006060790 | Ordine Architetti Ppc Vibo Valentia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 97057440790 | FEDERAZIONE REGIONALE ORDINI DOTTORI AGRONOMI E DOTTORI FORESTALI DELLA CALABRIA | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 98023210788 | Collegio Provinciale Degli Agrotecnici e Dedgli Agrotecnici Laureati di Cosenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 02127850796 | G.A.L. Serre Calabresi | Gestori di Pubblici Servizi | `home_unreachable` |
| 02334640808 | Fondazione Marino per l'Autismo ETS | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02646130803 | Reggio Gas Energy Srl | Gestori di Pubblici Servizi | `home_unreachable` |
| 02939310781 | Azienda Speciale Pluriservizi Comune di Saracena | Gestori di Pubblici Servizi | `home_unreachable` |
| 02965220805 | Gal Terre Locridee Soc. Coop. Cons. a R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02978760789 | Gruppo di Azione Locale S.T.S. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02997040809 | Agenzia Gioia Tauro Port Agency | Gestori di Pubblici Servizi | `no_home_url` |
| 03110210808 | Santo Stefano Multiservizi S.R.L. | Gestori di Pubblici Servizi | `found_not_linked` |
| 03464260789 | Infotec Servizi | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80004110781 | Consorzio di Bonifica della Piana di Sibari e Media Valle in Liquidazione | Gestori di Pubblici Servizi | `no_home_url` |
| 83000370789 | Consorzio di Bonifica Integrale Dei Bacini Settentrionali del Cosentino | Gestori di Pubblici Servizi | `home_unreachable` |
| 90021490801 | Consorzio di Bonifica Alto Jonio Reggino | Gestori di Pubblici Servizi | `home_unreachable` |
| 91015560807 | CONSORZIO DI BONIFICA TIRRENO REGGINO | Gestori di Pubblici Servizi | `home_unreachable` |
| 92022660796 | Consorzio di Bonifica Tirreno Catanzarese | Gestori di Pubblici Servizi | `not_found_from_home` |
| 92077150800 | Fondazione ITS per l'Efficienza Energetica di Reggio Calabria | Gestori di Pubblici Servizi | `home_unreachable` |
| 94017400782 | Consorzio di Bonifica Integrale Dei Bacini dello Jonio Cosentino | Gestori di Pubblici Servizi | `home_unreachable` |
| 96026180792 | CONSORZIO DI BONIFICA TIRRENO VIBONESE IN LIQUIDAZIONE | Gestori di Pubblici Servizi | `no_home_url` |
| 96047850795 | ISTITUTO TECNICO SUPERIORE PER I BENI E LE ATTIVITA' CULTURALI ELAIA CALABRIA | Gestori di Pubblici Servizi | `no_home_url` |
| 97059050795 | Consorzio di Bonifica Ionio Catanzarese | Gestori di Pubblici Servizi | `not_found_from_home` |
| 97101990790 | Fondazione Cadmo ITS ICT | Gestori di Pubblici Servizi | `not_found_from_home` |
| 98078030784 | Consorzio di Bonifica Integrale Dei Bacini Meridionali del Cosentino | Gestori di Pubblici Servizi | `home_unreachable` |
| 98129330787 | ISTITUTO TECNICO SUPERIORE ITS PER L'AREA NUOVE TECNOLOGIE PER IL MADE IN ITALY - SISTEMA AGROALIMENTARE | Gestori di Pubblici Servizi | `no_home_url` |
