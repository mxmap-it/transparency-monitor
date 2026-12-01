"""Prove normative archiviate (normativa/prove/, W1-16): ogni file elencato ha lo sha256 dichiarato, le fonti citate
come [V] ci sono, la provenienza (sources.csv) coincide con SHA256SUMS. Nessuna rete."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROVE = ROOT / "normativa" / "prove"


def _sums(folder: Path) -> dict[str, str]:
    out = {}
    for ln in (folder / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        if ln.strip():
            digest, name = ln.split(maxsplit=1)
            out[name.lstrip("*")] = digest
    return out


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_sha256sums_match_files():
    for folder in (PROVE, PROVE / "foia"):
        sums = _sums(folder)
        assert sums, folder
        for name, digest in sums.items():
            assert _sha(folder / name) == digest, (folder, name)


def test_articles_32_and_59_and_foia_sources_archived():
    sums = _sums(PROVE)
    for name in ("dlgs36-art32.html", "dlgs36-art59.html", "dlgs36-art83.html", "dlgs36-art88.html",
                 "dlgs36-art111.html"):
        assert name in sums, name
    foia = _sums(PROVE / "foia")
    for name in ("anac-del-1310-2016-allegato1.pdf", "anac-del-1309-2016-linee-guida-foia.pdf",
                 "circolare-fp-2-2017.pdf", "dlgs33-art5-normattiva-2026-12-01.txt", "l241-1990-art2.html"):
        assert name in foia, name
    # il testo archiviato è l'articolo giusto, non una pagina d'errore di Normattiva
    for name, head in (("dlgs36-art32.html", "Sistemi dinamici di acquisizione"), ("dlgs36-art59.html", "Accordi quadro"),
                       ("dlgs36-art111.html", "Avvisi relativi agli appalti aggiudicati")):
        assert head in (PROVE / name).read_text(encoding="utf-8", errors="replace"), name
    assert "potere sostitutivo" in (PROVE / "foia" / "l241-1990-art2.html").read_text(encoding="utf-8", errors="replace")


def test_sources_csv_matches_sums():
    with (PROVE / "sources.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows
    for r in rows:
        path = PROVE / r["file"]
        assert _sums(path.parent)[path.name] == r["sha256"] == _sha(path), r["file"]
        assert r["url"].startswith("https://"), r["file"]
        assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", r["retrieved_at"]), r["file"]


def test_norm_sheets_point_to_tracked_evidence():
    foia = (ROOT / "normativa" / "FOIA-ACCESSO-CIVICO.md").read_text(encoding="utf-8")
    assert "prove/foia/" in foia
    assert not (ROOT / "lavoro" / "normativa" / "foia").exists()


def test_update_sums_keeps_other_lines(tmp_path):
    spec = importlib.util.spec_from_file_location("archive_norm", ROOT / "tools" / "norms" / "archive_norm.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    (tmp_path / "SHA256SUMS").write_text("aaa *a.html\nbbb  b.pdf\n", encoding="utf-8")
    mod.update_sums(tmp_path, "c.html", "ccc")
    mod.update_sums(tmp_path, "a.html", "zzz")
    assert (tmp_path / "SHA256SUMS").read_text(encoding="utf-8") == "zzz *a.html\nbbb  b.pdf\nccc *c.html\n"
