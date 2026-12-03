# Whistleblowing Monitor Italia dentro transparency-monitor (decisione di Fabio, 3/12/2026)

## Testo di Fabio

> Sì, whistleblowing monitor serve portarlo dentro la piattaforma qua, e quindi poi integra quelle analisi che
> abbiamo visto e poi cancella il whistleblowing monitor come progetto a sé stante.

> No, vabbè, ma analizza tutto, importa ciò che c'è di buono, ma poi cancella tutto quanto quello che aveva fatto col
> progetto. Comunque lo facciamo alla fine della pipeline. Adesso dobbiamo solo finire bene sia amministrazione
> trasparente che PVL.

## Che cosa si fa

1. **Analisi e import.** Il progetto separato *Whistleblowing Monitor Italia* (utente Linux `wbmonitor`, repository
   `fpietrosanti/whistleblowing-monitor-italia`, ultimo commit 16/6/2026) si analizza per intero. Ciò che vale entra
   come **definizione** in `docs/WHISTLEBLOWING-DEFINIZIONI.md`, in SPECIFICA e in ROADMAP.
2. **Reimplementazione da zero.** Il blocco whistleblowing si scrive dentro questa piattaforma e riusa:
   - l'imbuto di scoperta AT;
   - il ritmo condiviso;
   - il modello degli stati e le prove;
   - le istantanee longitudinali.
3. **Archivio.** `lavoro/archive/wbmonitor-2026-12-03/`, fuori da git, con `SHA256SUMS`. Contiene:
   - storia git (`repo.bundle`);
   - database (`wbmonitor.db`, copia coerente);
   - export, etichette verificate e contatti RPCT;
   - procedure in PDF (4,1 GB).

   I 15 GB di log non sono tenuti.
4. **Cancellazione alla fine della pipeline**, non ora. Riguarda tutto ciò che il progetto ha prodotto:
   - servizio `wbmonitor.service` e blocco Caddy `test.infosecurity.ch` (solo quello verso la porta 8085);
   - cron e cartella;
   - utente Linux.

   Il repository GitHub è sull'account personale di Fabio: lo archivia o lo cancella lui. Se anche l'archivio qui
   sopra va cancellato, si chiede a Fabio in quel momento.
5. **Priorità.** Prima si finiscono bene AT e PVL. Accesso civico e whistleblowing restano definizioni e fasi future
   della ROADMAP.
