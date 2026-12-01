"""core/tls_aia.py e la classificazione TLS dei crawler (decisions/tls-incomplete-chain-2026-12-01.md).
Nessuna rete: certificati generati con openssl nel test, diagnosi simulate."""
import re
import subprocess

import pytest

from visibilita_pa.core import tls_aia
from visibilita_pa.core.probes import checks
from visibilita_pa.products.at.map import access_outcome
from visibilita_pa.products.pvl import level1

S_CLIENT_21 = """CONNECTED(00000003)
---
Certificate chain
 0 s:CN = *.esercito.difesa.it
   i:C = US, O = DigiCert Inc, CN = Thawte TLS RSA CA G1
-----BEGIN CERTIFICATE-----
MIIBfake
-----END CERTIFICATE-----
---
SSL handshake has read 2000 bytes
    Verify return code: 21 (unable to verify the first certificate)
"""


def test_parse_s_client():
    code, certs = tls_aia.parse_s_client(S_CLIENT_21)
    assert code == 21 and len(certs) == 1 and certs[0].startswith("-----BEGIN CERTIFICATE-----")
    assert tls_aia.parse_s_client("connect:errno=110") == (None, [])


@pytest.mark.parametrize("code,aia,sub", [
    (0, False, "tls_ok"), (0, True, "tls_incomplete_chain"), (10, False, "tls_expired"), (9, False, "tls_expired"),
    (62, False, "tls_hostname_mismatch"), (18, False, "tls_self_signed"), (19, False, "tls_untrusted_root"),
    (21, True, "tls_unverifiable_chain"), (20, False, "tls_unverifiable_chain"), (None, False, "tls_handshake_failed")])
def test_subtypes(code, aia, sub):
    assert tls_aia.subtype_for(code, aia) == sub


@pytest.fixture
def cert_with_aia(tmp_path):
    key, crt = tmp_path / "k.pem", tmp_path / "c.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(key), "-out", str(crt),
                    "-days", "30", "-subj", "/CN=www.example.test",
                    "-addext", "authorityInfoAccess=caIssuers;URI:http://ca.example.test/issuer.crt"],
                   check=True, capture_output=True)
    return crt.read_text()


def test_cert_info_reads_aia(cert_with_aia):
    i = tls_aia.cert_info(cert_with_aia)
    assert i["aia_url"] == "http://ca.example.test/issuer.crt" and "www.example.test" in i["issuer"]
    assert re.search(r"GMT$", i["not_after"])


def test_to_pem_from_der_and_pem(cert_with_aia):
    der = subprocess.run(["openssl", "x509", "-outform", "DER"], input=cert_with_aia.encode(),
                         capture_output=True, check=True).stdout
    assert tls_aia.to_pem(der).strip() == cert_with_aia.strip()
    assert tls_aia.to_pem(cert_with_aia.encode()).strip() == cert_with_aia.strip()
    assert tls_aia.to_pem(b"not a certificate") == ""


def test_diagnose_completes_chain_via_aia(monkeypatch, tmp_path, cert_with_aia):
    calls = []

    def fake_s_client(host, cafile=None, port=443):
        calls.append(cafile)
        return (21, [cert_with_aia]) if cafile is None else (0, [cert_with_aia])
    monkeypatch.setattr(tls_aia, "s_client", fake_s_client)
    monkeypatch.setattr(tls_aia, "fetch_issuer", lambda url, cache: {"sha256": "ab" * 32})
    monkeypatch.setattr(tls_aia, "bundle", lambda cache: tmp_path / "bundle.pem")
    tls_aia._memo.clear()
    d = tls_aia.diagnose("www.example.test", tmp_path)
    assert (d["subtype"], d["verify_code"], d["verify_code_with_aia"]) == ("tls_incomplete_chain", 21, 0)
    assert d["aia_url"] == "http://ca.example.test/issuer.crt" and calls[1] == tmp_path / "bundle.pem"
    tls_aia._memo.clear()


def test_diagnose_real_defect_is_not_completed(monkeypatch, tmp_path, cert_with_aia):
    monkeypatch.setattr(tls_aia, "s_client", lambda host, cafile=None, port=443: (10, [cert_with_aia]))
    tls_aia._memo.clear()
    assert tls_aia.diagnose("expired.example.test", tmp_path)["subtype"] == "tls_expired"
    tls_aia._memo.clear()


def test_checks_retry_marks_incomplete_chain(monkeypatch):
    monkeypatch.setattr(tls_aia, "diagnose", lambda host: {"subtype": "tls_incomplete_chain", "verify_code": 21,
                                                           "aia_sha256": "cd" * 32})
    monkeypatch.setattr(tls_aia, "bundle", lambda: "/x/bundle.pem")
    monkeypatch.setattr(tls_aia, "PACE", 0)
    got = checks.tls_retry("https://www.example.test/at", {"codice_curl": 60, "errore": "SSL certificate problem"},
                           lambda b: {"codice_curl": 0, "status": 200, "bundle": b})
    assert got["tls_incomplete_chain"] and got["status"] == 200 and got["bundle"] == "/x/bundle.pem"
    assert access_outcome(got) == "ok_reachable"
    # difetto vero: nessuna ripetizione, sottotipo registrato
    monkeypatch.setattr(tls_aia, "diagnose", lambda host: {"subtype": "tls_hostname_mismatch", "verify_code": 62,
                                                           "aia_sha256": ""})
    got = checks.tls_retry("https://www.example.test/at", {"codice_curl": 60, "errore": ""}, lambda b: 1 / 0)
    assert got == {"tls_subtype": "tls_hostname_mismatch", "tls_verify_code": 62}


def test_level1_classify_signal_and_subtype():
    ok = level1.classify("https://www.example.test/gara", {"curl_rc": 0, "status": 200, "title": "Gara",
                                                           "bytes": 5000, "tls_incomplete_chain": True,
                                                           "final_url": "https://www.example.test/gara"})
    assert ok["outcome"] == "ok_reachable" and "tls_incomplete_chain" in ok["signals"]
    bad = level1.classify("https://www.example.test/gara", {"curl_rc": 60, "error": "SSL", "tls_subtype": "tls_expired",
                                                            "tls_verify_code": 10}, {"status": 200})
    assert (bad["outcome"], bad["tls_subtype"], bad["tls_verify_code"]) == ("tls_invalid", "tls_expired", 10)
    # dalla pvl-L1-0.3 (sottotipi TLS); la 0.4 (link scritti male, W1-3) non cambia il TLS
    assert bad["tls_content_readable"] is True and level1.METHOD in ("pvl-L1-0.3", "pvl-L1-0.4")


def test_identifiers_in_english():
    for k in [*tls_aia.SUBTYPES, "tls_subtype", "tls_verify_code", "tls_incomplete_chain"]:
        assert re.fullmatch(r"[a-z0-9_]+", k), k
