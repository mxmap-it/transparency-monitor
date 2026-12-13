# at-negative-recheck-sicilia-971fa103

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sicilia-971fa103.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sicilia-971fa103.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 92014990888 | CONSORZIO DI BONIFICA N. 8 RAGUSA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 97046530834 | CONSORZIO DI BONIFICA 11 MESSINA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80002370825 | Ordine Interprovinciale Chimici Sicilia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80003880863 | Ordine Degli Avvocati di Enna | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80004540847 | Ordine Dei Medici Veterinari della Provincia di Agrigento | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `captcha_challenge` |
| 80004970861 | Ordine dei Tecnici Sanitari di Radiologia Medica, e delle Professioni Sanitarie Tecniche, della Riabilitazione e della Prevenzione della Provincia di Enna | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80004980852 | Collegio Dei Periti Agrari e Dei Periti Agrari Laureati della Provincia di Caltanissetta | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80005320835 | Ordine Medici Veterinari Messina | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80005590866 | Consiglio Notarile Dei Distretti Riuniti di Enna e Nicosia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80005830882 | Consiglio Provinciale Ordine Consulenti del Lavoro di Ragusa | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80006190815 | Consiglio Notarile Dei Distretti Riuniti di Trapani e Marsala | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80006230843 | Collegio Dei Geometri e Dei Geometri Laureati della Provincia di Agrigento | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80006630893 | Ordine Consulenti del Lavoro Provincia di Siracusa | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80007960810 | Ordine Provinciale Dei Dottori Agronomi e Dei Dottori Forestali di Trapani | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 82005630817 | Ordine Avvocati Marsala | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 82007640814 | Collegio Dei Periti Agrari e Dei Periti Agrari Laureati della Provincia di Trapani | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 83004310849 | Ordine Consulenti del Lavoro della Provincia di Agrigento | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 91006350861 | Ordine delle professioni infermieristiche di Enna | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92010170857 | Ordine Dei Medici Veterinari della Provincia di Caltanissetta | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 92018260882 | Ordine dei Chimici della Provincia di Ragusa | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92031350843 | Collegio Territoriale dei Periti Agrari e dei Periti Agrari Laureati di Agrigento | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 92050580858 | Ordine dei Periti Industriali e dei Periti Industriali Laureati della Provincia di Caltanissetta | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 93006570811 | Collegio Interprovinciale Degli Agrotecnici e Degli Agrotecnici Laurati di Trapani-Agrigento | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 93009970893 | Collegio Provinciale Degli Agrotecnici e Degli Agrotecnici Laureati di Siracusa | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 93010590896 | Collegio Dei Periti Agrari e Periti Agrari Siracusa | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
