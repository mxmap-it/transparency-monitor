# at-negative-recheck-sicilia-76341c3f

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sicilia-76341c3f.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sicilia-76341c3f.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 02482390842 | Gestione Commissariale del Servizio Idrico Integrato A.T.I. AG9 gia'  Girgenti Acque S.p.A. | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 02976270849 | Menfi Servizi S.R.L. | Stazioni Appaltanti Gestori di Pubblici Servizi | `not_found_from_home` |
| 03514300825 | Teatro Biondo Stabile di Palermo | Teatri Stabili ad Iniziativa Pubblica | `not_found_from_home` |
| 01102330865 | Unione di Comuni Corone Degli Erei | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 01685210856 | Unione Dei Comuni Terre di Collina | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 02328940842 | Unione Dei Comuni Terre Sicane | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 02329020842 | Unione Bovo Marina Eraclea Minoa Torre Salsa | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 02714890833 | Unione Dei Comuni Valli Dei Nebrodi | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 02715960833 | Unione di Comuni Valle del Patri | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 02740570839 | Unione Dei Comuni della Via Regia dell' Alcantara | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 05451550825 | Unione Dei Comuni Besa | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 07175610828 | UNIONE DEI COMUNI DEL CORLEONESE E DEL TORTO | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 91014680895 | Unione Dei Comuni di Francofonte e Licodie Eubea | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 91017710871 | Unione dei Comuni del Calatino | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 92014110842 | Unione Dei Comuni Alto Verdura e Gebbia | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 92075990850 | UNIONE DEI COMUNI DELL'AREA URBANA FUNZIONALE DELLA SICILIA CENTRALE | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 93092250849 | AREA URBANA FUNZIONALE DI AGRIGENTO | Unioni di Comuni e loro Consorzi e Associazioni | `no_home_url` |
| 93157140877 | Unione Dei Comuni Nebrodi Etna | Unioni di Comuni e loro Consorzi e Associazioni | `found_not_linked` |
| 93254150878 | UNIONE DEI COMUNI "AREA INTERNA ETNA-NEBRODI ALCANTARA | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 95013660832 | Unione Dei Nebrodi | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 95018960831 | Unione Comuni Vette Dei Nebrodi | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 96009910835 | Unione Dei Comuni Comprensorio di Naxos e Taormina | Unioni di Comuni e loro Consorzi e Associazioni | `not_found_from_home` |
| 96012220826 | UNIONE DEI COMUNI BASSA VALLE DEL TORTO | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 97178810822 | Unione Dei Comuni Valle del Sosio | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
| 97179020827 | Unione Dei Comuni del Corleonese | Unioni di Comuni e loro Consorzi e Associazioni | `home_unreachable` |
