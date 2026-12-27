"""Script operativi quando qualcosa va storto (#6): replica, backup sul secondario, snapshot settimanale, runner PVL L1.

Tutto in locale e in cartelle temporanee: ssh, date, git remoto e Python degli script sono sostituiti da finti.
"""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _exe(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)
    return path


def _script_root(tmp_path: Path, script: str) -> Path:
    """Un repository finto con il solo script: gli script si spostano da sé nella cartella sopra scripts/."""
    root = tmp_path / "repo"
    (root / "scripts").mkdir(parents=True)
    shutil.copy(ROOT / "scripts" / script, root / "scripts" / script)
    (root / "log").mkdir()
    (root / "lavoro").mkdir()
    return root


def _sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=60, **kw)


# --- pipeline/replica.sh ---------------------------------------------------------------------------------------------

@pytest.mark.skipif(not (shutil.which("zstd") and shutil.which("curl")), reason="servono zstd e curl")
def test_replica_stops_on_a_pack_with_the_wrong_sha256(tmp_path):
    store, dest = tmp_path / "store", tmp_path / "dest"
    (store / "packs").mkdir(parents=True)
    (store / "W").mkdir()
    (tmp_path / "data.txt").write_text("dati", encoding="utf-8")
    good = _sh(["bash", "-c", "tar -c data.txt | zstd -q > good.zst"], cwd=tmp_path)
    assert good.returncode == 0, good.stderr
    pack = (tmp_path / "good.zst").read_bytes()
    sha = hashlib.sha256(pack).hexdigest()
    (store / "W" / "manifest.json").write_text(json.dumps(
        {"units": [{"unit": "u", "packs": [{"sha256": sha, "bytes": len(pack)}]}]}), encoding="utf-8")
    served = store / "packs" / f"{sha}.tar.zst"
    # un tar.zst valido ma diverso da quello dichiarato
    (tmp_path / "data.txt").write_text("alterati", encoding="utf-8")
    _sh(["bash", "-c", f"tar -c data.txt | zstd -q > '{served}'"], cwd=tmp_path)
    cmd = ["bash", str(ROOT / "pipeline" / "replica.sh"), f"file://{store}", "W", str(dest)]
    r = _sh(cmd)
    assert r.returncode != 0 and "sha256 diverso" in r.stderr and "verificati ed estratti" not in r.stdout
    assert not (dest / "data.txt").exists()
    assert not (dest / ".packs" / served.name).exists()  # al rilancio si riscarica da zero
    served.write_bytes(pack)
    r = _sh(cmd)
    assert r.returncode == 0, r.stderr
    assert (dest / "data.txt").read_text(encoding="utf-8") == "dati"


# --- scripts/backup_secondario.sh ------------------------------------------------------------------------------------

RRSYNC = shutil.which("rrsync")
needs_rsync = pytest.mark.skipif(not (RRSYNC and shutil.which("rsync")), reason="servono rsync e rrsync")


class Backup:
    """Lo script vero con rrsync vero, dietro un ssh finto che lavora in una cartella locale."""

    def __init__(self, tmp_path: Path):
        self.root = _script_root(tmp_path, "backup_secondario.sh")
        self.remote = tmp_path / "remote"
        self.remote.mkdir()
        bin_dir = tmp_path / "bin"
        _exe(self.root / ".venv/bin/python", f'#!/bin/bash\nexec "{sys.executable}" "$@"\n')
        _exe(bin_dir / "ssh", f"""#!/bin/bash
[ -n "$FAKE_SSH_DOWN" ] && exit 255
while [ "$1" != "${{1#-}}" ]; do case "$1" in -i|-o|-l) shift 2;; *) shift;; esac; done
shift
export SSH_ORIGINAL_COMMAND="$*"
exec "{RRSYNC}" "{self.remote}"
""")
        _exe(bin_dir / "date", '#!/bin/bash\n[ "$*" = "-u +%s" ] && { echo $((FAKE_DAY * 86400)); exit; }\n'
                               'exec /usr/bin/date "$@"\n')
        self.env = dict(os.environ, HOME=str(tmp_path), PATH=f"{bin_dir}:{os.environ['PATH']}")
        (self.root / "archivio").mkdir()
        (self.root / "archivio" / "blob").write_text("prova", encoding="utf-8")
        (self.root / "lavoro" / "note.txt").write_text("nota", encoding="utf-8")
        self.db = self.root / "lavoro" / "a.sqlite"
        with sqlite3.connect(self.db) as c:
            c.execute("CREATE TABLE t(x)")
        c.close()

    def night(self, day: int, **env):
        r = _sh(["bash", str(self.root / "scripts" / "backup_secondario.sh")], env=self.env | {"FAKE_DAY": str(day)} | env)
        return r.returncode, (self.root / "log" / "backup-secondario.log").read_text(encoding="utf-8") + r.stderr

    def slot(self, day: int) -> Path:
        return self.remote / f"slot-{day % 14}"


@pytest.fixture
def backup(tmp_path):
    return Backup(tmp_path)


@needs_rsync
def test_backup_unchanged_sqlite_becomes_a_hard_link(backup):
    rc, log = backup.night(14)
    assert rc == 0, log
    assert (backup.slot(14) / "COMPLETED").exists()
    rc, log = backup.night(15)
    assert rc == 0, log
    first, second = (backup.slot(d) / "sqlite/lavoro/a.sqlite" for d in (14, 15))
    assert first.stat().st_ino == second.stat().st_ino
    with sqlite3.connect(backup.db) as c:  # una scrittura vera si copia, senza toccare la notte prima
        c.execute("INSERT INTO t VALUES (1)")
    c.close()
    rc, log = backup.night(16)
    assert rc == 0, log
    third = backup.slot(16) / "sqlite/lavoro/a.sqlite"
    assert third.stat().st_ino != second.stat().st_ino
    rows = []
    for p in (second, third):
        c = sqlite3.connect(p)
        rows.append(c.execute("SELECT count(*) FROM t").fetchone()[0])
        c.close()
    assert rows == [0, 1]


@needs_rsync
def test_backup_with_a_failed_sqlite_copy_is_not_completed(backup):
    (backup.root / "lavoro" / "broken.sqlite").write_bytes(b"non un database" * 100)
    rc, log = backup.night(14)
    assert rc != 0 and "sqlite non copiato" in log
    assert not (backup.slot(14) / "COMPLETED").exists()
    assert not (backup.root / "lavoro" / ".backup-secondario.last").exists()
    assert [p.name for p in (backup.slot(14) / "sqlite/lavoro").iterdir()] == ["a.sqlite"]  # niente file parziali


@needs_rsync
def test_backup_with_python_killed_keeps_the_old_sqlite_and_is_not_completed(backup):
    assert backup.night(14)[0] == 0
    _exe(backup.root / ".venv/bin/python", "#!/bin/bash\nexit 137\n")
    rc, log = backup.night(28)  # lo stesso slot, 14 giorni dopo
    assert rc != 0, log
    assert (backup.slot(28) / "sqlite/lavoro/a.sqlite").exists()
    assert not (backup.slot(28) / "COMPLETED").exists()


@needs_rsync
def test_backup_removes_only_the_old_marker_before_rewriting(backup):
    assert backup.night(14)[0] == 0
    # l'rsync dei dati si interrompe: la prima chiamata (il marcatore) passa, le altre no
    real = shutil.which("rsync")
    _exe(Path(backup.env["PATH"].split(":")[0]) / "rsync",
         f'#!/bin/bash\ncase "$*" in *COMPLETED*--exclude*|*--server*) exec {real} "$@";; esac\nexit 12\n')
    assert backup.night(28)[0] != 0
    assert not (backup.slot(28) / "COMPLETED").exists()
    assert (backup.slot(28) / "archivio" / "blob").exists() and (backup.slot(28) / "lavoro" / "note.txt").exists()


@needs_rsync
def test_backup_with_the_network_down_leaves_the_slot_whole(backup):
    assert backup.night(14)[0] == 0
    assert backup.night(28, FAKE_SSH_DOWN="1")[0] != 0
    assert (backup.slot(28) / "COMPLETED").exists() and (backup.slot(28) / "sqlite/lavoro/a.sqlite").exists()


# --- scripts/weekly_snapshot.sh --------------------------------------------------------------------------------------

@pytest.fixture
def snapshot_repo(tmp_path):
    """Checkout con remoto locale; snapshot.py e pytest finti (`index` riscrive SNAPSHOTS.md)."""
    root = _script_root(tmp_path, "weekly_snapshot.sh")
    store = tmp_path / "store"
    store.mkdir()
    (store / "latest.json").write_text('{"week": "2026-W01"}', encoding="utf-8")
    p = root / "scripts" / "weekly_snapshot.sh"
    text = p.read_text(encoding="utf-8")
    assert "STORE=/home/mxmap.it/snapshots/visibilita-pa\n" in text
    p.write_text(text.replace("STORE=/home/mxmap.it/snapshots/visibilita-pa\n", f"STORE={store}\n"), encoding="utf-8")
    _exe(root / ".venv/bin/python", '#!/bin/bash\n[ "$2" = index ] && echo "indice $INDEX" > SNAPSHOTS.md\nexit 0\n')
    env = dict(os.environ, MIN_FREE_GB="0", INDEX="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
               **{f"GIT_{w}_{k}": v for w in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "t"), ("EMAIL", "t@example.org"))})
    remote = tmp_path / "remote.git"

    def git(*args, cwd=root):
        r = _sh(["git", *args], cwd=cwd, env=env)
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()
    git("init", "-q", "--bare", "-b", "main", str(remote), cwd=tmp_path)
    git("init", "-q", "-b", "main")
    (root / "SNAPSHOTS.md").write_text("indice 0\n", encoding="utf-8")
    (root / "other.py").write_text("x = 1\n", encoding="utf-8")
    git("add", "SNAPSHOTS.md", "other.py")
    git("commit", "-q", "-m", "init")
    git("remote", "add", "origin", str(remote))
    git("push", "-q", "-u", "origin", "main")
    return root, remote, git, lambda **e: _sh(["bash", str(p)], env=env | e)


def test_weekly_snapshot_commits_only_the_index(snapshot_repo):
    root, _, git, weekly = snapshot_repo
    (root / "other.py").write_text("x = a metà\n", encoding="utf-8")
    git("add", "other.py")  # il lavoro di un'altra sessione, già nell'indice
    r = weekly()
    assert r.returncode == 0 and "snapshot settimanale fatto" in r.stdout, r.stdout + r.stderr
    assert git("show", "--name-only", "--format=", "origin/main") == "SNAPSHOTS.md"
    assert git("diff", "--cached", "--name-only") == "other.py"


def test_weekly_snapshot_reports_a_failed_push_and_retries_it(snapshot_repo):
    _, remote, git, weekly = snapshot_repo
    hook = _exe(remote / "hooks" / "pre-receive", "#!/bin/sh\nexit 1\n")
    r = weekly()
    assert r.returncode != 0 and "push fallito" in r.stdout and "fatto" not in r.stdout
    hook.unlink()
    r = weekly()  # SNAPSHOTS.md non cambia più, ma il commit rimasto locale si pubblica
    assert r.returncode == 0, r.stdout + r.stderr
    assert git("rev-parse", "HEAD") == git("rev-parse", "main", cwd=remote)


# --- scripts/pvl_level1.sh -------------------------------------------------------------------------------------------

def test_pvl_runner_does_not_finish_when_the_count_fails(tmp_path):
    root = _script_root(tmp_path, "pvl_level1.sh")
    # `python - <db> <che cosa>` è count(): qui viene ucciso; tutti gli altri comandi riescono
    _exe(root / ".venv/bin/python", '#!/bin/bash\n[ "$1" = - ] && exit 137\necho "$@" >> calls\nexit 0\n')
    r = _sh(["bash", str(root / "scripts" / "pvl_level1.sh"), "t"])
    assert r.returncode == 4, r.stdout + r.stderr
    assert not (root / "lavoro/pvl-level1/t.finished").exists() and not (root / "calls").exists()


def test_pvl_runner_still_finishes_a_measured_run(tmp_path):
    root = _script_root(tmp_path, "pvl_level1.sh")
    _exe(root / ".venv/bin/python", '#!/bin/bash\n[ "$1" = - ] && { [ "$3" = urls ] && echo 5 || echo 0; }\nexit 0\n')
    r = _sh(["bash", str(root / "scripts" / "pvl_level1.sh"), "t"])
    assert r.returncode == 0, r.stdout + r.stderr
    assert (root / "lavoro/pvl-level1/t.finished").exists()
