"""Regressione: il difetto TLS sull'host del link di partenza si segnala anche se la destinazione è valida."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "at"))
import tls_sections as ts  # noqa: E402

REC = {"url": "https://trasparenza.ente.it/", "final_url": "https://piattaforma.it/ente", "tls_subtype": "tls_expired"}


def test_errore_sul_host_di_partenza():
    chrome = {"trasparenza.ente.it": {"error": "net::ERR_CERT_DATE_INVALID"},
              "piattaforma.it": {"error": "", "status": 200}}
    assert ts.tls_defect(REC, chrome) == "tls_expired"


def test_entrambi_validi():
    chrome = {"trasparenza.ente.it": {"error": "", "status": 200}, "piattaforma.it": {"error": "", "status": 200}}
    assert ts.tls_defect(REC, chrome) == ""


def test_solo_host_finale_nella_cache():
    chrome = {"piattaforma.it": {"error": "net::ERR_CERT_AUTHORITY_INVALID"}}
    assert ts.tls_defect(REC, chrome) == "tls_expired"
