# Snapshot settimanali dei dati

Ogni domenica il progetto pubblica uno snapshot **completo** dei suoi dati, prove comprese: chiunque può scaricarlo e
rifare tutto sul proprio server (decisione di Fabio, 13/12/2026). Unica pulizia: l'IP di uscita della linea di casa
usata per le controprove. Lo snapshot si fa con `tools/release/snapshot.py`, la configurazione è
`pipeline/snapshot.json`, la pipeline è descritta in [pipeline/PIPELINE.md](pipeline/PIPELINE.md).

## Replica dell'ultima settimana

```
curl -fsSLO https://visibilita.51-158-36-151.sslip.io/snapshots/visibilita-pa/replica.sh
bash replica.sh https://visibilita.51-158-36-151.sslip.io/snapshots/visibilita-pa 2026-W52 ./visibilita-pa
```

Lo script scarica il manifest e i pacchetti, verifica lo sha256 di ognuno ed estrae i file al loro posto; si può
interrompere e riprendere. Servono curl, sha256sum, zstd, tar e python3.

## Settimane disponibili

| settimana | creato | dimensione | pacchetti | commit del codice | file |
|---|---|---:|---:|---|---|
| 2026-W52 | 2026-12-27 | 24.54 GB | 66 | `4a77252c48` | [manifest](https://visibilita.51-158-36-151.sslip.io/snapshots/visibilita-pa/2026-W52/manifest.json) · [replica](https://visibilita.51-158-36-151.sslip.io/snapshots/visibilita-pa/2026-W52/REPLICA.md) |
| 2026-W51 | 2026-12-20 | 24.54 GB | 66 | `e3835bf794` | [manifest](https://visibilita.51-158-36-151.sslip.io/snapshots/visibilita-pa/2026-W51/manifest.json) · [replica](https://visibilita.51-158-36-151.sslip.io/snapshots/visibilita-pa/2026-W51/REPLICA.md) |
| 2026-W50 | 2026-12-13 | 24.34 GB | 64 | `40ccaa2e4e` | [manifest](https://visibilita.51-158-36-151.sslip.io/snapshots/visibilita-pa/2026-W50/manifest.json) · [replica](https://visibilita.51-158-36-151.sslip.io/snapshots/visibilita-pa/2026-W50/REPLICA.md) |

Si tengono le ultime settimane; i pacchetti che non cambiano sono condivisi, quindi una settimana nuova occupa solo
quello che è cambiato.
