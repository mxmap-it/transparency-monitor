# at-negative-recheck-lombardia-ebed351f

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lombardia-ebed351f.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lombardia-ebed351f.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 06526120156 | STUDIO RADIOLOGICO BERNASCONI S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 08162460151 | Ferrovie Nord Milano Autoservizi S.p.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 08548450967 | RISTOSERVICE SRL | Gestori di Pubblici Servizi | `no_home_url` |
| 08591770964 | STITUTO TECNICO SUPERIORE LOMBARDO PER LE NUOVE TECNOLOGIE MECCA NICHE E MECCATRONICHE | Gestori di Pubblici Servizi | `not_found_from_home` |
| 09447270159 | Istituto Marangoni S.R.L. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 10090520155 | Corpo Nazionale Soccorso Alpino e Speleologico | Gestori di Pubblici Servizi | `not_found_from_home` |
| 10179110969 | A.S.M. Farmacie Comunali Garbagnate Milanese S.R.L. | Gestori di Pubblici Servizi | `home_unreachable` |
| 10319040969 | Stat Servizi Srl | Gestori di Pubblici Servizi | `not_found_from_home` |
| 12225460968 | ITS ACADEMY LEADING GENERATION | Gestori di Pubblici Servizi | `not_found_from_home` |
| 12299030150 | SOFTline SRL | Gestori di Pubblici Servizi | `home_unreachable` |
| 12708570150 | TradeLab S.p.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 13226890153 | Milano Ristorazione | Gestori di Pubblici Servizi | `not_found_from_home` |
| 80003550144 | Societa' per L'Ecologia e L'Ambiente Spa | Gestori di Pubblici Servizi | `not_found_from_home` |
| 81001370204 | Azienda di Servizi alla Persona Casa Leandra di Canneto Sull' Oglio | Gestori di Pubblici Servizi | `home_unreachable` |
| 81004970133 | Sud Seveso Servizi S.P.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 83001860184 | C.L.I.R. S.P.A. | Gestori di Pubblici Servizi | `not_found_from_home` |
| 90014040209 | Ambito territoriale di caccia n. 5 mantova | Gestori di Pubblici Servizi | `not_found_from_home` |
| 91000720135 | Valbe Servizi S.P.A. | Gestori di Pubblici Servizi | `home_unreachable` |
| 91006990203 | AMBITO TERRITORIALE DI CACCIA MN3 | Gestori di Pubblici Servizi | `not_found_from_home` |
| 92030030131 | AUSER LEUCUM ODV-ETS | Gestori di Pubblici Servizi | `home_unreachable` |
| 92560530153 | FONDAZIONE ISTITUTO TECNICO SUPERIORE PER LE NUOVE TECNOLOGIE PER IL MADE IN ITALY LA FILIERA AGROALIMENTARE RISORSA PER LO SVILUPPO DELLA LOMBARDIA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 93018610209 | AMBITO TERRITORIALE DI CACCIA 6 MANTOVA | Gestori di Pubblici Servizi | `not_found_from_home` |
| 93028760143 | FONDAZIONE ISTITUTO TECNICO SUPERIORE PER L'INNOVAZIONE DEL SISTEMA AGROALIMENTARE | Gestori di Pubblici Servizi | `not_found_from_home` |
| 93041350203 | AMBITO TERRITORIALE DI CACCIA DI MANTOVA N. 4 | Gestori di Pubblici Servizi | `not_found_from_home` |
| 95186040168 | FONDAZIONE ISTITUTO TECNICO SUPERIORE PER LE NUOVE TECNOLOGIE PER IL MADE IN ITALY - JOBSACADEMY | Gestori di Pubblici Servizi | `not_found_from_home` |
