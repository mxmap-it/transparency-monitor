# D13 — Perimetro (controllo pubblico) e sezioni AT di uffici su altri domini

- **Stato:**
  - **(i) già deciso l'11/11.** Non si chiede: si registra come presa d'atto.
  - **(ii) da decidere.**
- **Gap:** AT-16, AT-21. **Chi applica:** W2-3 o (a) per i target, W3-5 per le regole.
- **Fonti:**
  - `decisions/perimetro-2026-11-11.md`, punto 2;
  - METODO office-aggregation-0.1, regola «sezioni AT degli uffici come risorse dell'ente; contano solo sul dominio
    dell'ente»;
  - METODO at-discovery-0.2, punto 8 «Titolare della pagina».

## (i) Enti in controllo pubblico: presa d'atto

L'11/11 sera Fabio ha **approvato** l'estensione ai 779 enti `controllo_pubblico` del censimento MEF. La condizione è
guardare i loro siti e avere altre forme di validazione oltre l'autodichiarazione: «MEF + riscontro sul sito =
`confirmed`».

La domanda del piano, «entrano nel perimetro AT?», quindi non va fatta (correzione B del critico). Si applica così:
- i `confirmed` entrano nell'universo AT e PVL del Monitor e nei target dell'imbuto o di W2-3;
- i `measured` restano fuori finché la validazione non li porta a `confirmed`.

**Numeri.**
- **Run pubblicato** `data/runs/indicepa-expand-extension-2026-11/extension.csv`: 770 `public_control_mef` inclusi,
  **405 `confirmed`** e 365 `measured` (266 senza segnali, 89 con errori, 10 con segnali).
- **Altre fonti.** STATE del 17/11 diceva 409 `confirmed`. `run.json` (run `2026-11-review`, generato il
  2026-12-01T22:10:21Z) dice: «643 enti con mappa AT fuori dal perimetro (indicepa-expand) non sono inclusi».

## Domanda

**(ii)** Le sezioni AT trovate per un **ufficio non autonomo** su un dominio diverso da quello dell'ente padre
(`office_scope = elsewhere`) contano per il verdetto AT del padre? Sono 49 risorse di 24 enti.

## Opzioni

- **A.** Sì, tutte: entrano nel verdetto del padre come le altre sezioni (regola at-map-0.2: basta una sezione viva non
  indicizzabile per la violazione).
- **B.** No, come oggi: restano elencate nella scheda dell'ente e non contano.
- **C.** Contano solo quelle che passano la validazione della pagina d'arrivo dell'imbuto (at-discovery-0.2, punti 3
  e 8): indice di una sezione AT, con il codice fiscale o il nome dell'ufficio. Le altre restano elencate.

## Proposta

**C.**
- **Ce ne sono di vere.** Alcune sono sezioni vere di uffici: le prefetture su `www1.prefettura.it` per il Ministero
  dell'Interno.
- **Altre non sono sezioni AT dell'ufficio:**
  - una scheda contratto su `sigeg.giustizia.it`;
  - una procedura su `sicopat2.provincia.tn.it`;
  - `www.anticorruzione.it/trasparenza` attribuita a un ufficio del Ministero della Giustizia;
  - due sezioni di comuni liguri su trasparenza-valutazione-merito.it attribuite alla Regione Liguria.

  Contarle tutte (A) cambierebbe il verdetto di enti per errori di attribuzione.

## Numeri

Fonte: `build/real/run.json`, run `2026-11-review`, generato il 2026-12-01T22:10:21Z. L'elenco completo è in
[`d13-office-resources-elsewhere.csv`](d13-office-resources-elsewhere.csv), una riga per risorsa: ente, stato AT
dell'ente, CF dell'ufficio, host, URL, stato ed esito della risorsa, data.

| | valore |
|---|---:|
| risorse `office_scope = elsewhere` | 49, di 24 enti |
| …in regola / non indicizzabili / bloccate ai datacenter | 40 / 4 / 5 |
| risorse con stato diverso da quello dell'ente | 16 |
| risorse di uffici sul dominio del padre (`parent_site`, contano già) | 484 |

Effetto dell'opzione A (calcolato su `run.json`): **4 enti cambiano stato**.

| ente | da | a |
|---|---|---|
| Ministero dell'Interno | in regola | violazione: prefetture bloccate ai datacenter |
| MIMIT | in regola | non indicizzabile (`trasparenza.mise.gov.it`, noindex) |
| Convitto Nazionale G.B. Vico - Chieti | non misurata | in regola |
| Comune di Carpineto della Nora | non misurata | in regola |

Con C il numero si conosce solo dopo la validazione delle 49 pagine: sono poche richieste, una per risorsa, nel
ritmo condiviso.

## Se Fabio approva

- W3-5 valida le 49 pagine con le regole dell'imbuto, applica la regola nel verdetto e aggiunge la riga di registro di
  office-aggregation.
- Per (i), W2-3 aggiunge i 405 `confirmed` ai target.
