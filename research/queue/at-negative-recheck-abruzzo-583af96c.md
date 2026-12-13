# at-negative-recheck-abruzzo-583af96c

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-abruzzo-583af96c.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-abruzzo-583af96c.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 02470400686 | AGENZIA REGIONALE ABRUZZO LAVORO | Agenzie ed Enti Regionali del Lavoro | `no_home_url` |
| 93034710660 | AMMINISTRAZIONE SEPARATA DEI BENI DI USO CIVICO DI FORCELLA | Altri Enti Locali | `not_found_from_home` |
| 82005720675 | Asilo Infantile S. Giuseppe | Aziende Pubbliche di Servizi alla Persona | `home_unreachable` |
| 02307130696 | Azienda Sanitaria Locale 2 Lanciano Vasto Chieti | Aziende Sanitarie Locali | `found_from_home` |
| 80002950675 | Unione Regionale Delle Camere di Commercio, Industria, Artigianato e Agricoltura dell'Abruzzo | Camere di Commercio, Industria, Artigianato e Agricoltura e loro Unioni Regionali | `home_unreachable` |
| 95285270633 | Commissario Straordinario per La Sicurezza del Sistema Idrico del Gran Sasso | Commissari Straordinari Governativi | `not_found_from_home` |
| 00180400665 | Comune di Cansano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00183860667 | Comune di Scoppito | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00229630686 | Comune di Vicoli | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00230170698 | Comune di Lettopalena | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 00230400681 | Comune di Picciano | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 81002080695 | COMUNE DI VILLA SANTA MARIA | Comuni e loro Consorzi e Associazioni | `found_not_linked` |
| 82000570661 | Comune di Alfedena | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 82001560679 | Comune di Colonnella | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 91014970692 | Consorzio "Il Cammino della Pace" | Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 91030340672 | Azienda Speciale Consortile Ambito Sociale Tordino | Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 01844270668 | Comunita Montana Montagna di L'Aquila | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 80001740697 | Comunita' Montana Maielletta Zona P | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 80005270675 | Comunita' Montana Gran Sasso | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 80007730676 | Comunita Montana del Vomano Fino Piomba | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 81002050698 | Comunita' Montana Aventino Medio Sangro Zona Q | Comunita' Montane e loro Consorzi e Associazioni | `not_found_from_home` |
| 82001670668 | Comunita' Montana Alto Sangro e Altopiano Delle Cinquemiglia | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 90030030697 | Comunita Montana Montagna Sangro Vastese | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 91111300686 | Comunita' Montana Montagna Pescarese | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 80002490672 | Consorzio BIM Vomano Tordino di Teramo | Consorzi di Bacino Imbrifero Montano | `not_found_from_home` |
