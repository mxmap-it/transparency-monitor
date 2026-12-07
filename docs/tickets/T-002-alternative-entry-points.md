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

## Implementazione e primo giro (7/12/2026)

- **Codice.** `visibilita_pa/products/at/entry_points.py` (METODO at-entry-0.1), comando
  `discovery alt-entries`, tabella `alt_entries` in `discovery.sqlite`, test `tests/test_entry_points.py`.
  Fonti dei candidati: dominio email dell'ente in IndicePA (se usato da al più 3 enti), host di sezioni AT note
  (non piattaforme condivise), host L.190, nome del sito IndicePA corretto (`.srl` → `.it`, piattaforma tolta). Se il
  dominio non risolve si prova con `www.`. L'imbuto riparte identico dalla home alternativa; la sezione vale solo
  se passa la validazione di sempre, prova del titolare compresa.
- **Giro `alt-2026-12`** sui negativi di `full-2026-12` (not_found_from_home, home_unreachable, no_home_url):
  857 enti con almeno un candidato (su 3.427 negativi), 917 candidati provati.

| esito originale | enti con candidati | sezione trovata |
|---|---:|---:|
| nessun sito in IndicePA | 332 | 176 |
| home irraggiungibile | 228 | 99 |
| non trovata dalla home | 297 | 57 |
| **totale** | **857** | **332** (+2 trovate ma non collegate) |

| fonte del candidato | provati | sezione trovata |
|---|---:|---:|
| sezione AT già nota | 240 | 175 |
| dominio email dell'ente | 512 | 141 |
| nome del sito corretto | 165 | 16 |

- **Pilota T-001:** Pignataro Patrimonio trovata (`.srl` → `.it`); Unione Valli Astigiane: sito giusto ricavato
  (`www.unionevalliastigiane.at.it`), irraggiungibile dal server (resta a L5). BIM Sarca, Parco Lilibeo, scuole:
  nessun candidato (servono ricerca web o T-003).
- **Esempi:** Torricella in Sabina (`.ti.it` in IndicePA, sito `.ri.it`), Gairo (`.og.it` → `.nu.it`), Ripa
  Teatina e Palombaro (nessun sito in IndicePA, ricavato dall'email).
- **Da verificare a mano:** Poiana Maggiore → sezione dell'Unione dei comuni (`unionecomunibassovicentino.it`): la
  prova del titolare l'ha accettata, ma è la sezione dell'Unione, non del Comune.
- **Poi:** mappa `at-alt-2026-12` delle 334 sezioni (indicizzabilità), `tools/at/additions.py`, `make_real_data`.
  Esito pubblico distinto «sito IndicePA errato» con il sito trovato: da fare (dato utile anche per IndicePA).
