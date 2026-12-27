#!/usr/bin/env bash
# Backup notturno di lavoro/ e archivio/ sul server secondario (D14 ii, approvato da Fabio il 7/12/2026).
#
# - Destinazione: utente vpabackup@secondario, chiave ~/.ssh/id_ed25519_backup_secondario limitata a rrsync dentro
#   /home/vpabackup/visibilita-pa (nessuna shell).
# - 14 slot a rotazione (slot = giorno UTC mod 14): ogni notte si riscrive lo slot di 14 giorni prima, con hard link
#   verso lo slot del giorno precedente, quindi solo i file cambiati occupano spazio nuovo.
# - Gli sqlite si copiano con l'API di backup (copia coerente anche con un job che scrive), non file per file. La copia
#   prende la data di modifica della sorgente: senza, ogni notte sembrerebbe cambiata e non diventerebbe un hard link.
# - slot-N/COMPLETED (con la data) c'è solo se lo slot è completo: si toglie prima di riscrivere lo slot e si rimette
#   alla fine se tutto è riuscito, sqlite compresi. Uno slot senza COMPLETED può essere un misto di due notti.
# - Il backup contiene l'IP di casa (log del tunnel): resta fra i due server del progetto, mai in build/ o in git.
#
# Uso: scripts/backup_secondario.sh            (come mxmap.it)
# Ripristino: rsync -a -e "ssh -i ~/.ssh/id_ed25519_backup_secondario" vpabackup@62.210.131.177:slot-N/ <cartella>
#             gli sqlite stanno in slot-N/sqlite/<percorso originale>.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
KEY="$HOME/.ssh/id_ed25519_backup_secondario"
DEST="vpabackup@62.210.131.177"
SSH="ssh -i $KEY -o IdentitiesOnly=yes -o BatchMode=yes -o ServerAliveInterval=30"
STAGE="lavoro/.backup-sqlite"
LOG="log/backup-secondario.log"
DAY=$(( $(date -u +%s) / 86400 ))
SLOT=$(( DAY % 14 ))
PREV=$(( (DAY - 1) % 14 ))
exec 9>lavoro/.backup-secondario.lock
flock -n 9 || { echo "$(date -u +%FT%TZ) backup già in corso" >> "$LOG"; exit 0; }
say() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }

RSYNC_OPTS=(-a --mkpath --partial --info=stats1 --bwlimit=30000 -e "$SSH")   # 30 MB/s: lascia banda alle misure
rc_all=0
say "inizio slot-$SLOT (link a slot-$PREV)"
rm -rf "$STAGE" && mkdir -p "$STAGE"
# COMPLETED di 14 giorni fa: via prima di toccare lo slot (cartella ancora vuota e filtro sul solo COMPLETED: la chiave
# rrsync non ha una shell). Se non si riesce, lo slot resta com'era, intero.
rsync -r --mkpath --delete --include='/COMPLETED' --exclude='*' -e "$SSH" "$STAGE/" "$DEST:slot-$SLOT/" >> "$LOG" 2>&1
rc=$?
if [ $rc -ne 0 ]; then
  say "COMPLETED di slot-$SLOT non tolto (rsync rc=$rc): slot lasciato com'era"
  rm -rf "$STAGE"
  exit $rc
fi
.venv/bin/python - "$STAGE" >> "$LOG" 2>&1 <<'EOF'
import os, sqlite3, sys
from pathlib import Path
stage = Path(sys.argv[1])
skip = {".pytest", ".backup-sqlite"}
n = errs = 0
for root, dirs, files in os.walk("lavoro"):
    dirs[:] = [d for d in dirs if d not in skip and not d.startswith("pytest-")]
    for f in files:
        if not f.endswith(".sqlite"):
            continue
        src = Path(root) / f
        dst = stage / src
        dst.parent.mkdir(parents=True, exist_ok=True)
        part = dst.with_name(dst.name + ".partial")  # il nome buono arriva solo a copia finita
        s = d = None
        try:
            # data presa prima della copia: se qualcuno scrive nel frattempo, la notte dopo il file risulta cambiato
            wal = Path(f"{src}-wal")
            mtime = src.stat().st_mtime_ns
            if wal.exists() and wal.stat().st_size:
                mtime = max(mtime, wal.stat().st_mtime_ns)
            s = sqlite3.connect(f"file:{src}?mode=ro", uri=True, timeout=60)
            d = sqlite3.connect(part)
            s.backup(d)
            d.close(); s.close()
            os.utime(part, ns=(mtime, mtime))
            os.replace(part, dst)
            n += 1
        except (sqlite3.Error, OSError) as e:
            for c in (d, s):
                if c is not None:
                    c.close()
            part.unlink(missing_ok=True)
            if not src.exists():
                print(f"sqlite sparito durante la copia: {src}")
                continue
            errs += 1
            print(f"sqlite non copiato: {src}: {e}")
print(f"sqlite copiati: {n}, errori: {errs}")
sys.exit(1 if errs or not n else 0)
EOF
py_rc=$?

for part in lavoro archivio; do
  extra=()
  [ "$part" = lavoro ] && extra=(--exclude '*.sqlite' --exclude '*.sqlite-wal' --exclude '*.sqlite-shm'
                                 --exclude '/.pytest/' --exclude 'pytest-*/' --exclude '/.backup-sqlite/'
                                 --exclude '/.backup-secondario.lock')
  rsync "${RSYNC_OPTS[@]}" --delete "${extra[@]}" --link-dest="/slot-$PREV/$part/" "$part/" "$DEST:slot-$SLOT/$part/" >> "$LOG" 2>&1
  rc=$?
  # 23/24: file illeggibili o spariti durante la copia (cartelle di altri utenti, file temporanei): annotati, non fatali
  [ $rc -ne 0 ] && say "rsync $part rc=$rc"
  [ $rc -ne 0 ] && [ $rc -ne 23 ] && [ $rc -ne 24 ] && rc_all=$rc
done
# copia degli sqlite incompleta (errori, nessun file, Python ucciso): si mandano quelli riusciti senza cancellare gli
# altri dallo slot, e lo slot non è completo
sqlite_opts=(--delete)
if [ $py_rc -ne 0 ]; then
  say "copia degli sqlite incompleta (python rc=$py_rc): slot-$SLOT non sarà COMPLETED"
  sqlite_opts=(--exclude '*.partial*')
  rc_all=1
fi
rsync "${RSYNC_OPTS[@]}" "${sqlite_opts[@]}" --link-dest="/slot-$PREV/sqlite/" "$STAGE/" "$DEST:slot-$SLOT/sqlite/" >> "$LOG" 2>&1 || rc_all=$?
if [ $rc_all -eq 0 ]; then
  date -u +%FT%TZ > lavoro/.backup-secondario.tmp
  rsync -a -e "$SSH" lavoro/.backup-secondario.tmp "$DEST:slot-$SLOT/COMPLETED" >> "$LOG" 2>&1 || rc_all=$?
  [ $rc_all -eq 0 ] && mv lavoro/.backup-secondario.tmp lavoro/.backup-secondario.last
fi
rm -rf "$STAGE"
say "fine slot-$SLOT rc=$rc_all"
exit $rc_all
