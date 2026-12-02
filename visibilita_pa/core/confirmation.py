"""Regola dei 3 giorni per gli esiti di rete (METODO.md, 1.3.0; decisione di Fabio 5/11/2026). Funzioni pure.

Un esito negativo di rete (irraggiungibile, tls invalido, blocco per IP) diventa KO solo se si ripete in almeno
MIN_DAYS giorni di calendario UTC diversi. Prima è «ko_provisional». Basta un giorno con esito diverso (la pagina
risponde) per chiudere il caso come «non riprodotto». Vale per AT e per PVL livello 1: chi chiama decide quali esiti
sono «di rete» passando `is_network`.
"""
from __future__ import annotations

MIN_DAYS = 3
CONFIRMED = "confirmed"
PROVISIONAL = "ko_provisional"
NOT_REPRODUCED = "not_reproduced"


def day_of(ts: str) -> str:
    """'2026-11-05T21:03:00Z' -> '2026-11-05' (giorno UTC)."""
    return (ts or "")[:10]


def three_day(series: list[tuple[str, str]], is_network, min_days: int = MIN_DAYS) -> dict:
    """series = [(ts, esito), ...] in ordine di misura; la prima misura è un esito di rete.

    Ritorna {"status", "outcome", "ko_days", "days_needed"}:
      - NOT_REPRODUCED se una misura successiva non è un esito di rete (outcome = quell'esito);
      - CONFIRMED se gli esiti di rete coprono >= min_days giorni diversi (outcome = ultimo esito di rete);
      - PROVISIONAL altrimenti.
    """
    if not series:
        raise ValueError("serie vuota")
    ko_days: list[str] = []
    last_ko = series[0][1]
    for ts, outcome in series:
        if not is_network(outcome):
            return {"status": NOT_REPRODUCED, "outcome": outcome, "ko_days": ko_days, "days_needed": 0}
        last_ko = outcome
        d = day_of(ts)
        if d not in ko_days:
            ko_days.append(d)
    if len(ko_days) >= min_days:
        return {"status": CONFIRMED, "outcome": last_ko, "ko_days": ko_days, "days_needed": 0}
    return {"status": PROVISIONAL, "outcome": last_ko, "ko_days": ko_days, "days_needed": min_days - len(ko_days)}


def needs_measure_today(series: list[tuple[str, str]], is_network, today: str, min_days: int = MIN_DAYS) -> bool:
    """True se il caso è provvisorio e oggi (giorno UTC) non è ancora stato misurato."""
    r = three_day(series, is_network, min_days)
    return r["status"] == PROVISIONAL and today not in r["ko_days"]


# --- conferma del ricontrollo AT (at-map-0.4, W1-2): funzioni nuove, quelle sopra non cambiano ------------------

MIN_GAP_SECONDS = 3600  # 1.2.0: due misure concordi a ≥ 60 minuti per WAF, robots e noindex
MEASURED = "measured"   # una misura sola, o esito cambiato all'ultima misura: nessuna conferma ancora


def seconds_between(ts1: str, ts2: str) -> float:
    """Secondi fra due ts ISO UTC ('2026-12-02T08:00:00Z'); errore se non si leggono."""
    from datetime import datetime
    def parse(ts):
        return datetime.fromisoformat((ts or "").replace("Z", "+00:00"))
    return (parse(ts2) - parse(ts1)).total_seconds()


def confirm_series(series: list[tuple[str, str]], is_network, min_gap_seconds: float = MIN_GAP_SECONDS,
                   min_days: int = MIN_DAYS, min_span_seconds: float = 0) -> dict:
    """Conferma di una serie di misure dello stesso oggetto (sezione AT), con la regola giusta per l'ultimo esito.

    series = [(ts, esito), ...] in ordine di misura. Si guarda la coda della serie che concorda con l'ultimo esito:
    - esito di rete (`is_network`): la coda è fatta di esiti di rete (anche diversi fra loro, come in `three_day`);
      CONFIRMED se copre ≥ min_days giorni UTC diversi e (con `min_span_seconds` > 0) la prima e l'ultima misura della
      coda distano almeno tanto, altrimenti PROVISIONAL con `days_needed` (1 se mancano solo le ore);
    - altro esito (pagina che risponde: robots, noindex, WAF, indicizzabile): la coda è fatta dello stesso esito;
      CONFIRMED se la prima e l'ultima misura della coda distano ≥ min_gap_seconds, altrimenti MEASURED.
    Ritorna {"status", "outcome", "ko_days", "days_needed", "since", "measures", "agreeing", "changed"}:
    `since` = ts della prima misura della coda, `changed` = la serie contiene esiti diversi."""
    if not series:
        raise ValueError("serie vuota")
    last = series[-1][1]
    net = bool(is_network(last))
    tail: list[tuple[str, str]] = []
    for ts, outcome in reversed(series):
        if (net and is_network(outcome)) or (not net and outcome == last):
            tail.append((ts, outcome))
        else:
            break
    tail.reverse()
    out = {"outcome": last, "since": tail[0][0], "measures": len(series), "agreeing": len(tail),
           "changed": len({o for _, o in series}) > 1, "ko_days": [], "days_needed": 0}
    if net:
        days = sorted({day_of(ts) for ts, _ in tail})
        out["ko_days"] = days
        if len(days) >= min_days:
            if min_span_seconds and seconds_between(tail[0][0], tail[-1][0]) < min_span_seconds:
                return out | {"status": PROVISIONAL, "days_needed": 1}
            return out | {"status": CONFIRMED}
        return out | {"status": PROVISIONAL, "days_needed": min_days - len(days)}
    if len(tail) >= 2 and seconds_between(tail[0][0], tail[-1][0]) >= min_gap_seconds:
        return out | {"status": CONFIRMED}
    return out | {"status": MEASURED}
