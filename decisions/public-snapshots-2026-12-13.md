# Dati di partenza pubblici: snapshot periodici per rifare tutto altrove (13/12/2026)

**Decisione di Fabio (13/12):** «i dati di partenza devono essere resi pubblici». Se ci sono problemi di spazio o di
aggiornamento nel tempo si trova una soluzione: per esempio, insieme al progetto principale (analisi-spesa-ict), una
pipeline che crea archivi snapshot settimanali o mensili, per replicare tutto sul proprio server.

## Quanto pesano

Ingressi di `tools/make_real_data.py` misurati il 13/12: **6,8 GB** non compressi.

| ingresso | dimensione | provenienza |
|---|---:|---|
| `lavoro/at-discovery/` (imbuto AT, con le prove) | 4,7 GB | questo progetto |
| `link_cig.csv` (i link dei CIG) | 1,2 GB | analisi-spesa-ict |
| `level1.csv` (PVL livello 1, novembre) | 0,34 GB | questo progetto |
| ricontrolli e mappa AT (sqlite) | 0,47 GB | questo progetto |
| tutto il resto (IndicePA, perimetro, esenzioni, TLS…) | < 0,2 GB | entrambi |

Sono CSV, JSONL e sqlite: compressi con zstd valgono probabilmente 1-1,5 GB. È da misurare.

## Proposta

1. **Snapshot mensile completo** di tutti gli ingressi della pipeline (questo progetto e analisi-spesa-ict), pubblicato
   come **release GitHub** `inputs-AAAA-MM`:
   - archivi `tar.zst` divisi sotto i 2 GB per file, il limite di GitHub;
   - un `manifest.json` con sha256, dimensione, stadio che produce ogni file e stadio che lo legge, versione del metodo
     e commit del codice.

   Stesso schema del rilascio mensile di IndicePA arricchito, che già usa le release GitHub.
2. **Snapshot settimanale leggero**: solo i file cambiati dall'ultimo snapshot (manifest con rimando al mensile). Chi
   replica scarica il mensile e poi i settimanali.
3. **Comando di replica:** `python pipeline/run.py fetch-inputs --snapshot AAAA-MM` scarica, verifica gli sha256 e
   mette i file dove la pipeline li cerca. Poi `run real-offline` rifà dati, sito e rilascio, identici ai nostri.
4. **Pulizia prima della pubblicazione**, nello stesso stadio e con un test:
   - via l'IP di uscita di casa (`exit_ip`) e i dettagli del tunnel;
   - via chiavi e password.

   Tutto il resto esce originale, nomi dei RUP compresi.
5. **Pipeline comune con analisi-spesa-ict:** un solo formato di manifest e un solo comando di snapshot, usato dai due
   progetti. Ognuno pubblica i propri file nella propria release e il manifest rimanda all'altra.
6. **Pianificazione:** lo snapshot mensile parte dopo ogni rilascio del Monitor, quello settimanale la domenica. Sono
   cron nuovi: servono il tuo ok e una riga nel watchdog.

## Da decidere

- **S-1.** Snapshot mensile completo più settimanale leggero, sulle release GitHub: va bene? In alternativa si usa
  Zenodo, che dà un DOI e accetta file fino a 50 GB, ma con tempi di caricamento più lunghi.
- **S-2.** Comprese le prove (corpi delle pagine, tracce curl)? Sono la parte grossa ma permettono di riverificare ogni
  verdetto senza rifare le richieste.
- **S-3.** Ok ai due cron (mensile e settimanale) quando lo strumento è pronto?

## Decisioni di Fabio (13/12, seconda risposta)

- Snapshot **settimanale** e **completo, prove comprese**; sul nostro server (lo spazio non è un problema), con il
  link della settimana e i comandi di replica pubblicati su GitHub (`SNAPSHOTS.md`).
- Lo stesso snapshot deve esistere per tutti i progetti su sovranità digitale, accesso civico, dati pubblici, PVL,
  open source. Si parte pezzo per pezzo, per provarlo e replicarlo; poi si valuta un meta progetto che scarica e
  replica tutto.
- Ok ai cron (S-3).

Fatto: `tools/release/snapshot.py` (build, verify con controllo dell'IP di casa, gc, index), `pipeline/snapshot.json`,
`pipeline/replica.sh`, `scripts/weekly_snapshot.sh` (domenica 03:30, si ferma sotto 25 GB liberi, tiene 3 settimane),
store `/home/mxmap.it/snapshots/visibilita-pa` servito da `/snapshots/`.
