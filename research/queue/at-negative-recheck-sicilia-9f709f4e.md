# at-negative-recheck-sicilia-9f709f4e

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sicilia-9f709f4e.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sicilia-9f709f4e.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 82000030831 | Opera Pia Istituto Regina Margherita | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 82000570836 | Opera Pia Istituto Canonico Luigi Calderonio | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 82001270840 | Ipab Ignazio e Giovanni Sillitti | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 82002080859 | Casa della Fanciulla del Carmelo-Cantello | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 82002300877 | Opera Pia Casa di Riposo | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 82004070817 | Casa di Riposo Giovanni Xxiii | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 83000890877 | Centro Servizi alla Persona Maria Ss Addolorata | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 83002770879 | Ipab Casa di Riposo Leonardo Marano | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 84000170823 | Pio Istituto Maria Jolanda Canzoneri | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 86000110832 | Centro Socio Assistenziale Anziani Sciacca Baratta | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 90004640836 | Ipab Bonomo Munafo' Nicolaci Perdichizzi Picardi | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 90006240841 | Istituto Assistenziale Burgio Corsello | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 93024620812 | I.P.A.S.S. Istituzione Pubblica di Assistenza e Servizi Sociali | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 93069700875 | Casa Delle Fanciulle San Vincenzo Ferreri e Asilo Infantile Ippolito De Cristofaro | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 97007430826 | I.P.A.B. Opera Pia Collegio di Maria | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 97180290823 | Reclusorio Delle Orfane Delle Vergini | Aziende Pubbliche di Servizi alla Persona | `no_home_url` |
| 03051870834 | Azienda Sanitaria Provinciale di Messina | Aziende Sanitarie Locali | `not_found_from_home` |
| 00134840875 | Istituto Autonomo Case Popolari di Catania | Aziende e Consorzi Pubblici Territoriali per l'Edilizia Residenziale | `home_unreachable` |
| 02643230812 | CAMERA DI COMMERCIO INDUSTRIA ARTIGIANATO E AGRICOLTURA DI AGRIGENTO, CALTANISSETTA E TRAPANI | Camere di Commercio, Industria, Artigianato e Agricoltura e loro Unioni Regionali | `no_home_url` |
| 05379380875 | Camera di Commercio Industria Artigianato e Agricoltura del Sud Est Sicilia | Camere di Commercio, Industria, Artigianato e Agricoltura e loro Unioni Regionali | `found_from_home` |
| 93244220872 | Commissario Straordinario del Governo ZES - Zona Economica Speciale Sicilia Orientale | Commissari Straordinari Governativi | `home_unreachable` |
| 97312960822 | Commissario Delegato Dirigente Generale Protezione Civile O.C.D.P.C. 257 2015 | Commissari Straordinari Governativi | `home_unreachable` |
| 97318270820 | Commissario Delegato O.C.D.P.C. N. 340 2016 | Commissari Straordinari Governativi | `home_unreachable` |
| 97329280826 | Commissario Delegato Ocdpc 458 2017 | Commissari Straordinari Governativi | `no_home_url` |
| 97340120829 | Ocdpc 558 2018 Co Drpc | Commissari Straordinari Governativi | `not_found_from_home` |
