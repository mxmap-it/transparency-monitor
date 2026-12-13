# at-negative-recheck-puglia-16dcbd53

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-puglia-16dcbd53.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-puglia-16dcbd53.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 93169640757 | ISTITUTO COMPRENSIVO "QUINTO ENNIO-BATTISTI" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93173030755 | I.C."GEREMIA RE - DON LOR MILANI" | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93423300727 | ISTITUTO COMPRENSIVO - 2 C.D.'ANTENORE' - SM 'GUACCERO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 93423440721 | ISTITUTO COMPRENSIVO - 4 CD 'C. BREGANTE'- SM 'VOLTA' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 93423580724 | ISTITUTO COMPRENSIVO - 2 C.D.'G.MODUGNO'- SM 'GALILEI' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 93469270727 | Direzione Didattica Giuseppe Caiati | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 94108590715 | Istituto Tecnico Giannone Masi | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 94108600712 | Istituto Tecnico - O. Notarangelo G. Rosati | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 03706060757 | Consorzio di Gestione Area Marina Protetta Porto Cesareo | Parchi Nazionali, Consorzi e Enti Gestori di Parchi e Aree Naturali Protette | `home_unreachable` |
| 05436910722 | Consorzio per Lo Sviluppo dell'Area Conca Barese S.C. a R.L. | Societa' in Conto Economico Consolidato | `home_unreachable` |
| 00134340710 | ENTE AUTONOMO FIERA DI FOGGIA | Stazioni Appaltanti | `not_found_from_home` |
| 00830890729 | Consorzio per l'Area di Sviluppo Industriale di bari | Stazioni Appaltanti | `not_found_from_home` |
| 02462530722 | CONSTRUCTA SRL | Stazioni Appaltanti | `no_home_url` |
| 03618050755 | Associazione Istituto di Culture Mediterranee | Stazioni Appaltanti | `no_home_url` |
| 05398810753 | I.S.P.E SALENTO S.R.L. | Stazioni Appaltanti | `home_unreachable` |
| 06173050722 | CONSORZIO EDILIZIO SANT'ANNA 2 | Stazioni Appaltanti | `home_unreachable` |
| 80021690724 | PARROCCHIA SANTA MARIA VETERANA | Stazioni Appaltanti | `not_found_from_home` |
| 84004540716 | Parrocchia SS. Annunziata | Stazioni Appaltanti | `no_home_url` |
| 90018430737 | Diocesi di Castellaneta | Stazioni Appaltanti | `home_unreachable` |
| 91019980746 | COMITATO GESTIONE AMBITI TERRITORIALI DI CACCIA | Stazioni Appaltanti | `home_unreachable` |
| 92014850710 | Arcidiocesi di Manfredonia - Vieste - San Giovanni Rotondo | Stazioni Appaltanti | `not_found_from_home` |
| 93172870755 | FONDAZIONE COSIMO ED ENNIO DE GIORGI ETS | Stazioni Appaltanti | `no_home_url` |
| 96500230725 | Diocesi di Conversano-Monopoli | Stazioni Appaltanti | `home_unreachable` |
| 02514280748 | GAL ALTO SALENTO 2020 SRL | Stazioni Appaltanti Gestori di Pubblici Servizi | `home_unreachable` |
| 80005450731 | Consorzio di Bonifica Stornara e Tara | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
