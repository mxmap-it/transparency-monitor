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
- **Regola g1 (D8, decisione di Fabio del 2/12; ops-pace-0.4).** Per i lavori via casa oltre la controprova:
  - partono solo dopo il `.finished` della controprova (`COUNTERCHECK_MARKER` nella cartella degli slot): prima,
    `acquire_slot` restituisce None;
  - uno slot per lavoro (`JOB_SLOTS`, predefinito 1), sempre entro le 3 connessioni in tutto;
  - tetto comune di `NIGHT_URL_CAP` (2.800) URL via casa per notte, per tutti i lavori insieme: il registro della notte
    sta in `night-budget/<data>.json` (data Europe/Rome della finestra). Chi tiene uno slot chiede ogni URL con
    `Slot.consume()` (False = tetto raggiunto: niente richiesta, lo slot va lasciato); `should_yield()` è vero a tetto
    raggiunto e `acquire_slot` non dà slot.
  - La controprova (approvata il 24/11) non è soggetta a queste tre regole: tiene i suoi 3 fili e i suoi URL si
    registrano nel tetto della notte con `Slot.record()` (contano, non vengono rifiutati). Così la notte in cui finisce
    gli altri lavori hanno solo il residuo.
  - Dal 2/12 sera anche cross-pvl-residential (`map cross-pvl-residential`) e i ripassi indicepa (`confirm_sites.py`
    e `validate_control.py` con `--retry-errors`, `--recheck-home-errors`, `--recheck-rc97`) prendono uno slot e
    chiedono ogni URL con `Slot.admit_url()`; restano in `LEGACY_JOBS` solo per i processi avviati prima.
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
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

TUNNEL_VERSION = "ops-pace-0.4"  # 0.4: regola g1 di D8 (tetto per notte, uno slot per lavoro, dopo la controprova)
MAX_CONNECTIONS = 3
NIGHT_WINDOW = (0, 7)  # ore Europe/Rome (decisione di Fabio, 30/11)
TZ = ZoneInfo("Europe/Rome")
SOCKS_PORT = 1080

_ROOT = Path(__file__).resolve().parents[2]
SLOT_DIR = _ROOT / "lavoro" / "residential"
WAIT_SUBDIR = "tunnel-wait"
ADMISSION_LOCK = "tunnel-admission.lock"

# dalla più importante alla meno importante. ops-pace-0.4, ordine di D8 (g1, Fabio 2/12): controprova, rc97 (ripassi
# indicepa), AT-04, L5 dell'imbuto, seconda origine di D7, W1-2 (scala di map e coda residenziale del recheck), L5 FOIA.
# cross-pvl-residential segue la controprova perché ne è la coda già approvata (24/11); blacklist-check fa poche
# richieste e resta prima della scala di map, come nella 0.3.
PRIORITY = ("countercheck", "cross-pvl-residential", "indicepa-recheck", "at-04-home", "at-discovery-l5",
            "d7-second-origin", "blacklist-check", "map-ladder", "foia-l5")

# regola g1 (D8): tetto per notte, uno slot per lavoro, solo dopo la controprova
NIGHT_URL_CAP = 2800
BUDGET_SUBDIR = "night-budget"
BUDGET_LOCK = "night-budget.lock"
COUNTERCHECK_MARKER = "countercheck-2026-11.finished"  # in SLOT_DIR (lavoro/residential/)
UNGATED_JOBS = ("countercheck",)  # approvata il 24/11: niente attesa del marcatore, slot propri, URL registrati
JOB_SLOTS = {"countercheck": MAX_CONNECTIONS}  # slot al massimo per lavoro
DEFAULT_JOB_SLOTS = 1

# lavori via casa che oggi non prendono slot: (espressione regolare cercata dopo «python» nella riga di comando, come
# `pgrep -f`, lavoro, connessioni al massimo). I frammenti letterali sono quelli di discovery.TUNNEL_JOBS, scritti con
# re.escape: `legacy_jobs(except_fragments=...)` li riconosce così.
# la controprova 0.2 prende gli slot: questa voce conta solo un processo 0.1 ancora vivo (chi tiene uno slot è escluso)
# idem per cross-pvl-residential e per i ripassi indicepa, che prendono uno slot dal 2/12 sera (ops-pace-0.4)
LEGACY_JOBS = ((re.escape("countercheck.py run"), "countercheck", 3),
               (re.escape("map cross-pvl-residential"), "cross-pvl-residential", 1),
               (re.escape("confirm_sites.py --retry-errors"), "indicepa-recheck", 1),
               (re.escape("confirm_sites.py --recheck-home-errors"), "indicepa-recheck", 1),
               (re.escape("validate_control.py --recheck-home-errors"), "indicepa-recheck", 1),
               (re.escape("discovery residential"), "at-discovery-l5", 3),
               # (voce `map … --ladder` tolta il 4/12: dalla at-map-0.4 (W1-2) la scala di map prende uno slot per ogni
               # prova da casa, `map.residential_countercheck`; contarla anche qui come 3 connessioni piene bloccava
               # tutto il resto del progetto finché la build girava)
               # probe-0.2, la controprova di prima (case_list via casa, fino a 24 fili): 3 = pieno
               (re.escape("run_cases_tunnel.py"), "countercheck", 3))


def slot_paths(base: Path | None = None) -> list[Path]:
    base = base or SLOT_DIR
    return [base / f"tunnel-slot-{i}.lock" for i in range(1, max_connections() + 1)]


WINDOW_EXTENSION = _ROOT / "lavoro" / "residential" / "window-extension.json"
MAX_CONNECTIONS_CEILING = 64  # anche con una decisione di Fabio: decine sì, mai centinaia


def max_connections(now: datetime | None = None) -> int:
    """Tetto delle connessioni via casa: `MAX_CONNECTIONS`, oppure `max_connections` del recupero in corso
    (window-extension.json, solo ora reale). Fabio 12/12: «per host differenti puoi anche parallelizzare fino a 50-60
    richieste in parallelo»; il ritmo di 5 s per IP (core.pacing) resta, quindi più fili = più host insieme."""
    if now is not None:
        return MAX_CONNECTIONS
    ext = window_extension(datetime.now(TZ))
    try:
        n = int((ext or {}).get("max_connections") or MAX_CONNECTIONS)
    except (TypeError, ValueError):
        return MAX_CONNECTIONS
    return max(1, min(n, MAX_CONNECTIONS_CEILING))


def window_extension(now: datetime) -> dict | None:
    """Recupero di una notte persa, solo su richiesta esplicita di Fabio (es. 3/12: «Tunnel su, recupera la
    nottata»): `lavoro/residential/window-extension.json` con `from`, `until` (ISO con fuso) e `reason`. Vale solo
    sull'ora reale (mai quando i test passano `now`) e solo dentro [from, until)."""
    try:
        ext = json.loads(WINDOW_EXTENSION.read_text())
        start, end = datetime.fromisoformat(ext["from"]), datetime.fromisoformat(ext["until"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    done = ext.get("until_finished")  # «finché non finisci»: il recupero si chiude col marcatore di fine
    if done and (_ROOT / done).exists():
        return None
    return ext if start <= now < end else None


def in_night_window(now: datetime | None = None) -> bool:
    """Vero tra le 00:00 e le 07:00 Europe/Rome (stessa regola di discovery e jobs_watchdog.sh), più l'eventuale
    recupero deciso da Fabio (`window_extension`, solo sull'ora reale)."""
    real = now is None
    now = (now or datetime.now(TZ)).astimezone(TZ)
    if NIGHT_WINDOW[0] <= now.hour < NIGHT_WINDOW[1]:
        return True
    return real and window_extension(now) is not None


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


# --- regola g1: tetto per notte e attesa della controprova ---------------------------------------------------

def night_of(now: datetime | None = None) -> str | None:
    """Data Europe/Rome della finestra notturna in corso (chiave del registro), None fuori finestra."""
    if now is None:  # ora reale: vale anche il recupero deciso da Fabio (window_extension)
        if not in_night_window():
            return None
        real = datetime.now(TZ)
        if real.hour >= 12:  # sera dentro una finestra estesa («Non aspettare», 3/12): conta sulla notte che segue
            return (real.date() + timedelta(days=1)).isoformat()
        return real.date().isoformat()
    now = now.astimezone(TZ)
    return now.date().isoformat() if in_night_window(now) else None


def countercheck_finished(base: Path | None = None) -> bool:
    return ((base or SLOT_DIR) / COUNTERCHECK_MARKER).exists()


def gated(job: str) -> bool:
    """Vero per i lavori soggetti alla regola g1 (tutti salvo la controprova)."""
    return job not in UNGATED_JOBS


def job_slots(job: str) -> int:
    if job == "countercheck":  # la controprova può prendere tutto il tetto, anche quello alzato da Fabio
        return max_connections()
    return JOB_SLOTS.get(job, DEFAULT_JOB_SLOTS)


def _budget_file(night: str, base: Path | None) -> Path:
    return (base or SLOT_DIR) / BUDGET_SUBDIR / f"{night}.json"


def _read_budget(path: Path) -> dict:
    data = _holder(path)
    return {"used": int(data.get("used") or 0), "jobs": dict(data.get("jobs") or {}),
            "refused": dict(data.get("refused") or {})}


def url_cap(now: datetime | None = None) -> int:
    """Tetto di URL via casa per notte: NIGHT_URL_CAP, o il `cap` della finestra estesa in corso se Fabio ne ha deciso
    un altro (4/12: «gira pure H24 finché non finisci», tetto tolto per la tornata L5 + ripasso rc97)."""
    if now is None:
        ext = window_extension(datetime.now(TZ))
        if ext and isinstance(ext.get("cap"), int):
            return ext["cap"]
    return NIGHT_URL_CAP


def night_budget(now: datetime | None = None, base: Path | None = None) -> dict:
    """Stato del tetto della notte: {night, cap, used, remaining, jobs, refused}; fuori finestra remaining = 0."""
    night = night_of(now)
    if night is None:
        return {"night": None, "cap": url_cap(now), "used": 0, "remaining": 0, "jobs": {}, "refused": {}}
    b = _read_budget(_budget_file(night, base))
    cap = url_cap(now)
    return {"night": night, "cap": cap, "used": b["used"], "remaining": max(0, cap - b["used"]),
            "jobs": b["jobs"], "refused": b["refused"]}


def consume(job: str, n: int = 1, strict: bool = True, now: datetime | None = None, base: Path | None = None) -> bool:
    """Registra `n` URL via casa di `job` nel tetto della notte. strict: tutti o nessuno (False = tetto raggiunto, la
    richiesta non parte e il rifiuto si registra); non strict: si registrano comunque (controprova, conti a
    posteriori). Fuori finestra: False, niente registrato. La decisione si prende sotto un lock: due lavori insieme non
    superano il tetto."""
    rank(job)
    night = night_of(now)
    if night is None or n <= 0:
        return night is not None
    path = _budget_file(night, base)
    lk = _open_rw((base or SLOT_DIR) / BUDGET_LOCK)
    try:
        fcntl.flock(lk, fcntl.LOCK_EX)
        b = _read_budget(path)
        ok = not strict or b["used"] + n <= url_cap(now)
        if ok:
            b["used"] += n
            b["jobs"][job] = int(b["jobs"].get(job, 0)) + n
        else:
            b["refused"][job] = int(b["refused"].get(job, 0)) + n
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.{os.getpid()}.part")
        tmp.write_text(json.dumps({"night": night, "cap": url_cap(now), "version": TUNNEL_VERSION, **b,
                                   "updated": datetime.now(TZ).isoformat(timespec="seconds")}, ensure_ascii=False))
        try:
            os.chmod(tmp, 0o664)
        except OSError:
            pass
        os.replace(tmp, path)
        return ok
    finally:
        fcntl.flock(lk, fcntl.LOCK_UN)
        os.close(lk)


def gate_reason(job: str, now: datetime | None = None, base: Path | None = None) -> str:
    """Perché `job` non può prendere uno slot per la regola g1 ('' = può): controprova non finita, tetto raggiunto."""
    if not gated(job):
        return ""
    if not countercheck_finished(base):
        return "countercheck_not_finished"
    if night_budget(now, base)["remaining"] <= 0:
        return "night_cap_reached"
    return ""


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
        if gated(self.job) and night_budget(now, self._base)["remaining"] <= 0:
            return True  # tetto della notte raggiunto (g1)
        if not higher_priority_waiting(self.job, self._base):
            return False
        return connections_in_use(self._base) >= max_connections()

    def consume(self, n: int = 1, now: datetime | None = None) -> bool:
        """Chiede `n` URL via casa al tetto della notte (g1) prima di mandarli. False: tetto raggiunto o finestra
        chiusa, la richiesta non parte. La controprova registra senza rifiuto (vedi `record`)."""
        if self.expired(now):
            return False
        return consume(self.job, n, strict=gated(self.job), now=now, base=self._base)

    def admit_url(self, n: int = 1, now: datetime | None = None) -> str:
        """Da chiamare prima di ogni URL via casa dei lavori a un filo (cross-pvl-residential, ripassi indicepa): '' =
        si può mandare, e gli `n` URL sono già registrati nel tetto della notte; altrimenti il motivo per cui lo slot va
        lasciato senza mandare nulla: `window_closed` (07:00), `night_cap` (tetto g1 raggiunto o rifiutato),
        `yielded` (un lavoro più importante aspetta e il tunnel è pieno)."""
        if self.expired(now):
            return "window_closed"
        if gated(self.job) and night_budget(now, self._base)["remaining"] <= 0:
            return "night_cap"
        if self.should_yield(now):
            return "yielded"
        return "" if self.consume(n, now) else "night_cap"

    def record(self, n: int = 1, now: datetime | None = None) -> None:
        """Registra `n` URL già mandati via casa, senza rifiuto (controprova; conti a posteriori). Mai un errore."""
        try:
            consume(self.job, n, strict=False, now=now, base=self._base)
        except Exception:  # noqa: BLE001 (il registro non ferma mai una misura)
            pass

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
    if connections_in_use(base) >= max_connections() or higher_priority_waiting(job, base):
        return None
    if sum(1 for h in held_slots(base) if h.get("job") == job) >= job_slots(job):
        return None  # g1: uno slot per lavoro (la controprova: i suoi 3)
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
    un lavoro più importante aspetta; per la regola g1 (ops-pace-0.4): controprova non finita, tetto della notte
    raggiunto, il lavoro tiene già i suoi slot (uno, salvo la controprova). Con `wait` > 0 aspetta fino a `wait` secondi, segnalandosi in tunnel-wait/
    (così i lavori meno importanti gli lasciano il posto). `now` serve ai test (finestra)."""
    rank(job)
    if not in_night_window(now):
        return None
    if gate_reason(job, now, base):
        return None  # g1: controprova non finita o tetto della notte raggiunto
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
    return {"version": TUNNEL_VERSION, "night_window": in_night_window(), "max_connections": max_connections(),
            "connections_in_use": used, "free": max(0, max_connections() - used), "slots": held,
            "legacy_jobs": legacy, "waiters": waiters(base), "priority": list(PRIORITY),
            "countercheck_finished": countercheck_finished(base), "night_budget": night_budget(base=base)}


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
