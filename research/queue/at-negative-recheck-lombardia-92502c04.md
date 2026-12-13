# at-negative-recheck-lombardia-92502c04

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-lombardia-92502c04.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-lombardia-92502c04.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 01843250208 | S.I.S.A.M. S.P.A. | Stazioni Appaltanti | `home_unreachable` |
| 02197250208 | SERVIZIO IDRICO INTEGRATO COMUNI ALTO MANTOVANO - S.I.C.A.M.  S.R.L. | Stazioni Appaltanti | `home_unreachable` |
| 02229310186 | ASMia S.r.l. | Stazioni Appaltanti | `not_found_from_home` |
| 02388300200 | SISAM SERVIZI S.R.L. | Stazioni Appaltanti | `home_unreachable` |
| 02426270126 | STUDIO TECNICO CASTELLI S.R.L. | Stazioni Appaltanti | `not_found_from_home` |
| 02478220185 | ASMare S.r.l. | Stazioni Appaltanti | `not_found_from_home` |
| 02666710161 | P. RADICI NUOTO ASD | Stazioni Appaltanti | `not_found_from_home` |
| 02775550151 | Euromilano S.p.A. | Stazioni Appaltanti | `not_found_from_home` |
| 03243120122 | Comitato Organizzatore dei Campionati Internazionali di Canottaggio Varese  | Stazioni Appaltanti | `home_unreachable` |
| 04175700964 | FONDAZIONE ISTITUTO NAZIONALE DI GENETICA MOLECOLARE - INGM | Stazioni Appaltanti | `no_home_url` |
| 04501620969 | Edison Stoccaggio S.p.A.  | Stazioni Appaltanti | `not_found_from_home` |
| 04513630964 | Società Gasdotti Italia S.p.A. | Stazioni Appaltanti | `not_found_from_home` |
| 05808340961 | Casa dei Musicisti | Stazioni Appaltanti | `no_home_url` |
| 06369340150 | federazione italiana surfing sci nautico wakeboard | Stazioni Appaltanti | `not_found_from_home` |
| 09613991000 | Ecomisile S.r.l. | Stazioni Appaltanti | `no_home_url` |
| 10929120961 | Polisportiva Politecnico di Milano Societa Sportiva Dilettantistica Arl | Stazioni Appaltanti | `not_found_from_home` |
| 11670850152 | Azienda Speciale Servizi alla Persona | Stazioni Appaltanti | `no_home_url` |
| 11699500010 | Progroup Board S.r.l. | Stazioni Appaltanti | `no_home_url` |
| 11962140015 | IMMOBILIARE DI RHO SRL | Stazioni Appaltanti | `no_home_url` |
| 12451810969 | MUSA S.C.A.R.L. | Stazioni Appaltanti | `no_home_url` |
| 12561010153 | Technologies for Water Services S.p.A. | Stazioni Appaltanti | `home_unreachable` |
| 80001530197 | Naviglio della città di Cremona | Stazioni Appaltanti | `home_unreachable` |
| 80051650150 | CASA DI RIPOSO PER MUSICISTI FONDAZIONE GIUSEPPE VERDI - ETS | Stazioni Appaltanti | `not_found_from_home` |
| 92003730196 | AMBITO TERRITORIALE CACCIA N. 5 | Stazioni Appaltanti | `home_unreachable` |
| 92087600133 | FONDAZIONE TEARTE LECCO | Stazioni Appaltanti | `no_home_url` |
