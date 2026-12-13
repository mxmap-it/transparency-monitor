# at-negative-recheck-trentino-alto-adige-c42a91f0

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-trentino-alto-adige-c42a91f0.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-trentino-alto-adige-c42a91f0.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 86003270229 | Asuc di Agrone | Altri Enti Locali | `no_home_url` |
| 86003290227 | Asuc di Cologna | Altri Enti Locali | `home_unreachable` |
| 86003310223 | Asuc di Por | Altri Enti Locali | `no_home_url` |
| 86003330221 | Asuc di Strada | Altri Enti Locali | `no_home_url` |
| 86004870225 | Amministrazione Separata Usi Civici di Favrio | Altri Enti Locali | `home_unreachable` |
| 86005400220 | Amministrazione Separata Usi Civici Fiave' | Altri Enti Locali | `no_home_url` |
| 86005410229 | AMMINISTRAZIONE SEPARATA USI CIVICI DI STUMIAGA | Altri Enti Locali | `no_home_url` |
| 91061100219 | Centro di formazione professionale Silandro - Berufsbildungszentrum Schlanders | Altri Enti Locali | `home_unreachable` |
| 91061170212 | Scuola Professionale per L'Economia Domestica e Agroalimentare Corces e Scuola Professionale per L'Agricoltura Fuerstenburg Con Sede a Burgusio | Altri Enti Locali | `no_home_url` |
| 92007140210 | Amministrazione Separata Beni Uso Civico San Cassiano | Altri Enti Locali | `not_found_from_home` |
| 92007150219 | Amministrazione Separata B.U.C. La Villa | Altri Enti Locali | `not_found_from_home` |
| 92024380229 | Asuc di Brez | Altri Enti Locali | `not_found_from_home` |
| 92024580224 | ASUC TUENNO | Altri Enti Locali | `no_home_url` |
| 92024590223 | ASUC CASTELFONDO | Altri Enti Locali | `no_home_url` |
| 92024600220 | ASUC CLOZ | Altri Enti Locali | `no_home_url` |
| 92059880218 | Centro di formazione professionale Christian Josef Tschuggmall Bressanone | Altri Enti Locali | `not_found_from_home` |
| 94134700213 | Scuola Professionali per L'Economia Domestica e Agroalimentare Asiago Ed Egna Con Sede a Bolzano | Altri Enti Locali | `not_found_from_home` |
| 95015170228 | Asuc di Dasindo | Altri Enti Locali | `found_not_linked` |
| 96112770225 | Asuc Faedo | Altri Enti Locali | `no_home_url` |
| 96117940229 | A.S.U.C. Terlago | Altri Enti Locali | `no_home_url` |
| 82003750211 | Azienda Pubblica di Servizi alla Persona Fondazione San Nicolo | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 82008390211 | Residenza per Anziani Lagundo Mathias Ladurner Apsp | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 92012250210 | Residenza per Anziani San Candido | Aziende Pubbliche di Servizi alla Persona | `not_found_from_home` |
| 02328850215 | Consorzio-azienda Lasa Sluderno | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 02817310218 | Residenze per Anziani Sternguet e St. Benedikt | Consorzi tra Amministrazioni Locali | `not_found_from_home` |
