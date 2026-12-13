# at-negative-recheck-sicilia-99a22c27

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

1. Prima di iniziare, crea `research/claims/at-negative-recheck-sicilia-99a22c27.md` con il tuo nome o quello del tuo agente e la data.
2. Scrivi i risultati in `research/results/at-negative-recheck-sicilia-99a22c27.csv` con le colonne `entity_id,found,at_url,home_url,how_found,body_sha256,checked_at,agent,notes`:
   `found` è `yes`, `no` o `site_down`; `how_found` dice il percorso (es. «footer della home»); `body_sha256` è lo
   sha256 della pagina trovata; `agent` è il modello o lo strumento usato.
3. Apri una pull request. Se hai trovato un caso che il software non riconosce, descrivilo nella PR: diventa un ticket
   e una regola del metodo (METODO.md).

## Enti

| entity_id (codice fiscale) | ente | tipologia | esito della ricerca del Monitor |
|---|---|---|---|
| 80005420858 | DIREZIONE DIDATTICA - 'SAN CATALDO II' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80006370862 | ISTRUZIONE SECONDARIA SUPERIORE - 'FEDERICO II' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80007120837 | DIREZIONE DIDATTICA - DIR.DID.S.TERESA RIVA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80008050876 | ISTITUTO COMPRENSIVO - IC CESARE BATTISTI CATANIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 80011980879 | ISTITUTO COMPRENSIVO - IC C.DUSMET - NICOLOSI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80013070877 | DIREZIONE DIDATTICA - CD NICOLA SPEDALIERI BRONTE | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80013160876 | DIREZIONE DIDATTICA - CD GIOVANNI XXIII -PATERNO' | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80013420874 | ISTITUTO SECONDARIO DI I GRADO - SMS D.ALIGHIERI - CATANIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `not_found_from_home` |
| 80015120829 | Istituto Secondario di Primo Grado Statale Pecoraro Antonino | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80025420821 | DIREZIONE DIDATTICA - PAEE013002 ALCIDE DE GASPERI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80034300824 | Direzione Didattica Statale Karol Wojtyla | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 80056310826 | DIREZIONE DIDATTICA - C.D. TERRASINI - D.L. MILANI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81000950865 | ISTRUZIONE SECONDARIA SUPERIORE - ALESSANDRO VOLTA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 81002260891 | Istituto d'Istruzione Superiore A. Ruiz - Augusta | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 81002330827 | DIREZIONE DIDATTICA - BAGHERIA II CIRCOLO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82002330858 | ISTITUTO TECNICO INDUSTRIALE - EMANUELE MORSELLI | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82006120818 | ISTITUTO SECONDARIO DI I GRADO - SMS 'G. MAZZINI' MARSALA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 82006240814 | ISTITUTO COMPRENSIVO - LUIGI STURZO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 82006260812 | DIREZIONE DIDATTICA - III CIRCOLO B.BONSIGNORE MAZARA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `no_home_url` |
| 83000470811 | DIREZIONE DIDATTICA - D.D.ANGELO D'AIETTI-PANTELLERIA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 83001210877 | DIREZIONE DIDATTICA - CD DON MILANI RANDAZZO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 84004640839 | ISTITUTO COMPRENSIVO - IST.COMPR. N. 1 CAPO D'ORLANDO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 87000850823 | SCUOLA PRIMARIA - TERMINI IMERESE I CIRCOLO | Istituti di Istruzione Statale di Ogni Ordine e Grado | `home_unreachable` |
| 87001110821 | ISTRUZIONE SECONDARIA SUPERIORE - IS G. UGDULENA | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
| 90007790828 | LICEO CLASSICO - LICEO GINNASIO DI STATO (F. SCADUTO) | Istituti di Istruzione Statale di Ogni Ordine e Grado | `found_from_home` |
