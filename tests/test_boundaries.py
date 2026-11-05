"""Test dei confini fra pacchetti (R0.5): vieta gli import fuori dai contratti (SPECIFICA, ANALISI §8).

Regola: ogni pacchetto può importare, dentro `visibilita_pa`, solo i prefissi elencati in ALLOWED.
Le ECCEZIONI sono debiti di migrazione dichiarati: si tolgono, mai se ne aggiungono senza decisione.
"""
import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ROOT = Path(__file__).resolve().parents[1] / "visibilita_pa"
PKG = "visibilita_pa"

ALLOWED = {
    "core": {"core"},
    "registry": {"core", "registry"},
    # nucleo/ e profili/ contengono SOLO alias di compatibilità verso i percorsi inglesi (R0.5, 6/11):
    # possono puntare ovunque, ma nessun modulo nuovo deve importarli (test_nessuno_importa_gli_alias)
    "nucleo": {"core", "registry", "products", "nucleo"},
    "profili": {"core", "registry", "products", "profili"},
    "products": {"core", "registry", "products"},
    "campaigns": {"core", "registry", "products", "campaigns"},
    "dashboards": {"core", "registry", "products", "campaigns", "dashboards"},
    "reindexer": {"core", "reindexer"},
}

# debiti di migrazione dichiarati: (modulo, import) -> motivo. Il 6/11 sono stati tutti pagati
# spostando i moduli (robots in core, export e pec in products/at, comune in core/common).
EXCEPTIONS: dict = {}


def _imports(tree):
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            yield from (a.name for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            yield n.module


def test_confini_fra_pacchetti():
    errori = []
    for f in sorted(ROOT.rglob("*.py")):
        rel = f.relative_to(ROOT).as_posix()
        top = rel.split("/")[0]
        if top not in ALLOWED:
            continue
        for mod in _imports(ast.parse(f.read_text(encoding="utf-8"))):
            if not mod.startswith(PKG):
                continue
            parti = mod.split(".")
            dest = parti[1] if len(parti) > 1 else ""
            if dest and dest not in ALLOWED[top] and (rel, mod) not in EXCEPTIONS:
                errori.append(f"{rel}: import {mod} (consentiti: {sorted(ALLOWED[top])})")
    assert not errori, "\n".join(errori)


def test_eccezioni_ancora_necessarie():
    """Un'eccezione che non serve più va tolta: il debito non deve sopravvivere alla migrazione."""
    for (rel, mod) in EXCEPTIONS:
        f = ROOT / rel
        assert f.exists(), f"{rel}: il file dell'eccezione non esiste più"
        assert any(m == mod or m.startswith(mod + ".") for m in _imports(ast.parse(f.read_text(encoding="utf-8")))), \
            f"{rel}: l'eccezione per {mod} non serve più, toglierla"


def test_nessuno_importa_gli_alias():
    """I moduli in percorso inglese, gli strumenti e i test non importano mai nucleo/ o profili/ (solo alias)."""
    base = ROOT.parent
    errori = []
    for f in sorted([*ROOT.rglob("*.py"), *(base / "strumenti").glob("*.py"), *(base / "tools").glob("*.py"),
                     *(base / "tests").glob("*.py")]):
        rel = f.relative_to(base).as_posix()
        if rel.startswith(("visibilita_pa/nucleo/", "visibilita_pa/profili/")) or rel == "tests/test_boundaries.py":
            continue
        for mod in _imports(ast.parse(f.read_text(encoding="utf-8"))):
            if mod.startswith(("visibilita_pa.nucleo", "visibilita_pa.profili")):
                errori.append(f"{rel}: import {mod}")
    assert not errori, "\n".join(errori)
