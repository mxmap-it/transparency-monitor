"""PVL level 1 sizing: deduplicate the documenti_di_gara_link of the CIGs that have one (ROADMAP R3.1). No network.

Two levels of deduplication, both deterministic:
  url_id     sha256 of the normalised URL (lowercase scheme and host, no default port, no fragment, no "www."
             difference kept: www is a different host for DNS/TLS)
  url_model  the URL with variable parts replaced: runs of digits -> {n}, long hex/uuid tokens -> {id},
             query values -> {v} (query keys kept and sorted). One model = one platform template:
             measuring a few URLs per model tells how the whole model behaves (ANALISI A8)

Input:  cig_level0.parquet (products/pvl/level0.py) joined with link_cig.csv for the link itself.
Output: --out/summary.json, hosts.csv (by host), models.csv (by model, with 3 example URLs).
"""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit, urlunsplit

RX_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
RX_HEX = re.compile(r"\b[0-9a-fA-F]{16,}\b")
RX_NUM = re.compile(r"\d+")
INVALID = "invalid:"


def normalise(url: str) -> str:
    u = (url or "").strip().split(" | ")[0].strip()
    if not u:
        return ""
    if "://" not in u:
        u = "http://" + u
    try:
        p = urlsplit(u)
        host = (p.hostname or "").lower()
        port = p.port
    except ValueError:  # e.g. "https://www.x.it:asst-rhodense.it/": an invalid URL is a finding (C2), not noise
        return INVALID + u
    if not host:
        return INVALID + u
    netloc = host if port in (None, 80 if p.scheme.lower() == "http" else 443) else f"{host}:{port}"
    return urlunsplit((p.scheme.lower(), netloc, p.path or "/", p.query, ""))


def url_id(url: str) -> str:
    return hashlib.sha256(normalise(url).encode("utf-8")).hexdigest()


def url_model(url: str) -> str:
    n = normalise(url)
    if not n:
        return ""
    if n.startswith(INVALID):
        return "invalid-url"
    p = urlsplit(n)
    path = RX_NUM.sub("{n}", RX_HEX.sub("{id}", RX_UUID.sub("{id}", p.path)))
    q = "&".join(f"{k}={{v}}" for k in sorted({k for k, _ in parse_qsl(p.query, keep_blank_values=True)}))
    return urlunsplit((p.scheme, p.netloc, path, q, ""))


# --- link scritti male (pvl-L1-0.4, W1-3) ----------------------------------------------------------------
# `normalise` resta quella di sempre (url_id e Monitor non cambiano). Le funzioni qui sotto dicono se un link, così
# come è scritto, si può aprire con un browser (regole del WHATWG URL Standard, quelle dei browser, più la sintassi dei
# nomi a dominio) e in che forma il browser lo richiede. Un link che il browser non può aprire è `invalid_url` (C2),
# con il sottotipo `malformed_kind`; il nome del tipo di violazione, `invalid_link_malformed`, è una proposta in attesa
# di Fabio (D4).

MALFORMED_KINDS = ("scheme_invalid", "scheme_doubled", "host_invalid_chars", "host_missing", "concatenated")
RX_SCHEME = re.compile(r"^([A-Za-z][A-Za-z0-9+.\-]*):")
RX_SCHEME_SLASHES = re.compile(r"^([A-Za-z][A-Za-z0-9+.\-]*)://")
RX_TAB_NEWLINE = re.compile(r"[\t\n\r]")
RX_HOST_OK = re.compile(r"^[a-z0-9._\-]+$")  # dopo l'IDNA; il trattino basso è ammesso dal DNS: decide la misura
RX_IPV4 = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")
RX_TLD = re.compile(r"^(?:[a-z]{2,63}|xn--[a-z0-9\-]{1,59})$")
RX_DOUBLED_HOST = re.compile(r"^(?:https?|htt?ps?|hhtps?)[;:,.]?$")  # «http://https//x», «http://https;//x»
RX_DOUBLED_SCHEME = re.compile(r"^(?:https?){2,}$")                    # «httpshttps://x»
# un secondo indirizzo nel percorso: incollato a un carattere che non è «/» né «=» («…/garehttps://www.x.it/…»;
# «https://web.archive.org/web/2024/https://x» e «?url=https://x» sono legittimi), oppure dopo uno spazio o un
# separatore seguito da spazio («https://a.it/; https://b.it/», «https://a.it/ - https://b.it/»)
RX_GLUED = re.compile(r"[^/=\s;,|]https?:/{0,2}(?=[a-z0-9])", re.I)
RX_SEPARATED = re.compile(r"\s(?:[-;,|]\s*)?(?:https?:/{0,2}|www\.)[a-z0-9]|[;,|]\s+(?:https?:/{0,2}|www\.)[a-z0-9]",
                          re.I)
SPECIAL_SCHEMES = ("http", "https")
NON_WEB_SCHEMES = ("mailto", "tel", "javascript", "file", "ftp", "data", "about", "chrome", "chrome-extension")
C0_EDGES = "".join(chr(i) for i in range(0x21))  # controlli C0 e spazio, tolti ai bordi come fa il browser
# Istantanea versionata dei domini di primo livello (sezione ICANN della Public Suffix List, derivata da
# `tlds_from_psl`): la classificazione non dipende dal pacchetto `publicsuffix` del sistema, che un aggiornamento
# cambierebbe in silenzio e che sul runner della CI non c'è (verifica di W1-3, 2/12/2026).
TLDS_FILE = Path(__file__).resolve().parents[2] / "registry" / "icann_tlds.txt"
SYSTEM_PSL = Path("/usr/share/publicsuffix/public_suffix_list.dat")  # solo per rigenerare l'istantanea
# nomi riservati alla documentazione e ai test (RFC 2606): non compaiono nei link reali, li usano le fixture
RESERVED_TLDS = frozenset({"example", "test"})


def tlds_from_psl(text: str) -> frozenset[str]:
    """Domini di primo livello della sezione ICANN del testo di una Public Suffix List (in ASCII, IDNA): l'ultima
    etichetta di ogni regola prima di `===BEGIN PRIVATE DOMAINS===`."""
    out = set()
    for line in text.split("===BEGIN PRIVATE DOMAINS===")[0].splitlines():
        line = line.strip().lstrip("*.!")
        if line and not line.startswith("//"):
            tld = line.rsplit(".", 1)[-1]
            try:
                out.add(tld.encode("idna").decode("ascii").lower())
            except UnicodeError:
                continue
    return frozenset(out)


def _tlds_header(path: Path = TLDS_FILE) -> dict[str, str]:
    """Le righe `# chiave: valore` in testa all'istantanea (fonte, sha256 della fonte, conteggio)."""
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.startswith("#"):
            break
        k, sep, v = line[1:].partition(":")
        if sep and k.strip() in ("source", "source_sha256", "count"):
            out[k.strip()] = v.strip()
    return out


@lru_cache(maxsize=4)
def tlds(path: Path = TLDS_FILE) -> frozenset[str]:
    """Domini di primo livello esistenti, dall'istantanea versionata `registry/icann_tlds.txt`. Il file fa parte del
    pacchetto: se manca è un errore, non una regola che si salta in silenzio."""
    return frozenset(x.strip() for x in Path(path).read_text(encoding="utf-8").splitlines()
                     if x.strip() and not x.startswith("#"))


def tld_source() -> dict:
    """Provenienza dell'elenco dei domini di primo livello (per i manifesti dei run e della riclassificazione)."""
    h = _tlds_header()
    rel = TLDS_FILE.relative_to(TLDS_FILE.parents[2]) if TLDS_FILE.is_relative_to(TLDS_FILE.parents[2]) else TLDS_FILE
    return {"path": str(rel), "sha256": hashlib.sha256(TLDS_FILE.read_bytes()).hexdigest(), "tlds": len(tlds()),
            "source": h.get("source", ""), "source_sha256": h.get("source_sha256", "")}


def _link(url: str) -> str:
    """Il link come lo legge un browser: primo di più link (« | »), senza spazi o controlli ai bordi, senza tab e a capo;
    senza il prefisso `invalid:` che `normalise` mette ai link non normalizzabili."""
    u = (url or "").split(" | ")[0]
    if u.startswith(INVALID):
        u = u[len(INVALID):]
    return RX_TAB_NEWLINE.sub("", u).strip(C0_EDGES)


def _split(u: str) -> tuple[str, str, str] | None:
    """(schema, autorità, resto) come li legge il browser, None se lo schema non è http/https. Senza schema vale
    http, come in `normalise`; dopo lo schema le barre e le barre rovesciate iniziali si saltano tutte (stato
    «special authority ignore slashes» del WHATWG); l'autorità finisce al primo «/», «\\», «?» o «#»."""
    m = RX_SCHEME_SLASHES.match(u) or RX_SCHEME.match(u)
    scheme = m.group(1).lower() if m else ""
    if scheme in SPECIAL_SCHEMES:
        rest = u[len(scheme) + 1:]
    elif m and (RX_SCHEME_SLASHES.match(u) or scheme in NON_WEB_SCHEMES):
        return None
    else:
        scheme, rest = "http", u
    rest = rest.lstrip("/\\")
    cut = min([i for i in (rest.find(c) for c in "/\\?#") if i >= 0] or [len(rest)])
    return scheme, rest[:cut], rest[cut:]


def _public_ip(text: str) -> bool:
    """Indirizzo IP raggiungibile da Internet: no reti private, loopback, link-local, riservate, multicast. Un link a
    un indirizzo interno non si apre dall'esterno, e una richiesta dal server finirebbe nella rete del datacenter."""
    try:
        ip = ipaddress.ip_address(text)
    except ValueError:
        return False
    return ip.is_global and not ip.is_multicast


def _host_port(authority: str) -> tuple[str, str]:
    """(host, porta) dall'autorità: senza credenziali, porta dopo l'ultimo «:» (IPv6 fra quadre)."""
    a = authority.rpartition("@")[2]
    if a.startswith("["):
        host, _, port = a.partition("]")
        return host + "]", port[1:]
    host, sep, port = a.rpartition(":")
    return (host, port) if sep else (a, "")


def malformed(url: str) -> tuple[str, bool]:
    """(sottotipo, il browser non può nemmeno fare la richiesta) del difetto del link; ("", False) se non ne ha.

    Sottotipi (`MALFORMED_KINDS`):
    - `scheme_invalid`: schema diverso da http/https («htps://», «ttps://», «tender://», «chrome-extension://»,
      «www.https://», «mailto:»);
    - `scheme_doubled`: un secondo schema al posto dell'host («http://https//x», «//https//x», «https://www.https//x»,
      «httpshttps://x»);
    - `host_invalid_chars`: nell'host caratteri che nessun nome a dominio può avere (spazi, virgole, «&», «>»…),
      etichette vuote, dominio di primo livello non alfabetico («x.it_5886861», «uniroma2»), porta non numerica
      («www.x.it:asst.it»);
    - `host_missing`: host vuoto, senza lettere né cifre, indirizzo IP non pubblico («http://\\\\10.62.240.106\\…»,
      «http://192.168.0.198/»), di una sola parte («https://www/», «https://acquisirete/»,
      «http://localhost/», «\\\\fileserver\\…») o con un dominio di primo livello che non esiste nella Public Suffix
      List («acquisti.retiambiente», «x.local», «comune.x.ti»);
    - `concatenated`: due indirizzi incollati. Se la colla rompe l'host («dati.anticorruzionhttps//…») il browser
      non apre nulla; se sta nel percorso («…/garehttps://www.x.it/…», «https://a.it/; https://b.it/») il browser
      apre il primo host e decide la misura (`classify`: violazione solo se la risposta è un errore HTTP).

    Non sono difetti del link (il browser li apre, decide la misura): spazi e controlli nel percorso o nella query
    (il browser li codifica), barre rovesciate (il browser le legge come «/»), trattini bassi nell'host."""
    u = _link(url)
    if not u:
        return "host_missing", True
    if u.startswith("//"):
        first = re.split(r"[/\\?#]", u.lstrip("/\\"))[0].lower()
        return ("scheme_doubled" if RX_DOUBLED_HOST.match(first) else "scheme_invalid"), True
    m = RX_SCHEME_SLASHES.match(u)
    if m and m.group(1).lower() not in SPECIAL_SCHEMES:
        return ("scheme_doubled" if RX_DOUBLED_SCHEME.match(m.group(1).lower()) else "scheme_invalid"), True
    parts = _split(u)
    if parts is None:
        return "scheme_invalid", True
    _, authority, rest = parts
    host, port = _host_port(authority)
    host = host.lower().rstrip(".")
    if RX_DOUBLED_HOST.match(host) or RX_DOUBLED_HOST.match(authority.lower()):
        return "scheme_doubled", True
    if port and not port.isdigit():
        return "host_invalid_chars", True
    if host.startswith("["):  # IPv6 letterale, solo cifre esadecimali, «:» e «.» fra quadre
        ok = host.endswith("]") and ":" in host and re.fullmatch(r"\[[0-9a-f:.]+\]", host)
        if not ok:
            return "host_invalid_chars", True
        return ("host_missing", True) if not _public_ip(host[1:-1]) else ("", False)
    if not host.isascii():
        try:
            host = host.encode("idna").decode("ascii").lower()
        except UnicodeError:
            return "host_invalid_chars", True
    if not re.search(r"[0-9a-z]", host):
        return "host_missing", True
    if not RX_HOST_OK.match(host) or "" in host.split("."):
        return "host_invalid_chars", True
    if "." not in host:
        return "host_missing", True
    if RX_IPV4.match(host) and not _public_ip(host):
        return "host_missing", True                       # «http://\\\\10.62.240.106\\documenti»: rete interna
    if not RX_IPV4.match(host):
        tld = host.rsplit(".", 1)[1]
        if tld in SPECIAL_SCHEMES:
            return "scheme_doubled", True                 # «https://www.https//x»
        if re.search(r"https?$", tld):
            return "concatenated", True                   # «https://dati.anticorruzionhttps//x»
        if not RX_TLD.match(tld):
            return "host_invalid_chars", True
        if tlds() and tld not in tlds() and tld not in RESERVED_TLDS:
            return "host_missing", True
    path = rest.split("#")[0]
    if RX_GLUED.search(path.split("?")[0]) or RX_SEPARATED.search(path):
        return "concatenated", False
    return "", False


def malformed_kind(url: str) -> str:
    """Sottotipo del difetto del link (`malformed`), "" se il link è scritto bene."""
    return malformed(url)[0]


# Caratteri che il browser codifica (%XX) nel percorso e nella query, oltre ai controlli, allo spazio e ai caratteri
# non ASCII (in UTF-8). Sono quelli che Chromium headless codifica davvero, osservati il 2/12/2026 su un server locale
# (verifica di W1-3): percorso `/p a"b<c>d`e{f}g|h^i[j]k'l` → `/p%20a%22b%3Cc%3Ed%60e%7Bf%7Dg%7Ch%5Ei[j]k'l`, query
# `q a"b<c>d`e{f}g|h^i[j]k'l` → `q%20a%22b%3Cc%3Ed`e{f}g|h^i[j]k%27l`. Le parentesi quadre restano come sono: curl le
# riceve con --globoff (level1.fetch), altrimenti le leggerebbe come intervalli.
PATH_ENCODE = frozenset('"<>`{}|^')
QUERY_ENCODE = frozenset("\"<>'")


def _encode(s: str, extra: frozenset[str]) -> str:
    out = []
    for ch in s:
        if ch == " " or ord(ch) < 0x20 or ord(ch) == 0x7F or ch in extra:
            out.append(f"%{ord(ch):02X}")
        elif not ch.isascii():
            out.append("".join(f"%{b:02X}" for b in ch.encode("utf-8", "surrogatepass")))
        else:
            out.append(ch)
    return "".join(out)


def browser_form(url: str) -> str:
    """L'URL come lo richiede un browser, "" se il browser non può fare la richiesta (`malformed`): barre rovesciate
    → «/» prima della query; nel percorso e nella query codificati (%XX) i controlli, lo spazio, i caratteri non ASCII
    (UTF-8) e quelli che Chromium codifica (`PATH_ENCODE`, `QUERY_ENCODE`); frammento tolto, barre in più dopo lo
    schema tolte, schema http per i link che non lo hanno (come `normalise`). I «%» già presenti restano."""
    if malformed(url)[1]:
        return ""
    scheme, authority, rest = _split(_link(url))
    rest = rest.partition("#")[0]
    path, q, query = rest.partition("?")
    return (f"{scheme}://{authority}{_encode(path.replace(chr(92), '/'), PATH_ENCODE) or '/'}"
            f"{q}{_encode(query, QUERY_ENCODE)}")


def normalise_strict(url: str) -> str:
    """Come `normalise`, ma rifiuta (prefisso `invalid:`) ogni link per cui un browser non può fare la richiesta
    (`malformed`: spazi, virgole o barre rovesciate nell'host, schemi diversi da http/https, host senza dominio,
    indirizzi incollati nell'host) e per gli altri normalizza la forma che il browser richiede (`browser_form`).
    `normalise` resta invariata (url_id e Monitor non cambiano)."""
    if malformed(url)[1]:
        return INVALID + _link(url)
    return normalise(browser_form(url))


def run(level0: Path, pvl: Path, out: Path, threads: int = 2, memory: str = "4GB") -> dict:
    import duckdb

    out.mkdir(parents=True, exist_ok=True)
    c = duckdb.connect()
    c.execute(f"SET memory_limit='{memory}'; SET threads={threads}; SET preserve_insertion_order=false; "
              f"SET temp_directory='{out / 'tmp'}'")
    c.execute(f"""CREATE TABLE links AS
      SELECT p.cig, any_value(trim(split_part(p.documenti_di_gara_link, ' | ', 1))) link
      FROM read_csv('{pvl}', header=true, all_varchar=true) p
      JOIN (SELECT cig FROM '{level0}' WHERE outcome = 'ok_has_link') o USING (cig)
      WHERE coalesce(p.documenti_di_gara_link, '') <> '' GROUP BY p.cig""")
    # normalise/url_model in Python (the tested functions), in batches, through a temporary CSV:
    # DuckDB Python UDFs would need numpy, not worth a dependency
    import csv
    tmpcsv = out / "tmp" / "normalised.csv"
    tmpcsv.parent.mkdir(parents=True, exist_ok=True)
    cur = c.execute("SELECT link, count(*) cigs FROM links GROUP BY link")
    with tmpcsv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["url", "model", "host", "cigs"])
        while rows := cur.fetchmany(50_000):
            for link, n in rows:
                u = normalise(link)
                valid = bool(u) and not u.startswith(INVALID)
                w.writerow([u, url_model(u), (urlsplit(u).hostname or "") if valid else "", n])
    c.execute(f"""CREATE TABLE d AS SELECT url, any_value(model) model, any_value(host) host, sum(cigs::BIGINT) cigs
      FROM read_csv('{tmpcsv}', header=true, all_varchar=true) GROUP BY url""")
    tmpcsv.unlink()
    tot = c.execute("""SELECT (SELECT count(*) FROM links), count(*), count(DISTINCT model), count(DISTINCT host)
                       FROM d WHERE url <> ''""").fetchone()
    c.execute(f"""COPY (SELECT host, sum(cigs) cigs, count(*) urls, count(DISTINCT model) models
      FROM d WHERE url <> '' GROUP BY 1 ORDER BY 2 DESC) TO '{out / 'hosts.csv'}' (HEADER)""")
    c.execute(f"""COPY (SELECT model, any_value(host) host, sum(cigs) cigs, count(*) urls,
        list(url ORDER BY cigs DESC)[1:3] examples
      FROM d WHERE url <> '' GROUP BY 1 ORDER BY 3 DESC) TO '{out / 'models.csv'}' (HEADER)""")
    top = c.execute("""WITH m AS (SELECT model, sum(cigs) n FROM d WHERE url <> '' GROUP BY 1),
        r AS (SELECT n, sum(n) OVER (ORDER BY n DESC ROWS UNBOUNDED PRECEDING) acc, sum(n) OVER () t FROM m)
      SELECT count(*) FILTER (WHERE acc - n < t * 0.5), count(*) FILTER (WHERE acc - n < t * 0.9) FROM r""").fetchone()
    inv = c.execute("SELECT count(*), coalesce(sum(cigs), 0) FROM d WHERE model = 'invalid-url'").fetchone()
    s = {"schema": "visibilita-pa.pvl.dedup/0.1", "cigs_with_link": tot[0], "distinct_urls": tot[1],
         "invalid_urls": inv[0], "cigs_with_invalid_url": inv[1],
         "url_models": tot[2], "hosts": tot[3],
         "models_covering_50pct_cigs": top[0], "models_covering_90pct_cigs": top[1]}
    (out / "summary.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    return s


def main(argv=None) -> int:
    root = Path(__file__).resolve().parents[3]
    home = Path(os.path.expanduser("~"))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--level0", type=Path, default=root / "lavoro" / "pvl-level0" / "cig_level0.parquet")
    ap.add_argument("--pvl", type=Path, default=home / "analisi-spesa-ict" / "lavoro" / "pvl" / "link_cig.csv")
    ap.add_argument("--out", type=Path, default=root / "lavoro" / "pvl-dedup")
    a = ap.parse_args(argv)
    print(json.dumps(run(a.level0, a.pvl, a.out), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
