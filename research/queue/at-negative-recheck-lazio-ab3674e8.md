# at-negative-recheck-lazio-ab3674e8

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-ab3674e8.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-ab3674e8.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80154490587 | Federazione Nazionale Dei Consorzi di Bacino | Consorzi di Bacino Imbrifero Montano | `not_found_from_home` |
| 00102940608 | Consorzio Acquedotti Riuniti Degli Aurunci in Liquidazione | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 01849300601 | Consorzio per La Valorizzazione e Conservazione Delle Grotte di Pastena e Collepardo | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
| 07048090588 | Consorzio Idraulico Sabino | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 18174891004 | CONSORZIO CIVITAS | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 80004390607 | Consorzio di Campocatino in Liquidazione | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 91015560609 | Ctc Consorzio Trasporti Comunali | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 00472690585 | Ente Nazionale per La Cellulosa e La Carta in Liquidazione | Enti Pubblici Non Economici | `no_home_url` |
| 96614810586 | Poliambulatorio Montezemolo | Enti Pubblici Non Economici | `home_unreachable` |
| 96669390583 | Agenzia per la Sicurezza delle Attività Subacquee | Enti Pubblici Non Economici | `no_home_url` |
| 97113690586 | Agenzia Nazionale per i Servizi Sanitari Regionali - AGENAS | Enti Pubblici Non Economici | `home_unreachable` |
| 97457730584 | CO.RE.DI. COMMISSIONE AMMINISTRATIVA REGIONALE DI DISCIPLINA LAZIO | Enti Pubblici Non Economici | `no_home_url` |
| 80046050581 | Istituto di Previdenza e Assistenza Dipendenti Roma Capitale | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `not_found_from_home` |
| 80186250587 | Scuola Archeologica Italiana di Atene | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `not_found_from_home` |
| 90040210560 | Istituzione Comunale Biblioteca Romolo Bellatreccia | Enti Pubblici Produttori di Servizi Assistenziali, Ricreativi e Culturali  | `home_unreachable` |
| 10192401007 | Istituto centrale per la patologia degli archivi e del libro | Enti autonomi non presenti in IndicePA | `home_unreachable` |
| 80212550588 | Istituto centrale per il catalogo e la documentazione | Enti autonomi non presenti in IndicePA | `no_home_url` |
| 80221610589 | Istituto centrale per la Grafica | Enti autonomi non presenti in IndicePA | `home_unreachable` |
| 90155010565 | Ville monumentali della Tuscia | Enti autonomi non presenti in IndicePA | `no_home_url` |
| 96451390585 | Pantheon Castel  Sant'Angelo - Direzione nazionale della città di Roma | Enti autonomi non presenti in IndicePA | `home_unreachable` |
| 96634120586 | Istituto centrale per la valorizzazione economica e la promozione del patrimonio culturale | Enti autonomi non presenti in IndicePA | `home_unreachable` |
| 97855270589 | Galleria Borghese | Enti autonomi non presenti in IndicePA | `no_home_url` |
| 97900080587 | Parco Archeologico di Ostia Antica | Enti autonomi non presenti in IndicePA | `no_home_url` |
| 80039550589 | Ente Nazionale Previdenza e Assistenza Farmacisti | Enti di Previdenza ed Assistenza Sociale in Conto Economico Consolidato privati  | `home_unreachable` |
| 80052310580 | Cassa Nazionale del Notariato | Enti di Previdenza ed Assistenza Sociale in Conto Economico Consolidato privati  | `not_found_from_home` |
