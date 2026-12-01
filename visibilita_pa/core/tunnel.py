"""Slot condivisi del tunnel residenziale (W1-0, OPS-03 e AT-M1; versione ops-pace-0.3, adozione della controprova W1-1).

Il tunnel di casa (SOCKS 127.0.0.1:1080, /opt/residenziale/LEGGIMI.md) regge al massimo 3 connessioni per tutto
il progetto, solo nella finestra notturna 00:00-07:00 Europe/Rome (decisione di Fabio, 30/11). Ogni connessione è
uno slot: un lock `flock` su `lavoro/residential/tunnel-slot-{1,2,3}.lock`, liberato dal kernel anche se il processo
muore. Uso:

    from visibilita_pa.core import tunnel
    slot = tunnel.acquire_slot("blacklist-check")          # None: fuori finestra, nessuno slot libero, priorità
    if slot is None:
        ...                                                # niente casa: si registra perché, non si ripiega
    with slot:
        ... una connessione via casa ...
        if slot.should_yield():                            # finestra chiusa, o un lavoro più importante aspetta
            break                                          # e il tunnel è pieno: si lascia il posto

Regole:
- **Finestra.** Fuori da 00:00-07:00 Europe/Rome `acquire_slot` restituisce None. Uno slot preso prima delle 07:00
  non scade da solo (il flock resta finché il processo lo tiene): dalle 07:00 `Slot.expired()` e `Slot.should_yield()`
  sono veri e chi tiene lo slot li guarda prima di ogni connessione via casa. `python -m visibilita_pa.core.tunnel
  pids` elenca chi tiene uno slot, per fermarlo da fuori (residential_night_stop.sh).
- **Tetto.** Slot tenuti + connessioni dei lavori che non usano ancora gli slot (`LEGACY_JOBS`, riconosciuti dalla
  riga di comando come in `discovery.TUNNEL_JOBS`) ≤ `MAX_CONNECTIONS`. La decisione si prende sotto un lock di
  ammissione (`tunnel-admission.lock`): due lavori che chiedono insieme non superano mai il tetto. I lavori legacy
  che partono da soli (il watchdog avvia la controprova alle 00:00 senza chiedere) restano fuori da questa garanzia
  finché non adottano `acquire_slot` (W1-1); quando un lavoro adotta gli slot si toglie da `LEGACY_JOBS`. Dalla
  ops-pace-0.3 la controprova (residential-countercheck-0.2) prende uno slot per filo: resta in `LEGACY_JOBS` per i
  processi avviati prima, ma chi tiene uno slot e i suoi lanciatori (`bash -c`, `flock`, `nice`) non contano più come
  legacy, e nemmeno i lanciatori di chi chiede lo slot. Dalla
  ops-pace-0.2 contano anche `map … --ladder` (AT-M1: tunnel a ogni ora, fino a `--parallel` connessioni) e
  `tools/residential/run_cases_tunnel.py` (fino a 24 fili), finché W1-2 non adotta gli slot.
- **Priorità** (`PRIORITY`, dalla più alta): controprova > cross-pvl-residential > ripassi indicepa > L5 dell'imbuto >
  AT-04 da casa > blacklist_check > scala di map (`--ladder`, coda residenziale del recheck) > L5 FOIA. Chi aspetta
  (`wait` > 0) lascia un segnale in `tunnel-wait/`; un lavoro di priorità più bassa non prende uno slot finché un
  lavoro più importante aspetta, e chi tiene uno slot lo vede con `Slot.should_yield()`. Nessuna prelazione forzata.
- L'L5 dell'imbuto non prende slot (file di (a)): conta gli slot con `slots_in_use()` in aggiunta ai suoi processi, e
  qui conta come lavoro legacy da 3 connessioni (non si sa quante ne usa davvero: si sta dal lato sicuro). I lavori
  legacy che i suoi `TUNNEL_JOBS` non conoscono li somma con `legacy_connections(except_fragments=...)`.
"""
from __future__ import annotations

import errno
import fcntl
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TUNNEL_VERSION = "ops-pace-0.3"
MAX_CONNECTIONS = 3
NIGHT_WINDOW = (0, 7)  # ore Europe/Rome (decisione di Fabio, 30/11)
TZ = ZoneInfo("Europe/Rome")
SOCKS_PORT = 1080

_ROOT = Path(__file__).resolve().parents[2]
SLOT_DIR = _ROOT / "lavoro" / "residential"
WAIT_SUBDIR = "tunnel-wait"
ADMISSION_LOCK = "tunnel-admission.lock"

# dalla più importante alla meno importante (W1-0, correzione del critico §5 A)
PRIORITY = ("countercheck", "cross-pvl-residential", "indicepa-recheck", "at-discovery-l5", "at-04-home",
            "blacklist-check", "map-ladder", "foia-l5")

# lavori via casa che oggi non prendono slot: (espressione regolare cercata dopo «python» nella riga di comando, come
# `pgrep -f`, lavoro, connessioni al massimo). I frammenti letterali sono quelli di discovery.TUNNEL_JOBS, scritti con
# re.escape: `legacy_jobs(except_fragments=...)` li riconosce così.
# la controprova 0.2 prende gli slot: questa voce conta solo un processo 0.1 ancora vivo (chi tiene uno slot è escluso)
LEGACY_JOBS = ((re.escape("countercheck.py run"), "countercheck", 3),
               (re.escape("map cross-pvl-residential"), "cross-pvl-residential", 1),
               (re.escape("confirm_sites.py --retry-errors"), "indicepa-recheck", 1),
               (re.escape("confirm_sites.py --recheck-home-errors"), "indicepa-recheck", 1),
               (re.escape("validate_control.py --recheck-home-errors"), "indicepa-recheck", 1),
               (re.escape("discovery residential"), "at-discovery-l5", 3),
               # ops-pace-0.2: usano il tunnel a ogni ora, senza finestra né slot (AT-M1), finché W1-2 non li adotta.
               # La scala di map va via casa per ogni candidato blocked_waf_ip, con fino a --parallel fili: 3 = pieno.
               (r"at[./]map(?:\.py)? \w+ .*--ladder", "map-ladder", 3),
               # probe-0.2, la controprova di prima (case_list via casa, fino a 24 fili): 3 = pieno
               (re.escape("run_cases_tunnel.py"), "countercheck", 3))


def slot_paths(base: Path | None = None) -> list[Path]:
    base = base or SLOT_DIR
    return [base / f"tunnel-slot-{i}.lock" for i in range(1, MAX_CONNECTIONS + 1)]


def in_night_window(now: datetime | None = None) -> bool:
    """Vero tra le 00:00 e le 07:00 Europe/Rome (stessa regola di discovery e jobs_watchdog.sh)."""
    now = (now or datetime.now(TZ)).astimezone(TZ)
    return NIGHT_WINDOW[0] <= now.hour < NIGHT_WINDOW[1]


def tunnel_up(port: int = SOCKS_PORT, timeout: int = 25) -> bool:
    """Prova vera del tunnel (una richiesta che esce davvero da casa, DNS remoto): una porta aperta non basta."""
    for target in ("https://www.google.com/generate_204", "https://www.wikipedia.org/"):
        r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", str(timeout), "--proxy",
                            f"socks5h://127.0.0.1:{port}", target], capture_output=True)
        if r.returncode == 0:
            return True
    return False


# --- chi tiene il tunnel -------------------------------------------------------------------------------------

def _locked_files() -> set[tuple[int, int, int]] | None:
    """(major, minor, inode) dei file con un lock flock esclusivo, da /proc/locks: si legge senza toccare i lock
    (una prova con flock -n potrebbe far fallire un acquisto concorrente). None se /proc/locks non si legge."""
    try:
        text = Path("/proc/locks").read_text()
    except OSError:
        return None
    out = set()
    for line in text.splitlines():
        parts = line.split()
        if "->" in parts or len(parts) < 6 or parts[1] != "FLOCK" or parts[3] != "WRITE":
            continue
        try:
            maj, mnr, ino = parts[5].split(":")
            out.add((int(maj, 16), int(mnr, 16), int(ino)))
        except ValueError:
            continue
    return out


def _is_locked(path: Path, locked: set | None) -> bool:
    try:
        st = path.stat()
    except FileNotFoundError:
        return False
    if locked is not None:
        return (os.major(st.st_dev), os.minor(st.st_dev), st.st_ino) in locked
    try:  # ripiego senza /proc/locks: prova non bloccante in lettura condivisa
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return True  # non si sa: dal lato sicuro
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    except OSError:
        return True
    finally:
        os.close(fd)


def _holder(path: Path) -> dict:
    try:
        return json.loads(path.read_text() or "{}")
    except (OSError, ValueError):
        return {}


def held_slots(base: Path | None = None) -> list[dict]:
    """Slot tenuti ora: [{slot, job, pid, since}] (job e pid scritti da chi tiene lo slot)."""
    locked = _locked_files()
    out = []
    for i, p in enumerate(slot_paths(base), 1):
        if _is_locked(p, locked):
            out.append({"slot": i, **_holder(p)})
    return out


def slots_in_use(base: Path | None = None) -> int:
    """Numero di slot del tunnel tenuti ora (ogni slot è una connessione). Lo somma anche l'L5 dell'imbuto."""
    return len(held_slots(base))


def _cmdlines() -> list[tuple[int, str]]:
    out = []
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            raw = (d / "cmdline").read_bytes()
        except OSError:
            continue
        if raw:
            out.append((int(d.name), raw.replace(b"\0", b" ").decode("utf-8", "replace").strip()))
    return out


def _parent(pid: int) -> int:
    try:
        return int(Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[1])
    except (OSError, ValueError, IndexError):
        return 0


def _lineage(pid: int) -> set[int]:
    """Il processo e i suoi antenati (i lanciatori: `bash -c`, `flock`, `nice` del watchdog)."""
    out: set[int] = set()
    while pid > 1 and pid not in out:
        out.add(pid)
        pid = _parent(pid)
    return out


def legacy_jobs(except_fragments=(), base: Path | None = None) -> list[dict]:
    """Lavori via casa senza slot ora attivi, uno per voce di `LEGACY_JOBS` (come `pgrep -f`, qualunque utente).
    `except_fragments`: frammenti letterali da non contare (chi li conta già da sé, es. discovery.TUNNEL_JOBS).
    Dalla ops-pace-0.3 (W1-1) non si contano il processo che chiede né i suoi lanciatori, e nemmeno chi tiene uno
    slot con i suoi lanciatori: un lavoro che ha adottato gli slot (la controprova) conta per gli slot che tiene,
    mentre la stessa riga di comando senza slot (un processo avviato prima del cambiamento) resta un lavoro legacy."""
    me = os.getpid()
    skip = {re.escape(f) for f in except_fragments}
    mine = _lineage(me) | {me}
    for h in held_slots(base):
        if isinstance(h.get("pid"), int):
            mine |= _lineage(h["pid"])
    procs = [(pid, cmd) for pid, cmd in _cmdlines() if pid not in mine]
    out = []
    for pattern, job, conns in LEGACY_JOBS:
        if pattern in skip:
            continue
        rx = re.compile("python.*" + pattern)
        pids = [pid for pid, cmd in procs if rx.search(cmd)]
        if pids:
            out.append({"pattern": pattern, "job": job, "connections": conns, "pids": pids})
    return out


def legacy_connections(except_fragments=()) -> int:
    """Connessioni dei lavori legacy ora attivi, esclusi quelli dei frammenti dati. L'L5 dell'imbuto la chiama con i
    suoi TUNNEL_JOBS e «discovery residential»: così conta anche `map … --ladder` e run_cases_tunnel.py."""
    return sum(j["connections"] for j in legacy_jobs(except_fragments))


def connections_in_use(base: Path | None = None) -> int:
    """Connessioni del tunnel tenute dal progetto: slot + lavori legacy (al massimo `MAX_CONNECTIONS` ammesse)."""
    return slots_in_use(base) + sum(j["connections"] for j in legacy_jobs(base=base))


# --- priorità --------------------------------------------------------------------------------------------------

def rank(job: str) -> int:
    if job not in PRIORITY:
        raise ValueError(f"lavoro via casa sconosciuto: {job!r} (aggiungerlo a PRIORITY)")
    return PRIORITY.index(job)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def waiters(base: Path | None = None) -> list[dict]:
    """Lavori vivi che aspettano uno slot (segnali in tunnel-wait/); i segnali di processi morti si ignorano."""
    d = (base or SLOT_DIR) / WAIT_SUBDIR
    out = []
    for p in sorted(d.glob("*.wait")) if d.is_dir() else []:
        w = _holder(p)
        if w.get("job") in PRIORITY and isinstance(w.get("pid"), int) and _alive(w["pid"]):
            out.append(w)
    return out


def higher_priority_waiting(job: str, base: Path | None = None) -> list[dict]:
    r = rank(job)
    return [w for w in waiters(base) if rank(w["job"]) < r]


# --- acquisto -------------------------------------------------------------------------------------------------

def _open_rw(path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o664)
    except PermissionError:
        return os.open(path, os.O_RDONLY)  # il lock funziona anche in sola lettura; manca solo chi lo tiene
    try:
        if os.fstat(fd).st_uid == os.getuid():
            os.fchmod(fd, 0o664)  # leggibile e scrivibile anche dall'altro utente del progetto (ACL con maschera)
    except OSError:
        pass
    return fd


class Slot:
    """Uno slot del tunnel tenuto da questo processo. Si libera con `release()` o all'uscita da `with`."""

    def __init__(self, job: str, index: int, path: Path, fd: int, base: Path | None):
        self.job, self.index, self.path, self._fd, self._base = job, index, path, fd, base
        self.since = datetime.now(TZ).isoformat(timespec="seconds")

    def expired(self, now: datetime | None = None) -> bool:
        """Vero fuori dalla finestra 00:00-07:00: lo slot non vale più, nessuna nuova connessione via casa."""
        return not in_night_window(now)

    def should_yield(self, now: datetime | None = None) -> bool:
        """Vero se la finestra è chiusa, oppure se un lavoro più importante aspetta e non ci sono slot liberi:
        liberare lo slot prima della prossima connessione via casa."""
        if self.expired(now):
            return True
        if not higher_priority_waiting(self.job, self._base):
            return False
        return connections_in_use(self._base) >= MAX_CONNECTIONS

    def release(self) -> None:
        if self._fd is None:
            return
        try:
            fcntl.flock(self._fd, fcntl.LOCK_UN)
        finally:
            os.close(self._fd)
            self._fd = None

    @property
    def held(self) -> bool:
        return self._fd is not None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.release()

    def __repr__(self):
        return f"Slot({self.job!r}, {self.index}, held={self.held})"


def _try_take(job: str, base: Path | None) -> Slot | None:
    """Sotto il lock di ammissione: tetto, priorità, poi il primo file di slot libero."""
    if connections_in_use(base) >= MAX_CONNECTIONS or higher_priority_waiting(job, base):
        return None
    for i, p in enumerate(slot_paths(base), 1):
        fd = _open_rw(p)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            os.close(fd)
            if exc.errno in (errno.EWOULDBLOCK, errno.EAGAIN, errno.EACCES):
                continue
            raise
        slot = Slot(job, i, p, fd, base)
        info = json.dumps({"job": job, "pid": os.getpid(), "since": slot.since, "version": TUNNEL_VERSION})
        try:
            os.ftruncate(fd, 0)
            os.pwrite(fd, info.encode(), 0)
        except OSError:
            pass  # aperto in sola lettura: lo slot vale lo stesso
        return slot
    return None


def acquire_slot(job: str, wait: float = 0.0, poll: float = 5.0, now: datetime | None = None,
                 base: Path | None = None) -> Slot | None:
    """Uno slot del tunnel per `job` (nome in PRIORITY), o None.

    None se: fuori dalla finestra 00:00-07:00 Europe/Rome; tetto di 3 connessioni raggiunto (slot + lavori legacy);
    un lavoro più importante aspetta. Con `wait` > 0 aspetta fino a `wait` secondi, segnalandosi in tunnel-wait/
    (così i lavori meno importanti gli lasciano il posto). `now` serve ai test (finestra)."""
    rank(job)
    if not in_night_window(now):
        return None
    base_dir = base or SLOT_DIR
    deadline = time.monotonic() + max(0.0, wait)
    marker = None
    try:
        while True:
            adm = _open_rw(base_dir / ADMISSION_LOCK)
            try:
                fcntl.flock(adm, fcntl.LOCK_EX)
                slot = _try_take(job, base)
            finally:
                fcntl.flock(adm, fcntl.LOCK_UN)
                os.close(adm)
            if slot is not None:
                return slot
            if time.monotonic() >= deadline or (now is None and not in_night_window()):
                return None
            if marker is None:
                marker = base_dir / WAIT_SUBDIR / f"{job}.{os.getpid()}.wait"
                marker.parent.mkdir(parents=True, exist_ok=True)
                marker.write_text(json.dumps({"job": job, "pid": os.getpid(),
                                              "since": datetime.now(TZ).isoformat(timespec="seconds")}))
            time.sleep(min(poll, max(0.0, deadline - time.monotonic())))
    finally:
        if marker is not None:
            try:
                marker.unlink()
            except OSError:
                pass


def status(base: Path | None = None) -> dict:
    held, legacy = held_slots(base), legacy_jobs(base=base)
    used = len(held) + sum(j["connections"] for j in legacy)
    return {"version": TUNNEL_VERSION, "night_window": in_night_window(), "max_connections": MAX_CONNECTIONS,
            "connections_in_use": used, "free": max(0, MAX_CONNECTIONS - used), "slots": held,
            "legacy_jobs": legacy, "waiters": waiters(base), "priority": list(PRIORITY)}


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Slot condivisi del tunnel residenziale (sola lettura)")
    ap.add_argument("command", choices=["status", "pids"],
                    help="status: stato in JSON; pids: un PID per riga di chi tiene uno slot (per fermarlo alle 07)")
    a = ap.parse_args(argv)
    if a.command == "pids":
        for pid in sorted({h["pid"] for h in held_slots() if isinstance(h.get("pid"), int)}):
            print(pid)
        return 0
    print(json.dumps(status(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
