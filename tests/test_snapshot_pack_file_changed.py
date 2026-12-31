"""Regressione: un file che cambia durante la scrittura del pacchetto fa fallire write_pack senza lasciare il
processo appeso (stdin di zstd aperto e thread in attesa) e senza lasciare il .part nello store."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r"""
import importlib.util, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("snapshot", sys.argv[1])
snap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snap)
orig = snap.tarinfo
# il file risulta più lungo di quanto si legge: come un file accorciato fra stat() e lettura
snap.tarinfo = lambda name, size, mode: orig(name, size + 4096, mode)
store, src = Path(sys.argv[2]), Path(sys.argv[3])
try:
    snap.write_pack(store, [("a/f.txt", src)], dry_run=False)
except OSError:
    print("failed-as-expected")
"""


def test_write_pack_fails_cleanly_when_file_shrinks(tmp_path):
    store = tmp_path / "store"
    store.mkdir()
    src = tmp_path / "f.txt"
    src.write_bytes(b"x" * 1000)
    r = subprocess.run([sys.executable, "-c", SCRIPT, str(ROOT / "tools" / "release" / "snapshot.py"), str(store),
                        str(src)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert "failed-as-expected" in r.stdout
    assert not list((store / "packs").glob("*.part"))
