"""Test senza rete dell'indice delle prove (core/evidence.py, W1-12).

Le tracce sono sintetiche, nel formato di `curl -v` scritto da checks.curl: il contenuto vero dell'archivio non entra
nel repository pubblico. L'ultimo test controlla l'indice reale, se c'è (criterio di chiusura di W1-12)."""
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from visibilita_pa.core import evidence as ev  # noqa: E402

MARK = b"\n\n@@CORPO@@\n"

TRACE_H1_REDIRECT = """* Host example.test:443 was resolved.
* IPv4: 192.0.2.7
*   Trying 192.0.2.7:443...
* Connected to example.test (192.0.2.7) port 443
* ALPN: curl offers h2,http/1.1
* TLSv1.3 (IN), TLS handshake, Server hello (2):
* SSL connection using TLSv1.3 / TLS_AES_256_GCM_SHA384 / X25519 / id-ecPublicKey
* ALPN: server accepted http/1.1
*  SSL certificate verify ok.
> GET /trasparenza HTTP/1.1
> Host: example.test
> User-Agent: visibilita-pa/1.2 (+https://example.test/progetto/)
> Accept: text/html,application/xhtml+xml,*/*;q=0.8
>
< HTTP/1.1 302 Found
< Location: /amministrazione-trasparente
< Content-Type: text/html
* Connection #0 to host example.test left intact
* Issue another request to this URL: 'https://example.test/amministrazione-trasparente'
* Re-using existing connection with host example.test
> GET /amministrazione-trasparente HTTP/1.1
> Host: example.test
> User-Agent: visibilita-pa/1.2 (+https://example.test/progetto/)
>
< HTTP/1.1 200 OK
< Content-Type: text/html; charset=UTF-8
* Connection #0 to host example.test left intact
"""

TRACE_H2_ROBOTS = """* Host www.example.test:443 was resolved.
*   Trying 192.0.2.8:443...
* Connected to www.example.test (192.0.2.8) port 443
* SSL connection using TLSv1.3 / TLS_AES_128_GCM_SHA256 / X25519 / RSASSA-PSS
* using HTTP/2
* [HTTP/2] [1] OPENED stream for https://www.example.test/robots.txt
* [HTTP/2] [1] [:method: GET]
> GET /robots.txt HTTP/2
> Host: www.example.test
> User-Agent: visibilita-pa/1.2 (+https://example.test/progetto/)
>
< HTTP/2 200
< content-type: text/plain;charset=UTF-8
"""

TRACE_HTTP_PLAIN = """*   Trying 192.0.2.9:80...
* Connected to plain.example.test (192.0.2.9) port 80
> GET /albo?x=1 HTTP/1.1
> Host: plain.example.test
> User-Agent: Mozilla/5.0 visibilita-pa
>
< HTTP/1.1 403 Forbidden
< Content-Type: text/html
"""

TRACE_TIMEOUT = """* Host down.example.test:443 was resolved.
* IPv4: 192.0.2.10
*   Trying 192.0.2.10:443...
* Failed to connect to down.example.test port 443 after 15004 ms: Timeout was reached
* Closing connection
curl: (28) Failed to connect to down.example.test port 443 after 15004 ms: Timeout was reached
"""

TRACE_SOCKS = """*   Trying 127.0.0.1:1080...
* Connected to 127.0.0.1 (127.0.0.1) port 1080
* SOCKS5 connect to socks.example.test:443 (remotely resolved)
* SOCKS5 request granted.
* SSL connection using TLSv1.2 / ECDHE-RSA-AES128-GCM-SHA256
> GET /pagina HTTP/1.1
> Host: socks.example.test
> User-Agent: visibilita-pa/1.2
>
< HTTP/1.1 200 OK
"""

HTML = b"<!DOCTYPE html><html><head><title>Amministrazione trasparente</title></head><body>AT</body></html>"
ROBOTS = b"User-agent: *\nDisallow: /\n"


def trace(stderr: str, body: bytes) -> bytes:
    return (stderr + "\n\n@@CORPO@@\n").encode() + body


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def put(archive: Path, data: bytes, name: str | None = None) -> str:
    s = name or sha(data)
    p = ev.blob_path(s, archive)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return s


# --- lettura delle tracce ---------------------------------------------------------------------------------------

def test_traccia_http1_con_redirect():
    r = ev.parse_curl_trace(trace(TRACE_H1_REDIRECT, HTML))
    assert r["url"] == "https://example.test/trasparenza"
    assert r["final_url"] == "https://example.test/amministrazione-trasparente"
    assert r["status"] == 200 and r["statuses"] == [302, 200]
    assert r["ip"] == "192.0.2.7" and r["host"] == "example.test"
    assert r["user_agent"].startswith("visibilita-pa/1.2")
    assert r["content_type"] == "text/html; charset=UTF-8"
    assert r["body"] == HTML and r["curl_rc"] is None and not r["truncated"]


def test_traccia_http2_url_dallo_stream():
    r = ev.parse_curl_trace(trace(TRACE_H2_ROBOTS, ROBOTS))
    assert r["url"] == r["final_url"] == "https://www.example.test/robots.txt"
    assert r["status"] == 200 and r["body"] == ROBOTS


def test_traccia_http_in_chiaro_e_porta_80():
    r = ev.parse_curl_trace(trace(TRACE_HTTP_PLAIN, b"<html>no</html>"))
    assert r["url"] == "http://plain.example.test/albo?x=1" and r["status"] == 403


def test_traccia_senza_connessione():
    r = ev.parse_curl_trace(trace(TRACE_TIMEOUT, b""))
    assert r["url"] == "" and r["host"] == "down.example.test" and r["status"] is None
    assert r["curl_rc"] == 28 and "Timeout" in r["error"] and r["body"] == b"" and r["ip"] == "192.0.2.10"


def test_traccia_via_socks_resta_https():
    r = ev.parse_curl_trace(trace(TRACE_SOCKS, HTML))
    assert r["url"] == "https://socks.example.test/pagina" and r["ip"] == "127.0.0.1"


def test_corpo_troncato_a_3_milioni():
    body = b"a" * ev.TRUNCATE_AT
    assert ev.parse_curl_trace(trace(TRACE_H2_ROBOTS, body))["truncated"]
    assert not ev.parse_curl_trace(trace(TRACE_H2_ROBOTS, body[:-1]))["truncated"]


def test_dump_requests_ricompone_il_corpo():
    testo = "<html><body>Accesso negato</body></html>"
    dump = "\n".join(["# origine server ip 192.0.2.1 AS0 — 2026-11-04T10:00:00Z", "# User-Agent: python-requests/2.3",
                      "\n>>> GET https://a.example.test/", "<<< HTTP/1.1 301", "Location: https://b.example.test/",
                      "\n>>> GET https://b.example.test/", "<<< HTTP/1.1 403", "Content-Type: text/html"])
    data = (dump + "\n\n" + testo).encode()
    assert ev.classify(data) == "http_dump"
    r = ev.parse_http_dump(data)
    assert r["url"] == "https://a.example.test/" and r["final_url"] == "https://b.example.test/"
    assert r["statuses"] == [301, 403] and r["status"] == 403 and r["content_type"] == "text/html"
    assert r["body"] == testo.encode() and r["user_agent"] == "python-requests/2.3"


def test_dump_curl_ricompone_il_corpo_come_tentativo_curl():
    out = (b"HTTP/1.1 403 Forbidden\r\nContent-Type: text/html\r\n\r\n<html>blocco</html>"
           b"\n@@CURL@@403 https://c.example.test/x")
    data = b"# curl 8.5.0 (x86_64) - server 192.0.2.1 AS0 2026-11-04T10:00:00Z\n# https://c.example.test/x\n# exit 0 \n\n" + out
    r = ev.parse_http_dump(data)
    testo = out.decode()
    blocchi = re.split(r"\r?\n\r?\n", testo.rsplit("@@CURL@@", 1)[0])  # stessa logica di probes.extended
    atteso = "\n\n".join(b for b in blocchi if not re.match(r"HTTP/\S+ \d{3}", b))
    assert r["body"] == atteso.encode() and r["status"] == 403 and r["url"] == "https://c.example.test/x"


def test_har_un_corpo_per_voce():
    import base64
    har = {"log": {"version": "1.2", "entries": [
        {"request": {"url": "https://h.example.test/", "headers": [{"name": "User-Agent", "value": "Chrome"}]},
         "response": {"status": 403, "content": {"mimeType": "text/html", "text": "<html>x</html>"}}},
        {"request": {"url": "https://h.example.test/a.png", "headers": []},
         "response": {"status": 200, "content": {"mimeType": "image/png", "encoding": "base64",
                                                 "text": base64.b64encode(b"\x89PNG").decode()}}}]}}
    data = json.dumps(har).encode()
    kind, media, parts = ev.parse_blob(data)
    assert kind == "har" and media == "html" and len(parts) == 2
    assert parts[0]["body"] == b"<html>x</html>" and parts[0]["user_agent"] == "Chrome"
    assert parts[1]["body"] == b"\x89PNG"


def test_blob_grezzo_e_formato():
    assert ev.parse_blob(HTML)[:2] == ("raw", "html")
    assert ev.sniff_media(b"%PDF-1.7 ...") == "pdf"
    assert ev.sniff_media(b'<?xml version="1.0"?><pubblicazione/>') == "xml"
    assert ev.sniff_media(b"") == "empty"


# --- indice -----------------------------------------------------------------------------------------------------

@pytest.fixture()
def world(tmp_path):
    archive = tmp_path / "archivio"
    db = tmp_path / "evidence" / "body-index.sqlite"
    t1 = put(archive, trace(TRACE_H1_REDIRECT, HTML))
    t2 = put(archive, trace(TRACE_H2_ROBOTS, ROBOTS))
    t3 = put(archive, trace(TRACE_TIMEOUT, b""))
    raw = put(archive, HTML)                      # lo stesso corpo salvato anche grezzo (es. dal browser)
    bad = put(archive, b"contenuto", name="0" * 64)  # nome che non corrisponde al contenuto
    big = put(archive, trace(TRACE_H2_ROBOTS, b"b" * ev.TRUNCATE_AT))
    return {"archive": archive, "db": db, "t1": t1, "t2": t2, "t3": t3, "raw": raw, "bad": bad, "big": big,
            "root": tmp_path}


def _refs_sources(root: Path):
    """Un DB at-map finto (run 'cross-fake-2026-11', con una copia di sicurezza) e un JSONL di aggiunte."""
    (root / "lavoro" / "at-map").mkdir(parents=True, exist_ok=True)
    srcs = (ev.RefSource("at_map", "lavoro/at-map/*.sqlite", ev.AT_MAP_SQL, ("maps", "remeasure_done")),
            ev.RefSource("at_map_jsonl", "lavoro/at-map/*.jsonl"))
    if (root / "lavoro" / "at-map" / "additions-fake.jsonl").exists():
        return srcs
    for name in ("cross-fake-2026-11.sqlite", "cross-fake-2026-11.before-x-2026-11-29.sqlite"):
        c = sqlite3.connect(root / "lavoro" / "at-map" / name)
        c.execute("CREATE TABLE maps(entity_id TEXT PRIMARY KEY, ts TEXT, data TEXT)")
        c.execute("CREATE TABLE remeasure_done(label TEXT, url TEXT, outcome TEXT, ts TEXT, data TEXT)")
        c.execute("INSERT INTO maps VALUES (?,?,?)", ("80000000001", "2026-11-20T10:00:00Z", json.dumps(
            {"resources": [{"page_sha256": sha(HTML), "robots_section_sha256": sha(ROBOTS),
                            "noise_sha256": "f" * 64}]})))
        c.execute("INSERT INTO remeasure_done VALUES (?,?,?,?,?)", ("tpn-2026-11-29", "https://www.example.test/",
                  "ok", "2026-12-01T07:00:00Z", json.dumps({"robots_sha256": sha(ROBOTS)})))
        c.commit()
        c.close()
    (root / "lavoro" / "at-map" / "additions-fake.jsonl").write_text(
        json.dumps({"entity_id": "80000000002", "label": "difesa-fake", "detected": "2026-12-01T09:00:00Z",
                    "after": {"robots_sha256": sha(ROBOTS)}}) + "\n", encoding="utf-8")
    return srcs


def _build(w, **kw):
    return ev.build(w["db"], w["archive"], sources=_refs_sources(w["root"]), root=w["root"], **kw)


def test_indice_completo_e_find_trace(world):
    c = _build(world)
    assert c["blobs_new"] == 6 and c["by_kind"] == {"curl_trace": 4, "raw": 2}
    s = ev.stats(world["db"], archive=world["archive"])
    assert s["blobs"] == s["archive_files"] == 6 and s["indexed_pct"] == 100.0
    assert s["not_indexed"] == s["not_indexed_older_than_last_build"] == s["indexed_not_in_archive"] == 0
    assert s["integrity_failures"] == 1 and s["bodies"]["truncated"] == 1
    assert ev.blob_info(world["bad"], db=world["db"])["bodies"][0]["body_sha256"] == sha(b"contenuto")
    assert s["bodies"]["traces_without_body"] == 1

    hits = ev.find_trace(sha(HTML), db=world["db"])
    assert [h["trace_sha256"] for h in hits] == [world["t1"], world["raw"]]   # prima la traccia, poi il grezzo
    h = hits[0]
    assert h["kind"] == "curl_trace" and h["final_url"] == "https://example.test/amministrazione-trasparente"
    assert h["status"] == 200 and h["integrity_ok"] == 1
    assert {(r["source"], r["run"], r["key"]) for r in h["runs"]} == {("at_map", "cross-fake-2026-11", "page_sha256")}
    labels = {r["label"] for r in h["runs"]}
    assert labels == {"", "before-x-2026-11-29"}                               # la copia di sicurezza resta distinta
    assert {r["via"] for r in h["runs"]} == {"body"}                           # la misura cita il corpo, non la traccia
    assert {r["via"] for r in hits[1]["runs"]} == {"blob"}                     # il blob grezzo è il corpo stesso

    robots = ev.find_trace(sha(ROBOTS)[:12] + "…", db=world["db"])           # prefisso, come nel piano
    assert [x["trace_sha256"] for x in robots] == [world["t2"]]
    runs = {(r["source"], r["run"], r["key"]) for r in robots[0]["runs"]}
    assert ("at_map", "cross-fake-2026-11", "robots_section_sha256") in runs
    assert ("at_map", "cross-fake-2026-11", "robots_sha256") in runs           # dalla rimisura
    assert ("at_map_jsonl", "difesa-fake", "robots_sha256") in runs

    with sqlite3.connect(world["db"]) as c2:
        st = {(r[0], r[1], r[2]): (r[3], r[4]) for r in c2.execute("SELECT * FROM ref_stats")}
    assert st[("at_map", "cross-fake-2026-11", "noise_sha256")] == (1, 0)    # citato ma non in archivio

    assert ev.find_trace("e" * 64, db=world["db"]) == []
    with pytest.raises(ValueError):
        ev.find_trace("abc", db=world["db"])


def test_robots_non_utf8_si_ritrova_dallo_sha256_del_testo(tmp_path):
    # map.fetch_robots registra sha256(text.encode()) del corpo decodificato: per un robots in Latin-1 non coincide
    # con lo sha256 dei byte, e l'indice lo ritrova da `text_sha256`
    body = "User-agent: *\nDisallow: /citt\xe0/\n".encode("latin-1")
    archive, db = tmp_path / "archivio", tmp_path / "i.sqlite"
    t = put(archive, trace(TRACE_H2_ROBOTS, body))
    ev.build(db, archive, refs=False)
    measured = hashlib.sha256(body.decode("utf-8", "replace").encode()).hexdigest()
    assert measured != sha(body)
    hits = ev.find_trace(measured, db=db)
    assert [h["trace_sha256"] for h in hits] == [t] and hits[0]["matched_on"] == "text"
    assert ev.find_trace(sha(body), db=db)[0]["matched_on"] == "bytes"
    assert hashlib.sha256(ev.load_body(measured, db=db, archive=archive)).hexdigest() == measured
    assert ev.load_body(sha(body), db=db, archive=archive) == body


def test_find_trace_con_at_sceglie_la_traccia_piu_vicina(tmp_path):
    archive, db = tmp_path / "archivio", tmp_path / "i.sqlite"
    older = put(archive, trace(TRACE_H2_ROBOTS, ROBOTS))
    newer = put(archive, trace(TRACE_H2_ROBOTS.replace("192.0.2.8", "192.0.2.80"), ROBOTS))
    os.utime(ev.blob_path(older, archive), (1763478000, 1763478000))     # 2025-11-18T15:00:00Z
    os.utime(ev.blob_path(newer, archive), (1764000000, 1764000000))     # 2025-11-24T16:00:00Z
    ev.build(db, archive, refs=False)
    assert [h["trace_sha256"] for h in ev.find_trace(sha(ROBOTS), db=db)] == [older, newer]
    near = ev.find_trace(sha(ROBOTS), db=db, at="2025-11-24T15:59:00Z")
    assert [h["trace_sha256"] for h in near] == [newer, older] and near[0]["seconds_from_at"] == 60
    exact = ev.find_trace(sha(ROBOTS), db=db, at="2025-11-18T15:00:00Z")   # distanza 0: resta la prima
    assert exact[0]["trace_sha256"] == older and exact[0]["seconds_from_at"] == 0


def test_at_window_iso_scostamento_data_sola():
    t = 1763478000.0                                                         # 2025-11-18T15:00:00Z
    assert ev.at_window("2025-11-18T15:00:00Z") == (t, t, "second")
    assert ev.at_window("2025-11-18T15:00:00") == (t, t, "second")          # senza scostamento è UTC
    assert ev.at_window("2025-11-18 15:00:00") == (t, t, "second")          # spazio al posto di T
    assert ev.at_window("2025-11-18T15:00:00.750Z") == (t, t, "second")     # frazioni troncate come le mtime
    assert ev.at_window("2025-11-18T16:00:00+01:00") == (t, t, "second")    # scostamento convertito in UTC
    assert ev.at_window("2025-11-18T15:00:00+01:00")[0] == t - 3600
    day = ev.at_window("2025-11-18")                                         # measured_on di run.json: giorno UTC
    assert day == (t - 15 * 3600, t - 15 * 3600 + 86399, "day")
    assert ev.at_window(ev.datetime(2025, 11, 18, 15, tzinfo=ev.timezone.utc)) == (t, t, "second")
    assert ev.at_window(ev.date(2025, 11, 18)) == day
    for bad in ("", "ieri", "18/11/2025", "2025-13-01", "2025-11-18T25:00"):
        with pytest.raises(ValueError):
            ev.at_window(bad)


def test_find_trace_con_at_data_sola_e_scostamento(tmp_path):
    archive, db = tmp_path / "archivio", tmp_path / "i.sqlite"
    older = put(archive, trace(TRACE_H2_ROBOTS, ROBOTS))
    newer = put(archive, trace(TRACE_H2_ROBOTS.replace("192.0.2.8", "192.0.2.80"), ROBOTS))
    later = put(archive, trace(TRACE_H2_ROBOTS.replace("192.0.2.8", "192.0.2.81"), ROBOTS))
    os.utime(ev.blob_path(older, archive), (1763478000, 1763478000))     # 2025-11-18T15:00:00Z
    os.utime(ev.blob_path(newer, archive), (1763506800, 1763506800))     # 2025-11-18T23:00:00Z
    os.utime(ev.blob_path(later, archive), (1764000000, 1764000000))     # 2025-11-24T16:00:00Z
    ev.build(db, archive, refs=False)
    # data sola: le tracce del giorno UTC sono a distanza 0, in ordine di mtime; quella fuori dal giorno dopo
    day = ev.find_trace(sha(ROBOTS), db=db, at="2025-11-18")
    assert [h["trace_sha256"] for h in day] == [older, newer, later]
    assert [h["seconds_from_at"] for h in day] == [0, 0, 1764000000 - (1763510400 - 1)]
    assert {h["at_precision"] for h in day} == {"day"}
    assert ev.find_trace(sha(ROBOTS), db=db, at="2025-11-19")[0]["trace_sha256"] == newer   # la più vicina al 19
    # lo scostamento non si ignora: 00:00+01:00 del 19 è 23:00Z del 18
    off = ev.find_trace(sha(ROBOTS), db=db, at="2025-11-19T00:00:00+01:00")
    assert off[0]["trace_sha256"] == newer and off[0]["seconds_from_at"] == 0
    assert off[1]["trace_sha256"] == older and off[1]["seconds_from_at"] == -8 * 3600
    assert off[0]["at_precision"] == "second"
    with pytest.raises(ValueError):
        ev.find_trace(sha(ROBOTS), db=db, at="18/11/2025")


def test_runs_via_blob_body_text(tmp_path):
    # una misura che registra la traccia (come W1-2 e W1-9) dà un legame `blob`, valido solo per quella traccia
    archive, db, root = tmp_path / "archivio", tmp_path / "i.sqlite", tmp_path
    t1 = put(archive, trace(TRACE_H2_ROBOTS, ROBOTS))
    t2 = put(archive, trace(TRACE_H2_ROBOTS.replace("192.0.2.8", "192.0.2.80"), ROBOTS))
    run_dir = root / "lavoro" / "foia" / "runs" / "foia-fake-2026-12"
    run_dir.mkdir(parents=True)
    c = sqlite3.connect(run_dir / "foia.sqlite")
    c.execute("CREATE TABLE results(entity_id TEXT PRIMARY KEY, ts TEXT, data TEXT)")
    c.execute("INSERT INTO results VALUES (?,?,?)", ("80000000003", "2026-12-01T14:20:50Z", json.dumps(
        {"run_id": "foia-fake-2026-12", "steps": [{"role": "at_start", "trace_sha256": t2, "body_sha256": sha(ROBOTS)}]})))
    c.commit()
    c.close()
    src = [s for s in ev.REF_SOURCES if s.name == "foia_runs"]
    assert src and src[0].pattern == "lavoro/foia/runs/*/foia.sqlite"
    ev.build(db, archive, sources=src, root=root)
    hits = {h["trace_sha256"]: h for h in ev.find_trace(sha(ROBOTS), db=db)}
    assert {(r["source"], r["run"], r["key"], r["via"]) for r in hits[t2]["runs"]} == {
        ("foia_runs", "foia-fake-2026-12", "trace_sha256", "blob"),
        ("foia_runs", "foia-fake-2026-12", "body_sha256", "body")}
    assert {(r["key"], r["via"]) for r in hits[t1]["runs"]} == {("body_sha256", "body")}   # solo per corpo
    info = ev.blob_info(t2, db=db)
    assert {r["via"] for r in info["runs"]} == {"blob", "body"}


def test_cli_errori_senza_traceback(tmp_path, capsys):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "build_index", Path(__file__).resolve().parents[1] / "tools" / "evidence" / "build_index.py")
    build_index = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build_index)
    archive, db = tmp_path / "archivio", tmp_path / "i.sqlite"
    put(archive, trace(TRACE_H2_ROBOTS, ROBOTS))
    ev.build(db, archive, refs=False)
    assert build_index.main(["--db", str(db), "--find", "abc"]) == 2
    assert "sha256 non valido" in capsys.readouterr().err
    assert build_index.main(["--db", str(db), "--blob", "zz"]) == 2
    assert build_index.main(["--db", str(db), "--find", sha(ROBOTS)[:8], "--at", "18/11/2025"]) == 2
    assert "ts della misura non valido" in capsys.readouterr().err
    assert build_index.main(["--db", str(db), "--find", sha(ROBOTS)[:8], "--at", "2025-11-18"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out[0]["at_precision"] == "day"


def test_load_body_verifica_e_salta_i_troncati(world):
    _build(world, refs=False)
    assert ev.load_body(sha(HTML), db=world["db"], archive=world["archive"]) == HTML
    assert ev.load_body(sha(ROBOTS), db=world["db"], archive=world["archive"]) == ROBOTS
    assert ev.load_body(sha(b"b" * ev.TRUNCATE_AT), db=world["db"], archive=world["archive"]) is None


def test_find_by_url_e_blob_info(world):
    _build(world, refs=False)
    hits = ev.find_by_url("https://example.test/trasparenza", db=world["db"])
    assert [h["trace_sha256"] for h in hits] == [world["t1"]]
    info = ev.blob_info(world["t3"][:10], db=world["db"])
    assert info["kind"] == "curl_trace" and info["bodies"][0]["curl_rc"] == 28
    assert info["bodies"][0]["host"] == "down.example.test"


def test_incrementale_per_mtime(world):
    _build(world, refs=False)
    again = _build(world, refs=False)
    assert again["dirs_scanned"] == 0 and again["blobs_new"] == 0          # nessuna cartella cambiata
    time.sleep(0.01)
    put(world["archive"], trace(TRACE_HTTP_PLAIN, b"<html>nuovo</html>"))
    put(world["archive"], b"temp", name=sha(b"x") + ".123.456.part")        # file temporaneo di store_blob
    c = _build(world, refs=False)
    assert c["blobs_new"] == 1 and 1 <= c["dirs_scanned"] <= 2 and c["partial_files"] == 1
    s = ev.stats(world["db"], archive=world["archive"])
    assert s["blobs"] == s["archive_files"] == 7 and s["not_indexed"] == 0
    put(world["archive"], b"scritto dopo l'aggiornamento")
    s = ev.stats(world["db"], archive=world["archive"])
    assert s["not_indexed"] == 1 and s["not_indexed_older_than_last_build"] == 0 and s["indexed_pct"] < 100
    full = _build(world, refs=False, full=True)
    assert full["blobs_new"] == 1 and full["blobs_skipped"] == 7 and full["dirs_scanned"] == full["dirs_seen"]


def test_indice_in_journal_delete_e_lettura_in_sola_lettura(world):
    _build(world, refs=False)
    with sqlite3.connect(world["db"]) as c:
        assert c.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
    assert not Path(str(world["db"]) + "-wal").exists()
    conn = ev.connect(world["db"], readonly=True)
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("DELETE FROM blobs")
    conn.close()


def test_identificatori_in_inglese():
    # chiavi, tabelle e colonne nuove in inglese (AGENTS.md); i testi restano in italiano
    names = [*ev.KINDS, *ev.MEDIA, ev.INDEX_VERSION.replace("-", "_").replace(".", "_")]
    mem = sqlite3.connect(":memory:")
    mem.executescript(ev.SCHEMA)
    for (t,) in mem.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'index')").fetchall():
        names.append(t)
        names += [r[1] for r in mem.execute(f"PRAGMA table_info({t})")]
    names += [s.name for s in ev.REF_SOURCES]
    names += list(ev.parse_curl_trace(b"").keys())
    names += ["via", "blob", "body", "text", "at_precision", "seconds_from_at", "second", "day"]
    for k in names:
        assert re.fullmatch(r"[A-Za-z0-9_]+", k), k
    italian = {"traccia", "corpo", "esito", "fonte", "giro", "archivio", "prova", "prove"}
    assert not italian & {n.lower() for n in names}


# --- indice reale (criteri di chiusura) ---------------------------------------------------------------------------

REAL = ev.INDEX_DB


@pytest.mark.skipif(not REAL.exists() or not os.access(REAL, os.R_OK), reason="indice reale non costruito")
def test_indice_reale_ritrova_il_robots_di_trasparenza_pa_net():
    # robots.txt di trasparenza-pa.net prima del 29/11 (criterio di chiusura di W1-12)
    hits = ev.find_trace("88fdea8f", with_runs=False)
    assert hits, "corpo 88fdea8f… non indicizzato"
    traces = [h["trace_sha256"] for h in hits]
    assert any(t.startswith("ec024cd6") for t in traces), traces
    h = next(h for h in hits if h["trace_sha256"].startswith("ec024cd6"))
    assert h["kind"] == "curl_trace" and h["url"] == "https://trasparenza-pa.net/robots.txt" and h["status"] == 200
    # con il ts della misura di cross-pvl-2026-11 (18/11 15:01:32Z) la prima è proprio ec024cd6
    near = ev.find_trace("88fdea8f…", with_runs=False, at="2026-11-18T15:01:32Z")
    assert near[0]["trace_sha256"].startswith("ec024cd6") and abs(near[0]["seconds_from_at"]) < 60
    # con la sola data (measured_on di run.json) non va in errore e ec024cd6 è fra le tracce del giorno, a distanza 0
    day = ev.find_trace("88fdea8f", with_runs=False, at="2026-11-18")
    assert any(h["trace_sha256"].startswith("ec024cd6") and h["seconds_from_at"] == 0 for h in day)
