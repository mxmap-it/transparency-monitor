"""Alias di compatibilità (R0.5, 6/11/2026): il modulo ora è `visibilita_pa.registry.sources_it`.

Resta solo perché comandi, cron e script esistenti continuino a funzionare; da togliere a fine
migrazione (ROADMAP R0.5). Il codice nuovo importa sempre il percorso inglese.
"""
import sys

from visibilita_pa.registry.sources_it import *  # noqa: F401,F403
import visibilita_pa.registry.sources_it as _new

if __name__ == "__main__":
    sys.exit(_new.main())
sys.modules[__name__] = _new
