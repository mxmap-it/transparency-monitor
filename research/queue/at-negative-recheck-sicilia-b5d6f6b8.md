# at-negative-recheck-sicilia-b5d6f6b8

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sicilia-b5d6f6b8.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sicilia-b5d6f6b8.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 93023510873 | Ordine della Professione di Ostetrica della Provincia di Catania | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 94010940834 | Ordine dei Dottori Commercialisti e degli Esperti Contabili Circoscrizione del Tribunale di Patti | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 97006030825 | Consiglio Territoriale degli Spedizionieri Doganali della Sicilia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 97040910826 | Collegio Degli Agrotecnici e Degli Agrotecnici Laureati di Palermo | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 97077780837 | Collegio Provinciale Dei Periti Agrari e Dei Periti Agrari Laureati di Messina | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 00131630873 | Acque di Casalotto S.p.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 00941910788 | Sielte SPA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 00955140884 | Unifidi Imprese Sicilia | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01053340897 | ECHO SISTEMI SRL | Gestori di Pubblici Servizi | `home_unreachable` |
| 01087110860 | ACQUAENNA SCPA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01379750837 | casa di cura Villa salus del prof.g.barresi di a.barresi & C. s.a.s. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01432090882 | Vittoria Mercati Srl | Gestori di Pubblici Servizi | `home_unreachable` |
| 01735060855 | Etnos società cooperativa sociale | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01995820857 | S.R.R. Servizi Ed Impianti Srl | Gestori di Pubblici Servizi | `home_unreachable` |
| 02093260830 | Messinambiente Spa in Liquidazione | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02303330845 | Ge.S.A. Ag2 S.P.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 02884880846 | Riberambiente Srl | Gestori di Pubblici Servizi | `home_unreachable` |
| 02921240871 | SOGEA S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02938180839 | Azienda Consortile Acquedotti Vena Niceto | Gestori di Pubblici Servizi | `home_unreachable` |
| 03189650876 | Mosema S.P.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 03734500873 | La Soatech S.p.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 03842110839 | Azienda Speciale Milazzo Servizi  | Gestori di Pubblici Servizi | `home_unreachable` |
| 04025120876 | Kalat Ambiente S.P.A. in Liquidazione | Gestori di Pubblici Servizi | `no_home_url` |
| 04201250877 | SERVIZI IDRICI ETNEI SPA | Gestori di Pubblici Servizi | `home_unreachable` |
| 04307560872 | A.G.T. Multiservizi S.R.L. | Gestori di Pubblici Servizi | `home_unreachable` |
