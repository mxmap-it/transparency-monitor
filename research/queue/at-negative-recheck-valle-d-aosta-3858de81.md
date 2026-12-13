# at-negative-recheck-valle-d-aosta-3858de81

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 15

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-valle-d-aosta-3858de81.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-valle-d-aosta-3858de81.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 00495190076 | Istituto Regionale A. Gervasone | Altri Enti Locali | `found_from_home` |
| 91075910074 | COMMISSARIO DELEGATO ORDINANZA CAPO DIPARTIMENTO PROTEZIONE CIVILE N. 749/2021 | Altri Enti Locali | `found_from_home` |
| 00467130076 | Istituto Valdostano dell'Artigianato di Tradizione | Enti Pubblici Non Economici | `home_unreachable` |
| 80005690070 | Unione Valdostana Guide Alta Montagna | Enti Pubblici Non Economici | `home_unreachable` |
| 80005190071 | Sub-Ato Monte Emilius Piana D'Aosta | Enti di Regolazione dei Servizi Idrici e o dei Rifiuti | `home_unreachable` |
| 00665740072 | CONSORZIO DEGLI ENTI LOCALI DELLA VALLE D'AOSTA SOC. COOP. CONSORTIUM DES COLLECTIVITES LOCALES DE LA VALLEE D'AOSTE SOC. COOP. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 91029720074 | AZIENDA PUBBLICI SERVIZI AOSTA SPA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 91039370076 | ISTITUTO DELL'ASSEGNO VITALIZIO | Enti fuori IndicePA (indicepa-expand) | `found_not_linked` |
| 80006430070 | Ordine della Professione Ostetrica della Regione Autonoma Valle D'Aosta | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80015760079 | Ordine Regionale Consulenti del Lavoro della Valle D'Aosta | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 91034460070 | Consiglio Notarile di Aosta | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 91040680075 | Liceo Classico, Artistico e Musicale | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 00508120011 | SOCIETA ITALIANA TRAFORO GRAN SAN BERNARDO  | Stazioni Appaltanti | `home_unreachable` |
| 01007980079 | TRAFORO DEL MONTE BIANCO - GEIE  | Stazioni Appaltanti | `not_found_from_home` |
| 01244520076 | ENVAL S.R.L. | Stazioni Appaltanti | `not_found_from_home` |
