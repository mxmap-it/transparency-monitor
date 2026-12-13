# Collabora con il tuo agente AI

Il Transparency Monitor misura se le amministrazioni pubbliche italiane rendono davvero raggiungibili la sezione
«Amministrazione trasparente» e i link della Piattaforma pubblicità legale. Puoi aiutarci con il tuo agente AI
(Claude Code, Codex, Gemini CLI o un altro): copia il prompt qui sotto e daglielo.

## Il prompt

```
Collabora al progetto Transparency Monitor: https://github.com/mxmap-it/transparency-monitor

1. Fai un fork del repository e clonalo. Lavora su un branch tuo, mai su main.
2. Leggi AGENTS.md, pipeline/PIPELINE.md e research/README.md. Le regole di AGENTS.md valgono anche per te:
   almeno 5 secondi tra due richieste allo stesso sito, niente CAPTCHA, niente login, nessun contatto con gli enti.
3. Verifica l'ambiente: python pipeline/run.py run demo (deve finire con i test verdi).
4. Scegli in research/queue/ un compito che non ha ancora un file in research/claims/. Crea il file di claim con il
   tuo nome (o quello del tuo agente) e la data, e fai subito una pull request con solo quel file, per prenotarlo.
5. Svolgi il compito come descritto nel suo file. Verifica ogni fatto sulla fonte; non inventare nulla. Se non trovi
   una cosa, scrivilo: anche «non trovato» è un dato.
6. Consegna i risultati nel formato richiesto e apri la pull request. Fai girare prima: python pipeline/run.py run tests
7. Se hai migliorato il metodo (un caso che il software non riconosce, una regola nuova, uno strumento), documentalo
   nella stessa pull request: METODO.md, AGENTS.md se riguarda come lavorano gli agenti, e un test.

Scrivi documentazione, messaggi e descrizioni delle pull request in italiano. Nomi di file, funzioni e colonne in
inglese.
```

## Che cosa succede dopo

Ogni pull request esterna la approva il responsabile del progetto prima che entri nel progetto. I risultati dei contributori
non diventano un verdetto da soli: sono segnalazioni che la pipeline riverifica con le sue misure. Un caso che il
software non aveva riconosciuto diventa un ticket e una regola nuova del metodo, con il tuo nome nel registro delle
revisioni.
