"""Identità pubblica (brand/identity.json, tools/telegram/publish_identity.py): limiti della Bot API e nessun segreto."""
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("publish_identity", ROOT / "tools/telegram/publish_identity.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


def test_texts_fit_telegram_and_github_limits():
    assert len(P.BOT_SHORT) <= 120 and len(P.BOT_LONG) <= 512 and len(P.GROUP_DESCRIPTION) <= 255
    assert len(P.WELCOME) <= 4096 and len(P.GITHUB_DESCRIPTION) <= 350
    assert all(re.fullmatch(r"[a-z0-9_]{1,32}", c) and 3 <= len(d) <= 256 for c, d in P.COMMANDS)
    assert {c for c, _ in P.COMMANDS} <= set(P.REPLIES)


def test_single_source_and_no_secrets():
    ident = json.loads((ROOT / "brand/identity.json").read_text(encoding="utf-8"))
    from visibilita_pa.dashboards import portal
    assert portal.TELEGRAM == ident["telegram_group_url"] and portal.REPO == ident["repo"]
    for p in [ROOT / "brand/identity.json", *(ROOT / "tools/telegram").glob("*.py")]:
        assert not re.search(r"\d{8,10}:[A-Za-z0-9_-]{30,}", p.read_text(encoding="utf-8")), p
