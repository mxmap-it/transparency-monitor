"""Configurazione comune dei test (W1-14, OPS-23).

Regola del server (AGENTS.md): niente `/tmp`. Senza `--basetemp` pytest scriverebbe in `/tmp/pytest-of-<utente>`;
qui la cartella di base dei `tmp_path` diventa `lavoro/.pytest/auto-<utente>-<pid>`, una per processo, così due
sessioni in parallelo non si cancellano a vicenda (pytest svuota la `basetemp` all'avvio). Alla fine la cartella si
cancella se tutti i test sono passati; se qualcosa fallisce resta, per guardarci dentro, e si cancella al primo
avvio successivo dopo 2 giorni.

Chi passa `--basetemp` (comando standard dei pacchetti: `--basetemp=lavoro/.pytest/<pacchetto>`) non è toccato.

Con `VPA_REQUIRE_BROWSER=1` (la CI, che installa Chromium di Playwright) un test del browser saltato perché Playwright
o Chromium mancano diventa un fallimento: il verde della CI dimostra che i test del browser girano davvero.
"""
from __future__ import annotations

import getpass
import os
import re
import shutil
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "lavoro" / ".pytest"
AUTO_PREFIX = "auto-"
STALE_SECONDS = 2 * 86400
_AUTO_KEY = pytest.StashKey[Path]()


def _user() -> str:
    try:
        return getpass.getuser()
    except Exception:  # noqa: BLE001 - utente senza voce in passwd (container della CI)
        return str(os.getuid())


def _prune_stale(base: Path) -> None:
    """Cancella le cartelle automatiche rimaste da sessioni fallite più vecchie di 2 giorni."""
    now = time.time()
    for d in base.glob(AUTO_PREFIX + "*"):
        try:
            if d.is_dir() and now - d.stat().st_mtime > STALE_SECONDS:
                shutil.rmtree(d, ignore_errors=True)
        except OSError:
            pass


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    if config.option.basetemp:
        return
    BASE.mkdir(parents=True, exist_ok=True)
    _prune_stale(BASE)
    auto = BASE / f"{AUTO_PREFIX}{_user()}-{os.getpid()}"
    config.option.basetemp = str(auto)
    config.stash[_AUTO_KEY] = auto


RX_BROWSER_SKIP = re.compile(r"playwright|chromium", re.I)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if os.environ.get("VPA_REQUIRE_BROWSER") == "1" and rep.skipped and RX_BROWSER_SKIP.search(str(rep.longrepr)):
        rep.outcome = "failed"
        rep.longrepr = f"VPA_REQUIRE_BROWSER=1: test del browser saltato ({rep.longrepr})"


@pytest.fixture
def local_site_allowed(monkeypatch):
    """Per i test che misurano un sito finto su 127.0.0.1: senza, core/netguard.py ne scarta le risposte."""
    from visibilita_pa.core import netguard
    monkeypatch.setattr(netguard, "AMMESSI", {"127.0.0.1"})


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    auto = session.config.stash.get(_AUTO_KEY, None)
    if auto is not None and exitstatus == 0:
        shutil.rmtree(auto, ignore_errors=True)
