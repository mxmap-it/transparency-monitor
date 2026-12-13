# at-negative-recheck-marche-ee1ff122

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-marche-ee1ff122.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-marche-ee1ff122.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 92044880422 | Istituto D'Istruzione Superiore Marconi-Pieralisi | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93039320432 | ISTITUTO COMPRENSIVO - 'S. AGOSTINO' CIVITANOVA MARCHE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93075560438 | C.P.I.A. Sede Macerata | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93084390421 | ISTITUTO COMPRENSIVO CAMERANO G. PAOLO II SIROLO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93084770424 | ISTITUTO COMPRENSIVO - FALCONARA CENTRO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 92038950413 | Parco dello Zolfo Delle Marche | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `home_unreachable` |
| 01933270447 | Trasfer S.c.a r.l. | Stazioni Appaltanti | `home_unreachable` |
| 02168320428 | Unione Dei Comuni della Media Vallesina | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 02228180440 | Unione Montana Dei Sibillini | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 02510760412 | Unione Dei Comuni Valle del Metauro | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 02547510418 | Unione Dei Comuni di Auditore, Montecalvo in Foglia, Petriano e Tavoleto | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 02584910414 | Unione Dei Comuni del San Bartolo e del Foglia | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 02788480420 | Unione Dei Comuni Le Terre della Marca Senone | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 90000360421 | Unione Nazionale Comuni Comunita' Enti Montani | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 92041240422 | Unione Dei Comuni di Castelbellino e Monte Roberto | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
