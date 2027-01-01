"""Regressione at-confirm-0.1.5: niente `confirmed_negative` su home vuote, candidati KO, indizi nei link, OCR fallito;
un errore su una voce di menu non salta le altre."""
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("confirm_negatives", ROOT / "tools" / "at" / "confirm_negatives.py")
cn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cn)

OK = {"home_status": 200, "n_links": 30, "screenshot_sha256": "ab", "ocr_status": "ok", "visible_hits": [], "ocr_hits": [],
      "candidates": [], "tried": []}


def test_negativo_pulito_resta_confermato():
    assert cn.final_outcome(OK) == "confirmed_negative"


def test_home_in_errore_blocca_solo_il_negativo():
    assert cn.final_outcome({**OK, "home_status": 403}) == "home_unreachable"
    assert cn.final_outcome({**OK, "home_status": None}) == "home_unreachable"
    # una home 403 (challenge risolta) con indizi resta un text_hit, non si perde
    assert cn.final_outcome({**OK, "home_status": 403, "visible_hits": ["trasparente"]}) == "text_hit"


class _Resp:
    status = 403


class _Page:
    url = "https://ente.it/"
    frames = []
    main_frame = None

    def evaluate(self, js):
        return ""

    def screenshot(self, **k):
        return b""


class _Browser:
    """Home 403 (challenge risolta): l'imbuto deve comunque aprire i candidati e trovare la sezione."""

    def __init__(self, *a, **k):
        self.page = _Page()

    def goto(self, url, pacer):
        if url.endswith("/at"):
            self.page.url = url
            return SimpleNamespace(status=200)
        return _Resp()

    def settle_challenge(self):
        return "js"

    def accept_consent(self):
        pass

    def scroll_to_bottom(self):
        pass

    def safe_content(self):
        return "<h1>Amministrazione trasparente</h1> Comune di Prova"

    def close(self):
        pass


def test_home_403_esplora_e_trova(monkeypatch):
    monkeypatch.setattr(cn.D, "Browser", _Browser)
    monkeypatch.setattr(cn, "exhaustive_menus", lambda b: [])
    monkeypatch.setattr(cn, "candidates", lambda links: [{"abs": "https://ente.it/at", "text": "AT"}])
    monkeypatch.setattr(cn.D, "validate_landing", lambda *a, **k: {"valid": True})
    monkeypatch.setattr(cn, "names_entity", lambda html, name: True)
    monkeypatch.setattr(cn, "store_blob", lambda b: "")
    t = {"entity_id": "E1", "home_url": "https://ente.it/", "name": "Comune di Prova"}
    rec = cn.confirm(t, None, None)
    assert rec["home_status"] == 403 and rec["outcome"] == "found_section"


def test_home_senza_link():
    assert cn.final_outcome({**OK, "n_links": 0}) == "home_empty"


def test_candidato_con_trasparenza_nel_link():
    c = [{"abs": "https://x.it/it/amministrazione-trasparente.html", "text": "", "attr": ""}]
    assert cn.final_outcome({**OK, "candidates": c}) == "text_hit"


def test_candidato_in_errore_o_4xx():
    assert cn.final_outcome({**OK, "tried": [{"url": "u", "error": "net::ERR_TIMED_OUT"}]}) == "candidate_unreachable"
    assert cn.final_outcome({**OK, "tried": [{"url": "u", "status": 403}]}) == "candidate_unreachable"


def test_ocr_o_screenshot_falliti():
    assert cn.final_outcome({**OK, "ocr_status": "error"}) == "check_incomplete"
    assert cn.final_outcome({**OK, "screenshot_sha256": ""}) == "check_incomplete"


def test_testo_visibile_tedesco():
    assert cn.text_hits("Transparente Verwaltung") == ["transparente"]


def test_ocr_codice_di_uscita(monkeypatch):
    monkeypatch.setattr(cn.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=1, stdout=b"trasparenza"))
    assert cn.ocr_hits(b"png") == ("error", [])
    monkeypatch.setattr(cn.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=0, stdout=b"Trasparenza"))
    assert cn.ocr_hits(b"png") == ("ok", ["trasparenza"])


class El:
    def __init__(self, bad):
        self.bad = bad

    def is_visible(self):
        return True

    def click(self, timeout=0):
        if self.bad:
            raise TimeoutError("coperto")

    hover = click


class Loc:
    def __init__(self, n):
        self.n = n

    def count(self):
        return self.n

    def nth(self, i):
        return El(i == 0)


def test_menu_falliti_non_contano_nel_limite(monkeypatch):
    monkeypatch.setattr(cn, "MAX_TOGGLES", 2)
    monkeypatch.setattr(cn.D, "MENU_SELECTORS", ["button.menu"])
    page = SimpleNamespace(locator=lambda sel: Loc(3), wait_for_timeout=lambda ms: None)
    steps = cn.exhaustive_menus(SimpleNamespace(page=page))
    # il primo fallisce: si aprono comunque 2 menu (nth 1 e 2), non uno solo
    assert [s["nth"] for s in steps if s["action"] == "open_menu" and not s.get("failed")] == [1, 2]


def test_menu_un_errore_non_salta_gli_altri(monkeypatch):
    monkeypatch.setattr(cn.D, "MENU_SELECTORS", ["button.menu"])
    page = SimpleNamespace(locator=lambda sel: Loc(3), wait_for_timeout=lambda ms: None)
    steps = cn.exhaustive_menus(SimpleNamespace(page=page))
    opened = [s for s in steps if s["action"] == "open_menu" and not s.get("failed")]
    assert [s["nth"] for s in opened] == [1, 2]
    hover = [s for s in steps if s["action"] == "hover_all"]
    assert hover == [{"action": "hover_all", "n": 3 - 1, "failed": 1}]
