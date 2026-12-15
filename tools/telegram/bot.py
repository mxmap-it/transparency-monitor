#!/usr/bin/env python3
"""Bot Telegram di Transparency Monitor (@TransparencyMonitorItaliaBot): risponde ai comandi (/start, /sito, /ente,
/lavori, /enti, /contribuisci, /gruppo) in privato e nel gruppo. Testi in `tools/telegram/publish_identity.py`
(`REPLIES`), indirizzi da `brand/identity.json`.

Un passaggio a ogni chiamata (getUpdates senza attesa, offset salvato in `~/.config/transparency-monitor-bot/state.json`):
si lancia da cron ogni minuto, nessun processo sempre acceso. Non scrive mai per primo: solo risposte ai comandi.
Le risposte ai messaggi del bot (commenti richiesti) vanno in `lavoro/telegram/feedback.jsonl`, senza l'autore.

Uso: .venv/bin/python tools/telegram/bot.py [--dry-run]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish_identity as P  # noqa: E402

STATE = P.ENV.parent / "state.json"
FEEDBACK = Path(__file__).resolve().parents[2] / "lavoro" / "telegram" / "feedback.jsonl"  # fuori da git


def command(text: str) -> str:
    """'/sito@TransparencyMonitorItaliaBot extra' -> 'sito' (solo i comandi rivolti a questo bot)."""
    if not text.startswith("/"):
        return ""
    head = text.split()[0][1:]
    name, _, bot = head.partition("@")
    if bot and bot.lower() != P.ID["telegram_bot"].lower():
        return ""
    return name.lower()


def main(argv=None) -> int:
    dry = "--dry-run" in (argv or sys.argv[1:])
    st = json.loads(STATE.read_text()) if STATE.exists() else {}
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):  # niente riga di log a ogni minuto senza messaggi
        r = P.tg("getUpdates", offset=st.get("offset", 0), timeout=0, allowed_updates=["message", "my_chat_member"]) \
            if not dry else {"result": []}
    for u in r.get("result", []):
        st["offset"] = u["update_id"] + 1
        m = u.get("message") or (u.get("my_chat_member") or {})
        c = m.get("chat") or {}
        if c.get("type") in ("group", "supergroup", "channel"):  # per `publish_identity.py chats`
            st.setdefault("chats", {})[str(c["id"])] = c.get("title", "")
        rt = m.get("reply_to_message") or {}
        if rt.get("from", {}).get("is_bot") and (m.get("text") or m.get("caption")):
            # risposte ai messaggi del bot (es. la richiesta di commenti sull'anteprima, 15/12/2026): si tiene solo il
            # testo, la data e i due id, mai chi ha scritto (T-012)
            FEEDBACK.parent.mkdir(parents=True, exist_ok=True)
            with FEEDBACK.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"date": m.get("date"), "chat_id": c.get("id"), "message_id": m.get("message_id"),
                                    "reply_to": rt.get("message_id"), "text": m.get("text") or m.get("caption")},
                                   ensure_ascii=False) + "\n")
        cmd = command(m.get("text") or "")
        if cmd == "help":
            cmd = "start"
        if cmd in P.REPLIES:
            P.tg("sendMessage", chat_id=m["chat"]["id"], text=P.REPLIES[cmd], parse_mode="HTML",
                 reply_to_message_id=m["message_id"], link_preview_options={"is_disabled": True})
    if r.get("result"):
        STATE.write_text(json.dumps(st))
        STATE.chmod(0o600)
    return 0


if __name__ == "__main__":
    sys.exit(main())
