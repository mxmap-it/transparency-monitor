# Pipeline del Transparency Monitor

Ogni passo del Monitor è uno **stadio** dichiarato in [`stages.json`](stages.json): che cosa legge, che cosa scrive,
se usa la rete, se si può riprendere. [`run.py`](run.py) li esegue uno per uno o a gruppi, e registra ogni esecuzione
in `log/pipeline-runs.jsonl`.

```
python pipeline/run.py list                 # tutti gli stadi
python pipeline/run.py run demo             # da zero, offline, su dati finti: dati → sito → test
python pipeline/run.py run tests            # solo i test
python pipeline/run.py show at-map          # ingressi, uscite, comando di uno stadio
python pipeline/run.py run at-map --network --set run=mio-run --set entities=enti.json
```

## Gli stadi

| stadio | che cosa fa | rete | ingressi pubblici |
|---|---|---|---|
| `demo-data` | dati finti realistici e deterministici | no | sì |
| `demo-site` | il sito del Monitor sui dati finti | no | sì |
| `tests` | tutti i test | no | sì |
| `perimeter` | IndicePA, stazioni appaltanti ANAC, imbuto di indicepa-expand | sì | no |
| `at-discovery` | trova la sezione «Amministrazione trasparente» dalla home (L0-L5) | sì | no |
| `at-map` | raggiungibilità, indicizzabilità e struttura delle sezioni AT | sì | no |
| `pvl-level1` | i link dei CIG nella Piattaforma pubblicità legale; KO solo dopo 3 giorni | sì | no |
| `residential-countercheck` | ricontrolla da una linea di casa i KO visti dal server | sì | no |
| `real-data` | i dati del Monitor (`build/real/run.json`) | no | no |
| `real-site` | il sito pubblico | no | no |
| `release-export` | l'export dei run per il rilascio dei dati | no | no |
| `research-queue` | la coda di lavoro per i contributori ([`research/`](../research/)) | no | no |
| `snapshot` | snapshot settimanale pubblico di tutti i dati, prove comprese | no | no |

«Ingressi pubblici: no» vuol dire che lo stadio legge `lavoro/` del server. Ogni domenica tutti i dati, prove
comprese, escono in uno snapshot pubblico ([SNAPSHOTS.md](../SNAPSHOTS.md)): `replica.sh` li scarica e li verifica, e
da lì si rifanno anche gli stadi reali.

## Il contratto di ogni stadio

1. **Ingressi e uscite dichiarati** in `stages.json`. Uno stadio nuovo o cambiato aggiorna il file nella stessa PR.
2. **Ripetibile e riprendibile:** stessi ingressi, stesse uscite; un lavoro interrotto riparte da dove era.
3. **Provenienza per riga:** ogni misura porta metodo e versione, ora, origine (mai l'IP di casa) e sha256 della
   risposta.
4. **I fallimenti sono dati:** un errore di rete o un sito che non risponde si registra con il suo tipo, mai si scarta.
5. **Rete educata:** almeno 5 s tra due richieste allo stesso host; niente CAPTCHA, niente login, nessuna
   impersonazione di Googlebot, Bingbot o crawler AI.
6. **Nessun dato non pubblico:** niente IP di casa, chiavi o password. I nomi dei RUP sono dati pubblici.
7. **Si documenta mentre si fa:** un cambio di misura arriva con METODO.md e una riga nel registro delle revisioni.
