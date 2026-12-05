"""Domande alle LLM aperte nel Chrome condiviso (CDP 127.0.0.1:9223), una scheda nostra per domanda (T-001).

Generico: trova la casella della domanda (textarea o contenteditable), scrive, invia con Invio, aspetta che il testo
della pagina smetta di cambiare e restituisce ciò che è comparso dopo la domanda. Ritmo umano; nessun CAPTCHA; se la
pagina chiede un login o mostra un limite, si ferma. Gira come ubuntu (CDP riservato a ubuntu e browser).
"""
from __future__ import annotations

import time

CDP = "http://127.0.0.1:9223"

# url di partenza: chat nuova, temporanea dove esiste
LLMS = {
    "chatgpt": "https://chatgpt.com/?temporary-chat=true",
    "gemini": "https://gemini.google.com/app",
    "claude": "https://claude.ai/new",
    "mistral": "https://chat.mistral.ai/chat",
    "grok": "https://grok.com/",
    "qwen": "https://chat.qwen.ai/",
    "kimi": "https://www.kimi.ai/",
    "zai": "https://chat.z.ai/",
}
INPUT_SEL = "textarea:visible, div[contenteditable='true']:visible, [role='textbox']:visible"
BUSY_WORDS = ("working", "opening page", "searching", "thinking", "sto cercando", "ricerca in corso", "reading",
              "analyzing", "stop generating", "stop response")
STOP_WORDS = ("log in", "sign up", "accedi per", "captcha", "verify you are human", "rate limit", "limite raggiunto",
              "too many requests")


def _body(page) -> str:
    try:
        return page.evaluate("() => document.body.innerText") or ""
    except Exception:  # noqa: BLE001
        return ""


def ask(ctx, llm: str, prompt: str, timeout_s: int = 300, settle_s: int = 20) -> dict:
    """Una domanda in una scheda nuova; {llm, ok, answer, error, url, seconds}. La scheda si chiude sempre."""
    t0 = time.monotonic()
    page = ctx.new_page()
    try:
        page.goto(LLMS[llm], wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(6000)
        box = page.locator(INPUT_SEL).first
        box.wait_for(timeout=30000)
        try:
            box.click(timeout=8000)
        except Exception:  # noqa: BLE001  (casella coperta da un banner: si mette il fuoco senza clic)
            box.focus()
        page.wait_for_timeout(800)
        page.keyboard.insert_text(prompt)
        page.wait_for_timeout(1200)
        page.keyboard.press("Enter")
        marker = prompt[-60:]
        last, stable_since = "", time.monotonic()
        while time.monotonic() - t0 < timeout_s:
            page.wait_for_timeout(2000)
            txt = _body(page)
            if txt != last:
                last, stable_since = txt, time.monotonic()
            elif time.monotonic() - stable_since >= settle_s and marker in txt:
                tail = txt[txt.rfind(marker) + len(marker):][-600:].lower() if marker in txt else ""
                if not any(w in tail for w in BUSY_WORDS):
                    break
        i = last.rfind(marker)
        answer = last[i + len(marker):].strip() if i >= 0 else ""
        low = answer.lower()
        err = next((w for w in STOP_WORDS if w in low[:400]), "") if len(answer) < 600 else ""
        return {"llm": llm, "ok": bool(answer) and not err, "answer": answer, "error": err, "url": page.url,
                "seconds": round(time.monotonic() - t0, 1)}
    except Exception as exc:  # noqa: BLE001
        return {"llm": llm, "ok": False, "answer": "", "error": f"{type(exc).__name__}: {exc}"[:300], "url": page.url,
                "seconds": round(time.monotonic() - t0, 1)}
    finally:
        try:
            page.close()
        except Exception:  # noqa: BLE001
            pass
