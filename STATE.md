# STATE — punto di ripresa (visibilita-pa)

**Ultimo aggiornamento:** 2026-11-04 (agente Claude, compito «beta non funziona → esecuzione raffinata», ticket #61/#64 di analisi-spesa-ict)

## Dove sono le cose
- Repo privato: https://github.com/mxmap-it/visibilita-pa (clone locale `C:\Users\admin\Claude\visibilita-pa`).
- Server: `mxmap.it@51.158.36.151:~/visibilita-pa` (clone separato; NON tocca `~/analisi-spesa-ict`). Il server non ha
  una chiave GitHub per questo repo: il portatile fa `git push server main` (remote ssh, `receive.denyCurrentBranch=updateInstead`).
  Decisione aperta: deploy key per il server.
- Istantanea della beta (sola lettura): `~/visibilita-pa/lavoro/beta/` (stato.sqlite copiato con backup SQLite, enti.csv.gz,
  caratteri.jsonl.gz, campione-fp-2026-11.json).

## Passi
1. [fatto] Bootstrap del repo (porting di tools/trasparenza 1.1.0-beta, struttura §8, licenze, test).
2. [fatto] Diagnosi (DIAGNOSI-BETA.md, diagnosi/): `strumenti/diagnosi_beta.py campione|misura|confronta` su 223 enti; misure in
   `lavoro/diagnosi-beta/misure/<cf>.json` (ripartibile). Log `log/diagnosi-misura.log`.
   Ripresa: `cd ~/visibilita-pa && setsid nohup systemd-run --user --scope -q -p MemoryMax=6G nice -n 10 xvfb-run -a .venv/bin/python strumenti/diagnosi_beta.py misura --paralleli 6 >> log/diagnosi-misura.log 2>&1 < /dev/null &`
3. [fatto] Correzioni 1.2.0 (sonde/verifica, sonde/misura, sonde/trova, diagnosi/esito, profili/at/giro).
4. [fatto] Riesecuzione: `scripts/giro.sh` + `scripts/sorvegliante.sh`.
5. [in corso dal 4/11 16:53 UTC] Pilota sugli stessi enti (log `log/giro-2026-11-pilota.log`, cron sorvegliante ogni 30 min, si ferma da solo a `lavoro/giro-2026-11-pilota.finito`); poi `.venv/bin/python -m visibilita_pa.profili.at.giro esporta --run 2026-11-pilota` e confronto con la beta in DIAGNOSI-BETA.md §Pilota: `ELENCO=lavoro/diagnosi-beta/enti.json scripts/giro.sh 2026-11-pilota`.

## Regole
- Mai `git stash -u` o `git clean` sul server. Mai il giro completo senza il via di Fabio.
- Nessuna PEC, nessuna comunicazione a terzi.
