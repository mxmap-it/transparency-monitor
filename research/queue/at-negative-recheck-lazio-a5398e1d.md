# at-negative-recheck-lazio-a5398e1d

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lazio-a5398e1d.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lazio-a5398e1d.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 00290890607 | Consorzio per Lo Sviluppo Industriale Frosinone | Gestori di Pubblici Servizi | `home_unreachable` |
| 00410700587 | Azienda Territoriale per L'Edilizia Residenziale Pubblica del Comune di Roma | Gestori di Pubblici Servizi | `home_unreachable` |
| 00483510582 | A.T.E.R. del Comprensorio di Civitavecchia | Gestori di Pubblici Servizi | `home_unreachable` |
| 01138990575 | Acqua Pubblica Sabina S.p.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01227270590 | DAMIANI COSTRUZIONI SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01405490580 | Scuola Paritaria San Giovanni Battista | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01585570581 | Rete Ferroviaria Italiana  | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01625840606 | TRE ESSE ITALIA SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01691650566 | Sap S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 01843290592 | Latina Ambiente Spa | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02323070561 | Casa Civita Srl | Gestori di Pubblici Servizi | `no_home_url` |
| 02484620592 | IPOGEO LATINA SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02507110589 | ISTITUTO DELLE FIGLIE DI NOSTRA SIGNORA AL MONTE CALVARIO | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02520030608 | Servizi Sociali del Cassinate S.R.L. | Gestori di Pubblici Servizi | `home_unreachable` |
| 02569960582 | Pontificio Istituto Maestre Pie Filippini | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02611120599 | Azienda Speciale Vola | Gestori di Pubblici Servizi | `home_unreachable` |
| 02673660789 | Seriel Srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02747920599 | Croce Rossa Italiana - Comitato di Latina - Organizzazione di Volontariato | Gestori di Pubblici Servizi | `not_found_from_home` |
| 02877560595 | Gruppo di Azione Locale Monti Lepini | Gestori di Pubblici Servizi | `no_home_url` |
| 03218060659 | Publiservizi Srl | Gestori di Pubblici Servizi | `found_not_linked` |
| 04482271006 | Consorzio Interuniversitario Istituto Nazionale Biostrutture e Biosistemi I.N.B.B. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04599340967 | Telecom Italia Trust Technologies S.r.l. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 05043961001 | Consorzio di Bonifica Tevere e Agro Romano | Gestori di Pubblici Servizi | `not_found_from_home` |
| 05390531001 | F.P. APPALTI SRL | Gestori di Pubblici Servizi | `not_found_from_home` |
| 05848061007 | Acea Ato 2 s.p.a. | Gestori di Pubblici Servizi | `not_found_from_home` |
