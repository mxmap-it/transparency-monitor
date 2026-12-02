"""Pubblicazione senza password del 1/12/2026 (decisions/publication-2026-12-01.md): IP di casa mascherato
(core/privacy.py), sfida anti-bot che non vale come prova, testi dell'hub. Le denominazioni degli enti restano quelle
delle fonti: la regola dei nomi del 1/12 sera è stata revocata da Fabio il 2/12 (integrità e originalità dei dati
pubblici)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from visibilita_pa.core import privacy  # noqa: E402
from visibilita_pa.dashboards import foia  # noqa: E402


def test_mask_ipv4():
    s = "uscita 203.0.113.9 (casa), server 51.158.36.151, SOCKS 127.0.0.1:1080, LAN 192.168.1.4, ip 8.8.8.8."
    out = privacy.mask_ipv4(s)
    assert "8.8.8.8" not in out and out.count(privacy.IP_MASK) == 1  # 203.0.113.0/24 è documentazione
    assert "51.158.36.151" in out and "127.0.0.1:1080" in out and "192.168.1.4" in out
    assert privacy.mask_ipv4("exit ip 212.0.0.1 ok") == f"exit ip {privacy.IP_MASK} ok"
    assert privacy.mask_ipv4("versione 1.2.3.4.5") == "versione 1.2.3.4.5"  # non è un IPv4


def test_foia_challenge_evidence_is_not_a_proof():
    url = "https://validate.perfdrive.com/?ssa=abc&ssc=https%3A%2F%2Fwww.example.it%2F&ssx=eyJ1"
    row = {"entity_id": "80000000000", "name": "Regione X", "outcome": "foia_not_found", "evidence_url": url,
           "evidence_sha256": "ab" * 32, "evidence_date": "2026-12-01", "method_version": "foia-pilot-0.1"}
    assert foia.challenge_evidence(url) and not foia.challenge_evidence("https://www.example.it/at")
    fixed = foia.drop_challenge_evidence(row)
    assert fixed["outcome"] == "foia_not_decidable" and fixed["evidence_url"] == ""
    page = foia.render([row])
    assert "perfdrive" not in page and "ssx=" not in page
    assert "uso interno" not in page and "non è\npubblicata" not in page


def test_hub_texts_and_public_index():
    import build_hub as hub
    for _, title, desc in hub.DASHBOARDS:
        for word in ("interna", "uso interno", "solo interna", "con password"):
            assert word not in title + desc, (title, word)
    idx = hub.PUBLIC_INDEX
    assert idx.index("site-real/index.html") < idx.index("site/index.html")
    for href in ("site-real/index.html", "pvl-level1/index.html", "residential/index.html", "foia/index.html",
                 "indicepa-expand/index.html", "exemptions.html", "../index.html", "../state.html"):
        assert f'href="{href}"' in idx, href
    assert "dati finti" in idx and {"site", "site-real", "pvl-level1", "residential", "foia"} <= set(hub.PUBLIC_LINKS)
