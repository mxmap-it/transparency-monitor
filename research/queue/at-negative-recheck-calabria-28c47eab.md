# at-negative-recheck-calabria-28c47eab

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-calabria-28c47eab.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-calabria-28c47eab.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 91035100790 | Ambito Territoriale di Caccia Atckr2 | Enti Pubblici Non Economici | `not_found_from_home` |
| 98108420781 | Direzione regionale Musei  nazionali Calabria | Enti autonomi non presenti in IndicePA | `no_home_url` |
| 00108810805 | AZ.TERRITORIALE PER L'EDILIZIA RESIDENZIALE PUBBLICA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00122710783 | AZIENDA TERRITORIALE PER L'EDILIZIA RESIDENZIALE PUBBLICA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00138250808 | CONSORZIO PER L'AREA DI SVILUPPO INDUSTRIALE | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00348510793 | CONSORZIO PER LO SVILUPPO INDUSTRIALE DELLA PROVINCIA DI CROTONE C.S.I. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00423240795 | CONSORZIO PER LO SVILUPPO INDUSTRIALE DELLA PROVINCIA DI VIBO VALENTIA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00710280801 | 00710280801 | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02000990800 | PIANA PALMI MULTISERVIZI SPA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02213810795 | AZIENDA TERRITORIALE EDILIZIA RESIDENZIALE PUBBLICA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 03507930794 | SACAL GROUND HANDLING SOCIETA' PER AZIONI | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 82006160798 | CONSORZIO REGIONALE PER LO SVILUPPO DELLE ATTIVITA' PRODUTTIVE | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 80000490781 | Ordine della Professione di Ostetrica della Provincia di Cosenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80000570780 | Ordine degli Ingegneri della Provincia di Cosenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80004300796 | Ordine dei Medici Veterinari della Provincia di Catanzaro | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80004560795 | Ordine della Professione di Ostetrica delle Province di Catanzaro, Cosenza, Crotone e Vibo Valentia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80006950796 | Collegio dei Periti Agrari e dei Periti Agrari Laureati della Provincia di Catanzaro Crotone e Vibo Valentia | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 80007210802 | Ordine dei Medici Veterinari della Provincia di Reggio Calabria | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 80008650782 | Ordine dei Tecnici Sanitari di Radiologia Medica, delle Professioni Sanitarie Tecniche, della Riabilitazione e della Prevenzione della Provincia di Cosenza | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 82002940805 | Consiglio Notarile di Palmi | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 83002160782 | Consiglio Ordine Avvocati Castrovillari | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 90000710807 | Ordine Degli Avvocati di Locri | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `home_unreachable` |
| 91008800798 | Collegio Geometri e Geometri Laureati della Provincia di Crotone | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
| 91009780791 | Ordine Dei Dottori Agronomi e Dottori Forestali della Provincia di Crotone | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `no_home_url` |
| 92001390795 | Ordine Dottori Commercialisti Ed Esperti Contabili di Lamezia Terme | Federazioni Nazionali, Ordini, Collegi e Consigli Professionali | `not_found_from_home` |
