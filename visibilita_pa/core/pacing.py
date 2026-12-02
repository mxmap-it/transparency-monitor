"""Pacing per IP di destinazione (ROADMAP R0.2), condiviso fra processi (W1-0, versione ops-pace-0.2).

Una richiesta alla volta e almeno `interval` secondi fra due richieste verso lo stesso
**indirizzo IP**, qualunque sia il nome host: due host sullo stesso server condividono
lo stesso turno (lezione della beta: 509 Spaggiari, DIAGNOSI riga 1). IPv6 raggruppa
per /64. Se il DNS non risolve, la chiave ripiega sul nome host.

Dal 1/12/2026 (W1-0, OPS-02) il turno vale per **tutti i processi che usano questo Pacer**, non solo dentro il
processo: il 1/12 la rimisura di trasparenza-pa.net e il pilota FOIA colpivano lo stesso IP da due processi, ciascuno
col suo ritmo. Chi distanzia le richieste da sé (confirm_sites.py e validate_control.py con `time.sleep(5)`,
tools/legacy_govit.py, le connessioni openssl di core/tls_aia.py) resta fuori finché non adotta il Pacer. Lo stato sta
in `lavoro/pacing/pacing.sqlite` (tabella `pace`: chiave IP → `next_ts`, turno in corso con `holder` e `lease_until`;
ogni presa in `BEGIN IMMEDIATE`). Se il DB non è disponibile (permessi, disco, lock bloccato) il Pacer ripiega sul
ritmo in memoria, lo scrive su stderr e riprova il DB dopo 10 minuti; quando il DB torna (o all'uscita del processo)
il ripiego si registra nella tabella `fallback` (processo, lavoro, inizio, fine, turni, errore) e `status` lo mostra.

Eccezione dichiarata alla regola «DB in WAL solo come mxmap.it»: questo DB lo scrive ogni utente che fa richieste col
Pacer (mxmap.it e ubuntu: i lavori col Chrome condiviso girano solo come ubuntu). Il DB è 664 e SQLite crea `-wal` e
`-shm` con lo stesso modo; le ACL predefinite di `lavoro/pacing/` danno rw a entrambi gli utenti. `status` mostra
proprietario e modo dei tre file.

Budget (OPS-21): ogni richiesta si conta per giorno UTC, chiave e lavoro (tabella `budget`). Un tetto per chiave e
giorno (tutti i lavori insieme) si configura con `daily_budget=` o `VPA_PACING_DAILY_BUDGET`; oltre il tetto il
turno solleva `BudgetExhausted` e il rifiuto si registra. Senza tetto (predefinito) nulla cambia per i chiamanti.

Interfaccia compatibile con `comune.Ritmo` (che resta solo per compatibilità):

    pacer = Pacer()
    with pacer(host):
        ... una richiesta ...
    pacer.backoff(host, 60)   # dopo 429/509: nessuna richiesta a quell'IP per 60 s (anche dagli altri processi)

Variabili d'ambiente: `VPA_PACING_DB` (percorso del DB; `off` = solo ritmo nel processo),
`VPA_PACING_DAILY_BUDGET` (tetto per chiave e giorno). Stato: `python -m visibilita_pa.core.pacing status`.
"""
from __future__ import annotations

import atexit
import ipaddress
import os
import re
import socket
import sqlite3
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

PACING_VERSION = "ops-pace-0.4"  # 0.4: solo il tetto per notte del tunnel (D8 g1); 0.3: slot (W1-1); ritmo invariato
ENV_DB = "VPA_PACING_DB"
ENV_BUDGET = "VPA_PACING_DAILY_BUDGET"
LEASE_MAX = 300.0     # s: un turno tenuto più a lungo (anche da un processo vivo) si considera abbandonato
POLL = 0.2            # s: tra due letture quando un altro processo ha il turno sullo stesso IP
RETRY_SHARED = 600.0  # s: dopo un errore del DB si torna a provarlo

SCHEMA = """
CREATE TABLE IF NOT EXISTS pace(
  key TEXT PRIMARY KEY,                 -- IP (IPv4), rete /64 (IPv6) o host:<nome>
  next_ts REAL NOT NULL DEFAULT 0,      -- epoch UTC: prima apertura possibile della prossima richiesta
  holder TEXT,                          -- "pid:token" del turno in corso, NULL se libero
  lease_until REAL NOT NULL DEFAULT 0,  -- oltre questo istante il turno si considera abbandonato
  last_job TEXT,
  updated REAL);
CREATE TABLE IF NOT EXISTS budget(
  day TEXT NOT NULL, key TEXT NOT NULL, job TEXT NOT NULL,
  requests INTEGER NOT NULL DEFAULT 0, refused INTEGER NOT NULL DEFAULT 0, cap INTEGER,
  PRIMARY KEY(day, key, job));
CREATE TABLE IF NOT EXISTS fallback(    -- ops-pace-0.2: periodi di ritmo solo nel processo (DB non disponibile)
  pid INTEGER NOT NULL, job TEXT, started REAL NOT NULL, ended REAL NOT NULL,
  turns INTEGER NOT NULL DEFAULT 0, error TEXT, recorded REAL);
"""


class BudgetExhausted(RuntimeError):
    """Il tetto giornaliero di richieste verso questa chiave è raggiunto (si registra in `budget.refused`)."""


def _resolve(host: str) -> str:
    """Primo indirizzo del host, IPv4 preferito (le scansioni del progetto viaggiano in IPv4)."""
    for fam in (socket.AF_INET, socket.AF_INET6):
        try:
            return socket.getaddrinfo(host, 443, fam, socket.SOCK_STREAM)[0][4][0]
        except OSError:
            continue
    raise OSError(f"nessun indirizzo per {host}")


def default_db_path() -> Path | None:
    """DB condiviso: `VPA_PACING_DB` se impostata (`off`/vuota = nessuno), altrimenti lavoro/pacing/pacing.sqlite.
    Dentro pytest (`PYTEST_CURRENT_TEST`) il DB vero non si usa mai: i test passano un percorso esplicito."""
    v = os.environ.get(ENV_DB)
    if v is not None:
        return None if v.strip().lower() in ("", "off", "0", "none") else Path(v)
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return None
    from visibilita_pa.core.common import ROOT
    return Path(ROOT) / "lavoro" / "pacing" / "pacing.sqlite"


def _env_budget() -> int | None:
    v = (os.environ.get(ENV_BUDGET) or "").strip()
    return int(v) if v.isdigit() and int(v) > 0 else None


_SUBCOMMAND = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")


def _default_job() -> str:
    """Nome del lavoro per il registro del budget: script e sottocomando (es. «discovery run», «countercheck run»).
    Sottocomando = il primo argomento che non è un'opzione, solo se è una parola (niente punti né barre): un nome di
    file o un URL non diventa un lavoro a sé (ops-pace-0.2; prima «archive_norm dlgs36-art111.html»)."""
    argv = list(sys.argv or [""])
    p = Path(argv[0] or "python")
    name = p.parent.name if p.stem == "__main__" else p.stem
    first = next((a for a in argv[1:] if a and not a.startswith("-")), "")
    sub = first if _SUBCOMMAND.fullmatch(first) else ""
    return " ".join(x for x in (name, sub) if x)[:60] or "python"


def _utc_day() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (PermissionError, OverflowError):
        return True
    return True


def _holder_alive(holder: str) -> bool:
    try:
        return _alive(int(holder.split(":", 1)[0]))
    except ValueError:
        return False


_tls = threading.local()
_init_lock = threading.Lock()
_initialised: set[str] = set()


def _conn(path: Path) -> sqlite3.Connection:
    """Una connessione per filo e per DB (sqlite3 non condivide le connessioni fra fili)."""
    cache = getattr(_tls, "conns", None)
    if cache is None:
        cache = _tls.conns = {}
    c = cache.get(str(path))
    if c is None:
        path.parent.mkdir(parents=True, exist_ok=True)
        new = not path.exists()
        c = sqlite3.connect(str(path), timeout=30, isolation_level=None, check_same_thread=False)
        try:
            if new and path.stat().st_uid == os.getuid():
                os.chmod(path, 0o664)  # -wal/-shm ereditano i permessi: scrivibili da mxmap.it e ubuntu (ACL)
        except OSError:
            pass
        c.execute("PRAGMA busy_timeout=30000")
        with _init_lock:
            if str(path) not in _initialised:
                _init_schema(c)
                _initialised.add(str(path))
        c.execute("PRAGMA synchronous=NORMAL")
        cache[str(path)] = c
    return c


def _init_schema(c: sqlite3.Connection, attempts: int = 100) -> None:
    """WAL e tabelle. Il passaggio a WAL non aspetta col busy_timeout: due processi che creano il DB insieme si
    ritrovano «locked» subito, quindi si riprova per qualche secondo."""
    for i in range(attempts):
        try:
            if c.execute("PRAGMA journal_mode").fetchone()[0].lower() != "wal":
                c.execute("PRAGMA journal_mode=WAL")
            c.executescript(SCHEMA)
            return
        except sqlite3.OperationalError as exc:
            if "locked" not in str(exc) or i == attempts - 1:
                raise
            time.sleep(0.05)


def _drop_conn(path: Path) -> None:
    cache = getattr(_tls, "conns", None) or {}
    c = cache.pop(str(path), None)
    if c is not None:
        try:
            c.close()
        except sqlite3.Error:
            pass


class Pacer:
    def __init__(self, interval: float | None = None, resolver=None, shared: bool | str | Path = True,
                 daily_budget: int | None = None, job: str | None = None):
        """shared: True = DB condiviso predefinito (`default_db_path`), False = solo nel processo, oppure un percorso.
        Con `interval` ≤ 0 non c'è niente da distanziare e il DB non si usa."""
        if interval is None:
            from visibilita_pa.core.common import HOST_INTERVAL
            interval = HOST_INTERVAL
        self.interval = float(interval)
        self._resolver = resolver or _resolve
        self._lock = threading.Lock()
        self._keys: dict[str, tuple[threading.Lock, list[float]]] = {}
        self._host_key: dict[str, str] = {}
        if self.interval <= 0 or shared is False:
            self.db_path = None
        elif shared is True:
            self.db_path = default_db_path()
        else:
            self.db_path = Path(shared)
        self.daily_budget = daily_budget if daily_budget is not None else _env_budget()
        self.job = job or _default_job()
        self._shared_off_until = 0.0
        self.shared_error = ""
        self._mem_budget: dict[tuple[str, str], int] = {}
        self._fallback: dict | None = None  # ripiego in corso: inizio, turni, errore (si registra quando il DB torna)
        self._atexit = False

    @property
    def shared(self) -> bool:
        """Vero se il prossimo turno passa dal DB condiviso."""
        return self.db_path is not None and time.monotonic() >= self._shared_off_until

    def key_for(self, host: str) -> str:
        """Chiave di pacing del host: IP (IPv4) o rete /64 (IPv6); `host:<nome>` se il DNS non risolve."""
        host = (host or "").strip().lower()
        if not host:
            return "host:"
        with self._lock:
            k = self._host_key.get(host)
        if k:
            return k
        try:
            addr = ipaddress.ip_address(self._resolver(host))
            k = str(addr) if addr.version == 4 else str(ipaddress.ip_network(f"{addr}/64", strict=False))
        except (OSError, ValueError):
            k = "host:" + host
        with self._lock:
            self._host_key[host] = k
        return k

    def _slot(self, key: str):
        with self._lock:
            if key not in self._keys:
                self._keys[key] = (threading.Lock(), [0.0])
            return self._keys[key]

    def __call__(self, host: str):
        key = self.key_for(host)
        lk, last = self._slot(key)
        return _Turn(self, key, lk, last)

    def backoff(self, host: str, seconds: float) -> None:
        """Dopo un 429/509: la prossima richiesta verso quell'IP attende almeno `seconds` da adesso (tutti i processi)."""
        key = self.key_for(host)
        lk, last = self._slot(key)
        with lk:
            last[0] = max(last[0], time.monotonic() + seconds - self.interval)
        if self.shared:
            try:
                c = _conn(self.db_path)
                now = time.time()
                c.execute("INSERT INTO pace(key, next_ts, updated) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET "
                          "next_ts = MAX(next_ts, excluded.next_ts), updated = excluded.updated",
                          (key, now + seconds, now))
            except (sqlite3.Error, OSError) as exc:
                self._disable_shared(exc)

    # --- DB condiviso -----------------------------------------------------------------------------------------

    def _disable_shared(self, exc: BaseException) -> None:
        self._shared_off_until = time.monotonic() + RETRY_SHARED
        self.shared_error = f"{type(exc).__name__}: {exc}"[:300]
        if self._fallback is None:
            self._fallback = {"started": time.time(), "turns": 0, "error": self.shared_error}
        else:
            self._fallback["error"] = self.shared_error
        if not self._atexit:
            atexit.register(self._record_fallback)
            self._atexit = True
        if self.db_path is not None:
            _drop_conn(self.db_path)
        print(f"pacing: DB condiviso {self.db_path} non disponibile ({self.shared_error}): ritmo solo nel processo "
              f"per {int(RETRY_SHARED)} s", file=sys.stderr, flush=True)

    def _record_fallback(self) -> None:
        """Scrive nel DB il ripiego in memoria appena finito (o ancora in corso all'uscita). Mai un errore: se il DB
        non si scrive ancora, il ripiego resta in attesa (e su stderr c'è già la riga)."""
        fb = self._fallback
        if fb is None or self.db_path is None or not self.db_path.exists():
            return  # nessun DB nuovo creato solo per registrare il ripiego
        try:
            c = _conn(self.db_path)
            now = time.time()
            c.execute("INSERT INTO fallback(pid, job, started, ended, turns, error, recorded) VALUES(?,?,?,?,?,?,?)",
                      (os.getpid(), self.job, fb["started"], now, fb["turns"], fb["error"], now))
            self._fallback = None
        except (sqlite3.Error, OSError):
            _drop_conn(self.db_path)

    @staticmethod
    def _wait_for(row, now: float) -> float:
        if row is None:
            return 0.0
        next_ts, holder, lease_until = row
        if holder and lease_until > now and _holder_alive(holder):
            return min(POLL, lease_until - now)  # turno in corso altrove: si rilegge fra poco
        return max(0.0, next_ts - now)

    def _count(self, c: sqlite3.Connection, key: str) -> None:
        """Dentro la transazione: tetto del giorno per la chiave (tutti i lavori), poi +1 al lavoro."""
        day = _utc_day()
        if self.daily_budget:
            total = c.execute("SELECT COALESCE(SUM(requests), 0) FROM budget WHERE day = ? AND key = ?",
                              (day, key)).fetchone()[0]
            if total >= self.daily_budget:
                c.execute("INSERT INTO budget(day, key, job, refused, cap) VALUES(?,?,?,1,?) ON CONFLICT(day, key, job) "
                          "DO UPDATE SET refused = refused + 1, cap = excluded.cap", (day, key, self.job, self.daily_budget))
                c.execute("COMMIT")
                raise BudgetExhausted(f"{key}: {total} richieste oggi, tetto {self.daily_budget}")
        c.execute("INSERT INTO budget(day, key, job, requests, cap) VALUES(?,?,?,1,?) ON CONFLICT(day, key, job) "
                  "DO UPDATE SET requests = requests + 1, cap = excluded.cap", (day, key, self.job, self.daily_budget))

    def _take_shared(self, key: str) -> str | None:
        """Aspetta il turno sull'IP in tutti i processi e lo prende; None se il DB non è disponibile (ripiego)."""
        token = f"{os.getpid()}:{uuid.uuid4().hex[:12]}"
        try:
            c = _conn(self.db_path)
            sel = "SELECT next_ts, holder, lease_until FROM pace WHERE key = ?"
            while True:
                wait = self._wait_for(c.execute(sel, (key,)).fetchone(), time.time())
                if wait > 0:
                    time.sleep(wait)
                    continue
                c.execute("BEGIN IMMEDIATE")
                try:
                    now = time.time()
                    if self._wait_for(c.execute(sel, (key,)).fetchone(), now) > 0:
                        c.execute("ROLLBACK")
                        continue
                    self._count(c, key)
                    c.execute("INSERT INTO pace(key, holder, lease_until, last_job, updated) VALUES(?,?,?,?,?) "
                              "ON CONFLICT(key) DO UPDATE SET holder = excluded.holder, lease_until = "
                              "excluded.lease_until, last_job = excluded.last_job, updated = excluded.updated",
                              (key, token, now + LEASE_MAX, self.job, now))
                    c.execute("COMMIT")
                    if self._fallback is not None:
                        self._record_fallback()  # il DB è tornato: il ripiego finisce qui
                    return token
                except BudgetExhausted:
                    raise
                except BaseException:
                    if c.in_transaction:
                        c.execute("ROLLBACK")
                    raise
        except (sqlite3.Error, OSError) as exc:
            self._disable_shared(exc)
            return None

    def _release_shared(self, key: str, token: str) -> None:
        try:
            c = _conn(self.db_path)
            now = time.time()
            c.execute("UPDATE pace SET next_ts = MAX(next_ts, ?), "
                      "lease_until = CASE WHEN holder = ? THEN 0 ELSE lease_until END, "
                      "holder = CASE WHEN holder = ? THEN NULL ELSE holder END, updated = ? WHERE key = ?",
                      (now + self.interval, token, token, now, key))
        except (sqlite3.Error, OSError) as exc:
            self._disable_shared(exc)

    def _count_memory(self, key: str) -> None:
        k = (_utc_day(), key)
        n = self._mem_budget.get(k, 0)
        if self.daily_budget and n >= self.daily_budget:
            raise BudgetExhausted(f"{key}: {n} richieste oggi, tetto {self.daily_budget} (ritmo nel processo)")
        self._mem_budget[k] = n + 1


class _Turn:
    def __init__(self, pacer: Pacer, key: str, lk: threading.Lock, last: list[float]):
        self._p, self._key, self._lk, self._last = pacer, key, lk, last
        self._token: str | None = None

    def __enter__(self):
        self._lk.acquire()  # un filo per IP dentro il processo; fra processi decide il DB
        try:
            wait = self._last[0] + self._p.interval - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._token = self._p._take_shared(self._key) if self._p.shared else None
            if self._token is None:
                self._p._count_memory(self._key)
                if self._p._fallback is not None:
                    self._p._fallback["turns"] += 1
        except BaseException:
            self._lk.release()
            raise

    def __exit__(self, *a):
        try:
            if self._token is not None:
                self._p._release_shared(self._key, self._token)
        finally:
            self._token = None
            self._last[0] = time.monotonic()
            self._lk.release()


def _file_info(path: Path) -> dict:
    """Proprietario e modo dei file del DB (il DB, -wal, -shm): li scrivono più utenti (eccezione dichiarata)."""
    import pwd
    out = {}
    for p in (Path(path), Path(f"{path}-wal"), Path(f"{path}-shm")):
        try:
            st = p.stat()
        except OSError:
            continue
        try:
            owner = pwd.getpwuid(st.st_uid).pw_name
        except KeyError:
            owner = str(st.st_uid)
        out[p.name] = {"owner": owner, "mode": oct(st.st_mode & 0o777)}
    return out


def status(path: Path | None = None, day: str | None = None, top: int = 20) -> dict:
    """Turni in corso, richieste del giorno per chiave e ripieghi in memoria del giorno (sola lettura)."""
    path = path or default_db_path()
    if path is None or not Path(path).exists():
        return {"version": PACING_VERSION, "db": str(path), "exists": False}
    day = day or _utc_day()
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=30)
    try:
        now = time.time()
        busy = [dict(zip(("key", "holder", "lease_s", "job"), r)) for r in c.execute(
            "SELECT key, holder, ROUND(lease_until - ?, 1), last_job FROM pace WHERE holder IS NOT NULL", (now,))]
        per_key = [dict(zip(("key", "requests", "refused", "jobs"), r)) for r in c.execute(
            "SELECT key, SUM(requests), SUM(refused), GROUP_CONCAT(job, ', ') FROM budget WHERE day = ? "
            "GROUP BY key ORDER BY SUM(requests) DESC LIMIT ?", (day, top))]
        per_job = dict(c.execute("SELECT job, SUM(requests) FROM budget WHERE day = ? GROUP BY job", (day,)).fetchall())
        keys = c.execute("SELECT COUNT(*) FROM pace").fetchone()[0]
        try:  # DB creato dalla 0.1: la tabella arriva col primo processo 0.2
            fallbacks = [dict(zip(("pid", "job", "started", "ended", "turns", "error"), r)) for r in c.execute(
                "SELECT pid, job, datetime(started, 'unixepoch'), datetime(ended, 'unixepoch'), turns, error "
                "FROM fallback WHERE date(ended, 'unixepoch') = ? ORDER BY ended", (day,))]
        except sqlite3.OperationalError:
            fallbacks = []
    finally:
        c.close()
    return {"version": PACING_VERSION, "db": str(path), "day": day, "files": _file_info(path), "keys": keys,
            "busy": busy, "requests_by_job": per_job, "top_keys": per_key, "fallbacks": fallbacks}


def main(argv: list[str] | None = None) -> int:
    import argparse
    import json
    ap = argparse.ArgumentParser(description="Ritmo condiviso fra processi: stato del DB (sola lettura)")
    ap.add_argument("command", choices=["status"])
    ap.add_argument("--day", default=None, help="giorno UTC AAAA-MM-GG (predefinito: oggi)")
    ap.add_argument("--top", type=int, default=20)
    a = ap.parse_args(argv)
    print(json.dumps(status(day=a.day, top=a.top), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
