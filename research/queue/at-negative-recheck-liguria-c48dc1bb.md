# at-negative-recheck-liguria-c48dc1bb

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-liguria-c48dc1bb.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-liguria-c48dc1bb.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80047410107 | ISTITUTO COMPRENSIVO - I.C. SESTRI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 80048270104 | ISTITUTO COMPRENSIVO - I.C. CASELLA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81000700112 | ISTITUTO COMPRENSIVO - ISA 17 - I.C. CASTELNUOVO MAGRA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 90016630114 | ISTITUTO COMPRENSIVO - ISA 10 - I.C. LERICI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90035700096 | ISTRUZIONE SECONDARIA SUPERIORE - IST.TEC. 'GIOVANNI FALCONE' - LOANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 90051610096 | ISTITUTO COMPRENSIVO - LOANO-BOISSANO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91107790114 | I.C. CASTELNUOVO LUNI ORTONOVO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92099040096 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO VARAZZE-CELLE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 95062650106 | ISTITUTO COMPRENSIVO - IC VOLTRI I | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 95132110107 | ISTITUTO COMPRENSIVO - I.C. VOLTRI II | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 95182390104 | Cpia Centro Ponente | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 91027910115 | Conservatorio di Musica Giacomo Puccini | Istituzioni per l'Alta Formazione Artistica, Musicale e Coreutica - AFAM | `home_unreachable` |
| 00399050087 | Amaie S.P.A. | Stazioni Appaltanti | `not_found_from_home` |
| 00930810098 | RIVIERA AIRPORT S.P.A. | Stazioni Appaltanti | `not_found_from_home` |
| 01131590083 | Fondazione per la Promozione dell'Università nel Ponente Ligure (P.U.PO.LI.) | Stazioni Appaltanti | `home_unreachable` |
| 01164640094 | ATA S.P.A.  | Stazioni Appaltanti | `home_unreachable` |
| 01320870080 | Gestioni Municipali Spa | Stazioni Appaltanti | `home_unreachable` |
| 01912150099 | FONDAZIONE ANDORA BORGO CASTELLO | Stazioni Appaltanti | `home_unreachable` |
| 80001950080 | Fondazione Casa di Riposo Quaglia Onuls | Stazioni Appaltanti | `not_found_from_home` |
| 95002850105 | CEMADIS SRL | Stazioni Appaltanti | `no_home_url` |
| 95229230107 | Fondazione Museo Nazionale dell'emigrazione Italiana | Stazioni Appaltanti | `not_found_from_home` |
| 01710090091 | PONENTE ACQUE SCPA in liquidazione | Stazioni Appaltanti Gestori di Pubblici Servizi | `captcha_challenge` |
| 95237690102 | Gestione Funivie Savona - S. Giuseppe di Cairo | Stazioni Appaltanti Gestori di Pubblici Servizi | `home_unreachable` |
| 90061210093 | Unione Dei Comuni della Vite e dell'Ulivo | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 90068040105 | Unione Dei Comuni Montani dell'Alta Val D'Aveto | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
