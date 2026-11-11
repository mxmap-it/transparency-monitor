# Decisioni di perimetro (Fabio, 11/11/2026) — risposta alle 5 scelte di IPA-RECONCILE-2026-11-11

1. **I 6.931 fuori IPA NON si misurano nel giro pieno AT**, MA — tranne cessati e in
   liquidazione, di cui si tiene traccia — i loro dati vanno **ricostruiti**: nasce il
   sotto-progetto **indicepa-expand** (cartella `indicepa-expand/`, strumenti in
   `tools/indicepa_expand/`): database con timestamp e log delle variazioni, dashboard
   e grafici; per ogni ente fuori IPA si ricostruiscono nome, CF, indirizzo, sito web,
   sistema di posta, PEC, email — «estendere IndicePA» per tutti i campi ricostruibili,
   e quei dati si usano.
2. **Partecipate**: si tengono nel perimetro **se hanno gli stessi obblighi di
   trasparenza**. *Aggiornamento 11/11 sera (Fabio)*: estensione dei 779
   `controllo_pubblico` dal censimento MEF **approvata**, a condizione di guardare
   tutti i loro siti web e avere **altre forme di validazione** del controllo pubblico
   oltre l'autodichiarazione MEF (crawl dei siti: sezione «Società trasparente»/
   d.lgs. 33; AUSA via browser; ISTAT S13). MEF+riscontro sul sito = `confirmed`. (pubblicazioni PVL/acquisti e sezione Amministrazione trasparente).
   Base normativa: art. 2-bis d.lgs. 33/2013 — società in controllo pubblico: obblighi
   «in quanto compatibili»; società solo partecipate: obblighi limitati all'attività di
   pubblico interesse. Serve quindi una classificazione per ente (`obligation_class`),
   da ricostruire in indicepa-expand (fonti: registro ANAC partecipate, MEF).
3. **I 74 in liquidazione restano nel perimetro** (obbligo vigente finché l'ente esiste),
   marcati `in_ipa_liquidation`.
4. **I 34 `site_changed`: discovery dal sito IPA corrente**, mantenendo traccia e log
   del cambiamento: ogni run di `tools/at/ipa_reconcile.py` scrive una cartella datata
   `lavoro/at-map/ipa-reconcile-<data>/` (il log è la serie delle cartelle); il vecchio
   sito resta registrato in `perimeter.csv` (`site_changed=yes` + sito beta nell'input).
5. **Gli 842 senza sito restano dentro** con difetto `ipa_site_missing` (confermato;
   già deciso il 6/11). I loro siti vanno trovati con **ricerca tra più LLM** (le
   sessioni loggate nel browser) **e più motori di ricerca**, poi un crawling veloce di
   conferma. Questo lavoro secondario ha report, rendiconto e dashboard propri
   (dentro indicepa-expand, sezione «site discovery», estesa anche ai fuori IPA).

Regole ereditate: ≥5 s tra richieste allo stesso host; nessuna PEC/comunicazione a
terzi fino a decisione di Fabio; livelli secondo confidence-0.1 (un sito trovato da
LLM/motore è `candidate` finché il crawl di conferma non trova riscontro, che lo porta
a `measured`; `confirmed` con seconda conferma secondo la regola del tipo).
