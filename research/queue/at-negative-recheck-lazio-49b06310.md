# at-negative-recheck-lazio-49b06310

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-49b06310.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-49b06310.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 02560880607 | Azienda Speciale Multiservizi Pontecorvo | Societa' in Conto Economico Consolidato | `not_found_from_home` |
| 01075000578 | Servizi Ambientali Provincia di Rieti s.r.l. | Stazioni Appaltanti | `not_found_from_home` |
| 04416711002 | Istituto Nazionale Ricerche Turistiche | Stazioni Appaltanti | `captcha_challenge` |
| 05263360587 | FEDERAZIONE ITALIANA GIUOCO HANDBALL | Stazioni Appaltanti | `not_found_from_home` |
| 05267450582 | Federazione Italiana Canottaggio | Stazioni Appaltanti | `home_unreachable` |
| 05271310582 | Federazione Italiana Scherma | Stazioni Appaltanti | `not_found_from_home` |
| 05275570587 | Federazione Italiana Baseball Softball | Stazioni Appaltanti | `not_found_from_home` |
| 05281810589 | FEDERAZIONE PUGILISTICA ITALIANA  | Stazioni Appaltanti | `not_found_from_home` |
| 05284670584 | Federazione Italiana Nuoto | Stazioni Appaltanti | `not_found_from_home` |
| 05291670585 | Federazione Italiana Sport Rotellistici | Stazioni Appaltanti | `not_found_from_home` |
| 05299330588 | FEDERAZIONE GINNASTICA D'ITALIA | Stazioni Appaltanti | `not_found_from_home` |
| 05301810585 | FEDERAZIONE ITALIANA TENNISTAVOLO  | Stazioni Appaltanti | `home_unreachable` |
| 05384961008 | FONDAZIONE BIOPARCO DI ROMA | Stazioni Appaltanti | `found_not_linked` |
| 06004131006 | CONSORZIO AUTOSTRADE ITALIANE ENERGIA | Stazioni Appaltanti | `not_found_from_home` |
| 06382641006 | RAI - RADIOTELEVISIONE ITALIANA S.P.A. | Stazioni Appaltanti | `home_unreachable` |
| 06508701007 | FEDERAZIONE ITALIANA PESISTICA | Stazioni Appaltanti | `home_unreachable` |
| 06926800589 | Fita Federazione Italiana Taekwondo | Stazioni Appaltanti | `not_found_from_home` |
| 07728521001 | Consorzio Gestione Anagrafica Professioni Sanitarie | Stazioni Appaltanti | `home_unreachable` |
| 07791571008 | Infratel Italia S.p.A. | Stazioni Appaltanti | `home_unreachable` |
| 08482171009 | ROMA CRUISE TERMINAL SRL | Stazioni Appaltanti | `not_found_from_home` |
| 08748291005 | sistema informativo nazionale per lo sviluppo dell'agricoltura | Stazioni Appaltanti | `no_home_url` |
| 10092001006 | Fondazione Museo della Shoah | Stazioni Appaltanti | `home_unreachable` |
| 12711511001 | CONSORZIO PTU CASAL MONASTERO | Stazioni Appaltanti | `not_found_from_home` |
| 14847241008 | ICONTO SRL | Stazioni Appaltanti | `found_from_home` |
| 15812281002 | Futuro & Conoscenza S.R.L. | Stazioni Appaltanti | `no_home_url` |
