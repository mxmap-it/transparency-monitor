# at-negative-recheck-liguria-f14c3185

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-liguria-f14c3185.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-liguria-f14c3185.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 91070340111 | Comunita' Montana Media e Bassa Val di Vara | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 92089220096 | Comunita' Montana del Giovo | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 95125200105 | Comunita Montana Valli Stura Orba Leira in Liquidazione | Comunita' Montane e loro Consorzi e Associazioni | `no_home_url` |
| 95125270108 | Comunita' Montana Valli Genovesi Scrivia e Polcevera | Comunita' Montane e loro Consorzi e Associazioni | `home_unreachable` |
| 95125310102 | Comunita' Montana Delle Alte Valli Trebbia e Bisagno | Comunita' Montane e loro Consorzi e Associazioni | `no_home_url` |
| 82000750107 | Consorzio Bacino Imbrifero Montano dell' Entella | Consorzi di Bacino Imbrifero Montano | `home_unreachable` |
| 90025420101 | Bacino Imbrifero Montano del Trebbia | Consorzi di Bacino Imbrifero Montano | `no_home_url` |
| 01098560996 | Consorzio Intercomunale di Malsapello | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 80003840115 | Consorzio per Il Bacino di Carenaggio della Spezia | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 90009410102 | Consorzio Intercomunale di Rio Marsiglia | Consorzi tra Amministrazioni Locali | `home_unreachable` |
| 92010780093 | Consorzio Idrico Fontanazzo | Consorzi tra Amministrazioni Locali | `no_home_url` |
| 97329350587 | Fondazione Istituto Italiano di Tecnologia | Enti e Istituzioni di Ricerca Pubblici | `not_found_from_home` |
| 00082040080 | AUTOMOBILE CLUB SANREMO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 00263570103 | FINPORTO DI GENOVA SRL | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 00995320116 | INSEDIAMENTI PRODUTTIVI ANTONIANA SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01092320116 | CENTRO AGROALIMENTARE LEVANTE LIGURE E LUNIGIANA SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01131060996 | E.G.U.A. S.R.L. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01148980111 | PROMOSTUDI LA SPEZIA - FONDAZIONE DI PARTECIPAZIONE PER LA PROMOZIONE DEGLI STUDI UNIVERSITARI ALLA SPEZIA | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01154720112 | CENTRO FIERISTICO DELLA SPEZIA SRL | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01295850083 | AMAT S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01311790081 | AREA 24 S.P.A. | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 01601570995 | AZIENDA SPECIALE WORLD TRADE CENTER GENOA | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 01608700082 | UNIONE DEI COMUNI MONTANI DELLA VALLE PRINO | Enti fuori IndicePA (indicepa-expand) | `not_found_from_home` |
| 02115960995 | ATP ESERCIZIO S.R.L. | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
| 02250590995 | AGENZIA REGIONALE PER I SERVIZI EDUCATIVI E PER IL LAVORO | Enti fuori IndicePA (indicepa-expand) | `home_unreachable` |
