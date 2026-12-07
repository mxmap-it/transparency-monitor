# T-002 · Ingressi alternativi quando il sito IndicePA è sbagliato, assente o superato

- **Aperto:** 7/12/2026, da T-001 (classe 1: 6 dei 10 falsi negativi AT del pilota).
- **Collegati:** ROADMAP R10.1 (ingressi mancanti dell'imbuto: URL AT già noti, URL L.190), R13.1.

## Problema

L'imbuto AT parte dal sito istituzionale di IndicePA. Quando quel sito è sbagliato non trova la sezione anche se
esiste. Casi del pilota:
- dominio diverso: `pignataropatrimonio.srl` al posto di `.it`;
- sito assente: `https://---`;
- piattaforma superata: comuninrete;
- sito di un altro ente pubblico (la Regione per un parco);
- pagina di una piattaforma di trasparenza al posto del sito della scuola.

## Proposta

1. Ingressi in più per ogni ente, provati in ordine, ciascuno registrato come percorso:
   - URL AT già noti (beta, mappa di novembre: 10.170);
   - URL della sezione dichiarato nella relazione L.190 ad ANAC;
   - host dei link ai documenti di gara (PVL);
   - dominio istituzionale ricavato dalla PEC IndicePA (es. `@pec.comune.x.it` → `comune.x.it`).
2. Ricerca web solo sul residuo (decisione aperta di Fabio sugli ingressi da ricerca).
3. Esito distinto «sito IndicePA errato» con il sito giusto trovato: è un dato utile anche per IndicePA, che il
   Monitor può segnalare.

## Verifica

I 6 enti del pilota devono passare a «trovata». Poi si rimisura la classe sui negativi di `full-2026-12`.
