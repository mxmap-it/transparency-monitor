#!/usr/bin/env bash
# Backup notturno di lavoro/ e archivio/ sul server secondario (D14 ii, approvato da Fabio il 7/12/2026).
#
# - Destinazione: utente vpabackup@secondario, chiave ~/.ssh/id_ed25519_backup_secondario limitata a rrsync dentro
#   /home/vpabackup/visibilita-pa (nessuna shell).
# - 14 slot a rotazione (slot = giorno UTC mod 14): ogni notte si riscrive lo slot di 14 giorni prima, con hard link
#   verso lo slot del giorno precedente, quindi solo i file cambiati occupano spazio nuovo.
# - Gli sqlite si copiano con l'API di backup (copia coerente anche con un job che scrive), non file per file.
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

say "inizio slot-$SLOT (link a slot-$PREV)"
rm -rf "$STAGE" && mkdir -p "$STAGE"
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
        try:
            s = sqlite3.connect(f"file:{src}?mode=ro", uri=True, timeout=60)
            d = sqlite3.connect(dst)
            s.backup(d)
            d.close(); s.close()
            n += 1
        except sqlite3.Error as e:
            errs += 1
            print(f"sqlite non copiato: {src}: {e}")
print(f"sqlite copiati: {n}, errori: {errs}")
EOF

RSYNC_OPTS=(-a --mkpath --delete --partial --info=stats1 --bwlimit=30000 -e "$SSH")   # 30 MB/s: lascia banda alle misure
rc_all=0
for part in lavoro archivio; do
  extra=()
  [ "$part" = lavoro ] && extra=(--exclude '*.sqlite' --exclude '*.sqlite-wal' --exclude '*.sqlite-shm'
                                 --exclude '/.pytest/' --exclude 'pytest-*/' --exclude '/.backup-sqlite/'
                                 --exclude '/.backup-secondario.lock')
  rsync "${RSYNC_OPTS[@]}" "${extra[@]}" --link-dest="/slot-$PREV/$part/" "$part/" "$DEST:slot-$SLOT/$part/" >> "$LOG" 2>&1
  rc=$?
  # 23/24: file illeggibili o spariti durante la copia (cartelle di altri utenti, file temporanei): annotati, non fatali
  [ $rc -ne 0 ] && say "rsync $part rc=$rc"
  [ $rc -ne 0 ] && [ $rc -ne 23 ] && [ $rc -ne 24 ] && rc_all=$rc
done
rsync "${RSYNC_OPTS[@]}" --link-dest="/slot-$PREV/sqlite/" "$STAGE/" "$DEST:slot-$SLOT/sqlite/" >> "$LOG" 2>&1 || rc_all=$?
if [ $rc_all -eq 0 ]; then
  date -u +%FT%TZ > lavoro/.backup-secondario.tmp
  rsync -a -e "$SSH" lavoro/.backup-secondario.tmp "$DEST:slot-$SLOT/COMPLETED" >> "$LOG" 2>&1 || rc_all=$?
  [ $rc_all -eq 0 ] && mv lavoro/.backup-secondario.tmp lavoro/.backup-secondario.last
fi
rm -rf "$STAGE"
say "fine slot-$SLOT rc=$rc_all"
exit $rc_all
