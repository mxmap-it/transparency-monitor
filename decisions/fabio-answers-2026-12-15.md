# Risposta di Fabio del 15/12/2026: livello dei difetti del link PVL (T-008 R15)

**Domanda.** I link PVL che non possono portare a un host accessibile (scritto male, host interno, refuso dell'host,
dominio .gov.it scaduto) si leggono dal testo del link, senza rete. Erano di livello «misurato» e il sito li mostrava
come «candidati». Opzioni: A confermati; B candidati fino alla verifica partecipata; C confermati solo i casi
deterministici, gli altri con la prova DNS.

**Risposta (testuale).**
> No, allora, se l'host non è accessibile, significa che non è possibile fare un controllo automatizzato della
> trasparenza e quindi è una violazione. Dopodiché la nostra intelligenza ci porta a indicare quale sia la
> motivazione della violazione.

**Applicazione.** `confidence-0.3`: gli esiti `invalid_link_host` e `invalid_link_syntax` sono di livello
`confirmed`. Il tipo (`invalid_link_malformed`, `invalid_link_internal_host`, `invalid_link_host_typo`,
`invalid_link_legacy_govit`) resta e dice la motivazione. Riga nel Registro di METODO.
