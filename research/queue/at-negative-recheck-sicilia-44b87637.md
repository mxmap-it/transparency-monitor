# at-negative-recheck-sicilia-44b87637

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sicilia-44b87637.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sicilia-44b87637.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 04323210874 | ETNA HITECH (EHT) S.C.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 04760390874 | CATERING SRL | Gestori di Pubblici Servizi | `home_unreachable` |
| 05036060829 | CONSORZIO STABILE OLIMPO | Gestori di Pubblici Servizi | `home_unreachable` |
| 05158460823 | Palermo Ambiente Spa in Liquidazione | Gestori di Pubblici Servizi | `home_unreachable` |
| 05159940823 | Servizi Comunali Integrati R.S.U. S.P.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 05160520820 | Ecologia e Ambiente | Gestori di Pubblici Servizi | `no_home_url` |
| 05161250823 | Alte Madonie Ambiente Spa in Liquidazione | Gestori di Pubblici Servizi | `home_unreachable` |
| 05402120876 | COOPERATIVA SOCIALE LA QUERCIA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 05574300280 | GAN ENERGIA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 07213240828 | ALTA SOCIETA' COOPERATIVA | Gestori di Pubblici Servizi | `no_home_url` |
| 80002710848 | Voltano S.P.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 91020830872 | GAL Kalat Società Consortile a Responsabilità Limitata | Gestori di Pubblici Servizi | `not_found_from_home` |
| 93081740818 | ITS PER LE NUOVE TECNOLOGIE PER IL MADE IN ITALY EMPORIUM DEL GOLFO | Gestori di Pubblici Servizi | `not_found_from_home` |
| 96038900823 | Mood & Progress | Gestori di Pubblici Servizi | `home_unreachable` |
| 97342510829 | FONDAZIONE ITS INFMOB PMO | Gestori di Pubblici Servizi | `home_unreachable` |
| 00290250810 | ISTRUZIONE SECONDARIA SUPERIORE - 'A. DAMIANI' MARSALA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80002010892 | II ISTITUTO COMPRENSIVO STATALE A.MANZONI - D.DOLCI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80002230896 | ISTITUTO COMPRENSIVO - IV I.C. 'QUASIMODO' FLORIDIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80002470898 | ISTITUTO COMPRENSIVO - IV I.C. 'G. VERGA' SIRACUSA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80003070887 | Circolo Didattico Palazzello | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80003340819 | DIREZIONE DIDATTICA - CD SAN GIOVANNI BOSCO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_not_linked` |
| 80003700814 | ISTITUTO SECONDARIO DI I GRADO - S.M.S 'A.DE STEFANO' ERICE C.S. | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80004540854 | ISTITUTO COMPRENSIVO - 'FILIPPO PUGLISI' SERRADIFALCO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80004820850 | ISTITUTO SUPERIORE - I.I.S.S. 'S. MOTTURA' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80004930840 | ISTITUTO COMPRENSIVO - IC A.MANZONI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
