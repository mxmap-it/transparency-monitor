# at-negative-recheck-abruzzo-c6f37d9e

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 11

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-abruzzo-c6f37d9e.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-abruzzo-c6f37d9e.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 91111560685 | ISTITUTO COMPRENSIVO - ISTITUTO COMPRENSIVO 'M. GIARDINI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 92052340673 | Iis Pascal-comi-forti | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93105560663 | Istituto Comprensivo Giosue' Carducci | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 80005130689 | CONSERVATORIO DI MUSICA LUISA D'ANNUNZIO | Istituzioni per l'Alta Formazione Artistica, Musicale e Coreutica - AFAM | `not_found_from_home` |
| 91040800681 | Abruzzo Sviluppo Spa Con Unico Socio | Societa' in Conto Economico Consolidato | `home_unreachable` |
| 00091910695 | A.T.E.R. CHIETI | Stazioni Appaltanti | `not_found_from_home` |
| 01787160694 | Autolinee Casciato S.r.L. | Stazioni Appaltanti | `not_found_from_home` |
| 02394210682 | GRUPPO AZIONE LOCALE PESCA ABRUZZO | Stazioni Appaltanti | `home_unreachable` |
| 01988240691 | Unione Dei Comuni della Marrucina | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 92028230669 | Unione Terre Dei Peligni | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 93053510694 | Unione Dei Comuni della Vallata del Foro | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
