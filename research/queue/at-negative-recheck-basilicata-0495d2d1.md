# at-negative-recheck-basilicata-0495d2d1

- **Famiglia:** ricontrollo dei negativi AT (`at-negative-recheck`)
- **Run di origine:** `2026-11-review`
- **Enti:** 9

## Compito

Per ogni ente sotto il Monitor non ha trovato la sezione «Amministrazione trasparente» (o «Società trasparente»).
Il sito istituzionale si trova in IndicePA (https://indicepa.gov.it) cercando il codice fiscale. Cercala come farebbe
una persona: dalla home del sito istituzionale, dal footer, dalla mappa del sito, da un motore di
ricerca. Regole (AGENTS.md): almeno 5 s tra due richieste allo stesso host, niente CAPTCHA, niente login, nessuna
comunicazione all'ente.

## Come consegnare

1. Prima di iniziare, crea `research/claims/at-negative-recheck-basilicata-0495d2d1.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-basilicata-0495d2d1.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 96032770768 | ISTITUTO COMPRENSIVO - BRIENZA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 96032780767 | ISTITUTO COMPRENSIVO - GENZANO DI LUCANIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 96081310763 | Istituto Omnicomprensivo Genzano di Lucania | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 92001160768 | Ente Parco Nazionale del Pollino | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `home_unreachable` |
| 96009840768 | Arcidiocesi di Acerenza | Stazioni Appaltanti | `not_found_from_home` |
| 01422730778 | UNIONE DEI COMUNI COLLINA MATERANA | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 91014970767 | Unione Lucana del Lagonegrese | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 91016760760 | Unione Dei Comuni Medio Agri | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 96081940767 | Unione Dei Comuni Val Camastra Basento | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
