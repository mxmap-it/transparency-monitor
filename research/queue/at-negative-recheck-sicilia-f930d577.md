# at-negative-recheck-sicilia-f930d577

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sicilia-f930d577.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sicilia-f930d577.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 00246050876 | Istituto Incremento Ippico per La Sicilia | Agenzie ed Enti Regionali di Sviluppo Agricolo | `not_found_from_home` |
| 03889830828 | Sicilia e Ricerca S.P.A. | Agenzie ed Enti Regionali per la Formazione, la Ricerca e l'Ambiente | `home_unreachable` |
| 00111620829 | Ente Siciliano per La Promozione Industriale in Liquidazione | Altri Enti Locali | `home_unreachable` |
| 01427360852 | Centro per la Formazione Permanente e l'Aggiornamento del Personale del Servizio Sanitario-Cefpas | Altri Enti Locali | `found_not_linked` |
| 01972160830 | Atm Azienda Trasporti Messina | Altri Enti Locali | `not_found_from_home` |
| 82002360871 | Liceo Artistico Regionale Raffaele Libertini | Altri Enti Locali | `not_found_from_home` |
| 92029990899 | ISTITUZIONE MUSICALE F. MULE' CITTA' DI NOTO | Altri Enti Locali | `not_found_from_home` |
| 94000740830 | Consorzio di Gestione e Ripopolamento Ittico della Fascia Costiera Eoliana | Altri Enti Locali | `home_unreachable` |
| 94000760838 | Consorzio Eco 3 | Altri Enti Locali | `home_unreachable` |
| 97336490822 | Presidente Sicilia Commissario Delegato Emergenza Idrica Ordinanza 514 del 09032018 | Altri Enti Locali | `home_unreachable` |
| 97349330825 | Ocdpc 630 del 03 Febbraio 2020 | Altri Enti Locali | `home_unreachable` |
| 00078890886 | Automobile Club Ragusa | Automobile Club Federati ACI | `home_unreachable` |
| 80001230855 | Ipab Istituto Boccone del Povero Gurrera Moncada Calafato | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80001310855 | Istituto Testasecca | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 80001650870 | Istituto per Ciechi Ardizzone Gioeni | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 80002130815 | Opera Pia Casa di Ospitalita Mangione | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80002860817 | Residence Marino Centro Servizi alla Persona | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 80003490846 | Ipab Villa Betania | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 80003910892 | I.P.A.B. Maria Ss Annunziata | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 80011680875 | Casa del Fanciullo F. Messina | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 80014360822 | I.P.A.B. Principe di Palagonia e Conte Ventimiglia | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 81000030817 | Casa di Riposo Maria Addolorata | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 81000150888 | Opera Pia Istituto Agricolo Operaio Michele Grimaldi | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 81000610816 | Ipab Boccone del Povero Riggirello | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 81000790816 | Casa di Ospitalita' Tommaso Lucentini | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
