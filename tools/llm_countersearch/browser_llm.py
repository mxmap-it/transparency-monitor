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
    # gemini escluso dal 5/12: non cerca sul web e la cancellazione della chat passa dall'interfaccia (fragile)
    "claude": "https://claude.ai/new",
    "mistral": "https://chat.mistral.ai/chat",
    "grok": "https://grok.com/",
    "deepseek": "https://chat.deepseek.com/",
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


def cleanup(page, llm: str) -> str:
    """Cancella la chat appena fatta dalla cronologia dell'account (5/12, richiesta di Fabio). ChatGPT usa la chat
    temporanea (non resta nulla). Esito: 'deleted', 'temporary', 'unsupported' o l'errore."""
    import re
    url = page.url
    try:
        if llm == "chatgpt" and "temporary-chat=true" in url:
            return "temporary"
        if llm == "claude":
            m = re.search(r"/chat/([0-9a-f-]{36})", url)
            if not m:
                return "no_id"
            st = page.evaluate("""async (c) => { const o = await (await fetch('/api/organizations', {credentials:'include'})).json();
                for (const org of o) { const r = await fetch(`/api/organizations/${org.uuid}/chat_conversations/${c}`,
                  {method:'DELETE', credentials:'include'}); if (r.ok) return r.status; } return 0; }""", m.group(1))
            return "deleted" if st else "delete_failed"
        if llm == "mistral":
            m = re.search(r"/(?:chat|work)/([0-9a-f-]{36})", url)
            if not m:
                return "no_id"
            st = page.evaluate("""async (i) => (await fetch('/api/trpc/chat.delete?batch=1', {method:'POST', credentials:'include',
                headers:{'content-type':'application/json'}, body: JSON.stringify({"0": {"json": {"id": i}}})})).status""", m.group(1))
            # 404: la chat non è stata salvata (verificato il 5/12 su 27666b50…): niente da cancellare
            return "deleted" if st == 200 else ("absent" if st == 404 else f"delete_failed_{st}")
        if llm == "grok":
            m = re.search(r"/c/([0-9a-f-]{36})", url)
            if not m:
                return "no_id"
            st = page.evaluate("""async (c) => (await fetch(`/rest/app-chat/conversations/soft/${c}`,
                {method:'DELETE', credentials:'include'})).status""", m.group(1))
            return "deleted" if st == 200 else f"delete_failed_{st}"
        if llm == "qwen":
            return _qwen_ui_delete(page, url)
        if llm == "deepseek":  # 14/12: collegata da Fabio; ricerca web attiva (searchEnabled), cancellazione da API
            m = re.search(r"/chat/s/([0-9a-f-]{36})", url)
            if not m:
                return "no_id"
            st = page.evaluate("""async (c) => { const t = JSON.parse(localStorage.getItem('userToken') || 'null')?.value;
                if (!t) return -1; const r = await fetch('/api/v0/chat_session/delete', {method:'POST', credentials:'include',
                headers:{'content-type':'application/json', authorization:'Bearer ' + t},
                body: JSON.stringify({chat_session_id: c})}); const j = await r.json().catch(() => ({}));
                return r.status === 200 && j.code === 0 ? 200 : (r.status * 1000 + (j.code || 0)); }""", m.group(1))
            return "deleted" if st == 200 else f"delete_failed_{st}"
        return "unsupported"
    except Exception as exc:  # noqa: BLE001
        return f"error: {type(exc).__name__}"[:80]


def cleanup_retry(page, llm: str) -> str:
    """16/12 (T-001): la cancellazione su claude.ai a volte fallisce per un errore di rete passeggero (1 volta su
    ~100) e la LLM si ferma; si riprova una volta dopo 5 s prima di arrendersi."""
    st = cleanup(page, llm)
    if st.startswith(("error", "delete_failed")):
        page.wait_for_timeout(5000)
        st = cleanup(page, llm)
    return st

def _qwen_ui_delete(page, url: str) -> str:
    """Qwen: l'API di cancellazione rifiuta le chiamate fuori dall'app (401), si usa il menu della barra laterale.
    Si cancella solo la voce che, aperta, porta proprio alla nostra chat (stesso id nell'URL)."""
    import re
    m = re.search(r"/c/([0-9a-f-]{36})", url)
    if not m:
        return "no_id"
    cid = m.group(1)
    items = page.locator("div.chat-item-drag")
    for k in range(min(6, items.count())):
        it = items.nth(k)
        it.locator("a[aria-label='chat-item']").click(force=True)
        page.wait_for_timeout(2500)
        if cid not in page.url:
            continue
        it.hover()
        it.locator("button[aria-label='Chat Menu']").click(force=True)
        page.wait_for_timeout(800)
        page.locator("[role=menuitem]:visible, .ant-dropdown-menu-item:visible", has_text="Delete").first.click()
        page.wait_for_timeout(1000)
        page.locator(".ant-modal button:visible, [role=dialog] button:visible", has_text="Delete").last.click()
        page.wait_for_timeout(2500)
        return "deleted"
    return "not_found_in_sidebar"


# 5/12 (Fabio): la cronologia di Grok e Qwen non importa; per tenerla in ordine una sola conversazione per tipo di
# domanda (AT, accesso civico), riaperta a ogni domanda e mai cancellata
KEEP_THREAD = ("grok", "qwen")


def ask(ctx, llm: str, prompt: str, timeout_s: int = 300, settle_s: int = 20, start_url: str = "") -> dict:
    """Una domanda in una scheda nuova; {llm, ok, answer, error, url, seconds}. La scheda si chiude sempre."""
    t0 = time.monotonic()
    page = ctx.new_page()
    try:
        page.goto(start_url or LLMS[llm], wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(6000)
        box = page.locator(INPUT_SEL).first
        box.wait_for(timeout=30000)
        try:
            box.click(timeout=8000)
        except Exception:  # noqa: BLE001  (casella coperta da un banner: si mette il fuoco senza clic)
            box.focus()
        page.wait_for_timeout(800)
        # 7/12: claude.ai conserva le bozze non inviate nella casella; senza svuotarla la domanda si accoda alla bozza
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.wait_for_timeout(400)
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
        # 5/12: la chat resta nella cronologia dell'account di Fabio. Si cancella subito, ma SOLO se la nostra domanda
        # è davvero nella pagina (altrimenti la scheda può essere finita su una chat sua); senza domanda in pagina
        # l'URL non si registra
        ours = i >= 0
        url = page.url if ours else ""
        cleaned = ("kept_thread" if llm in KEEP_THREAD else cleanup_retry(page, llm)) if ours else "not_ours"
        return {"llm": llm, "ok": bool(answer) and not err, "answer": answer, "error": err, "url": url,
                "seconds": round(time.monotonic() - t0, 1), "cleanup": cleaned}
    except Exception as exc:  # noqa: BLE001
        # errore dopo l'invio: se la domanda è in pagina la chat esiste e va cancellata comunque
        ours = prompt[-60:] in _body(page)
        return {"llm": llm, "ok": False, "answer": "", "error": f"{type(exc).__name__}: {exc}"[:300],
                "url": page.url if ours else "", "seconds": round(time.monotonic() - t0, 1),
                "cleanup": ("kept_thread" if llm in KEEP_THREAD else cleanup_retry(page, llm)) if ours else "not_ours"}
    finally:
        try:
            page.close()
        except Exception:  # noqa: BLE001
            pass
