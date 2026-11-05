"""Regola dei 3 giorni per gli esiti di rete (METODO.md, 1.3.0; decisione di Fabio 5/11/2026). Funzioni pure.

Un esito negativo di rete (irraggiungibile, tls invalido, blocco per IP) diventa KO solo se si ripete in almeno
MIN_DAYS giorni di calendario UTC diversi. Prima è «ko_provvisorio». Basta un giorno con esito diverso (la pagina
risponde) per chiudere il caso come «non riprodotto». Vale per AT e per PVL livello 1: chi chiama decide quali esiti
sono «di rete» passando `is_network`.
"""
from __future__ import annotations

MIN_DAYS = 3
CONFIRMED = "confermato"
PROVISIONAL = "ko_provvisorio"
NOT_REPRODUCED = "non riprodotto"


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
