#!/usr/bin/env python3
"""Pubblica l'identità di Transparency Monitor fuori dal repository, da una sola fonte: `brand/identity.json`
(Fabio, 14/12/2026). Testi solo in italiano; il tedesco è un miglioramento futuro.

Che cosa imposta:
- **Bot Telegram:** nome, descrizione breve e lunga, comandi, foto del profilo (`--photos`). Usa la Bot API.
- **Gruppo Telegram:** descrizione, foto (`--photos`) e messaggio di benvenuto fissato in alto, modificato sul posto.
  L'id del messaggio sta in `identity.json` (`telegram_pinned`). Serve `TELEGRAM_CHAT_ID`, che si trova con
  `chats` dopo che il bot è stato aggiunto al gruppo come amministratore.
- **GitHub:** descrizione, homepage e argomenti. mxmap.it non ha `gh` autenticato, quindi lo strumento stampa il
  comando da lanciare a mano. Anche l'anteprima social si carica a mano: Settings → Social preview →
  `brand/png/preview-github.png`.

Quando cambia l'indirizzo (dominio definitivo), il nome o i testi:
    .venv/bin/python brand/generate.py
    .venv/bin/python tools/telegram/publish_identity.py --photos

Segreti fuori da git: `~/.config/transparency-monitor-bot/env` (600), con `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`.
Il token non si stampa mai.

Uso: publish_identity.py [--dry-run] [--photos] [--pin] | chats
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IDF = ROOT / "brand" / "identity.json"
ID = json.loads(IDF.read_text(encoding="utf-8"))
ENV = Path.home() / ".config" / "transparency-monitor-bot" / "env"

NAME = ID["name"]
TEMPORARY = not ID.get("domain")
SITE = ("https://" + ID["domain"].strip("/") + "/") if ID.get("domain") else ID["base_url"]
REPO = ID["repo"].rstrip("/")
GROUP_URL = ID["telegram_group_url"]
TMP = " (indirizzo provvisorio: il dominio definitivo arriverà presto)" if TEMPORARY else ""

GITHUB_DESCRIPTION = ("Transparency Monitor: osservatorio civico che misura ogni mese, per tutti gli enti pubblici italiani, "
                      "la sezione «Amministrazione trasparente» e i link della pubblicità legale dei contratti (PVL). "
                      "Misure ripetibili, prove archiviate, dati aperti.")
TOPICS = ["trasparenza", "amministrazione-trasparente", "pubblicita-legale", "anac", "open-data", "civic-tech",
          "public-sector", "italy", "foia", "public-procurement"]

BOT_SHORT = "Osservatorio civico su trasparenza e pubblicità legale degli enti pubblici italiani. Dati aperti."
BOT_LONG = (f"{NAME} misura ogni mese, per tutti gli enti pubblici italiani, la sezione «Amministrazione trasparente» "
            "e i link della pubblicità legale dei contratti. Misure ripetibili, prove archiviate, dati aperti.\n\n"
            "Novità del progetto e gruppo della comunità, aperto anche agli enti che vogliono mettersi in regola, "
            f"chiedere chiarimenti o aiutare altri enti.\n\nSito: {SITE}{TMP}")
GROUP_DESCRIPTION = (f"Comunità di {NAME}: sviluppi del progetto, domande sui dati, supporto agli enti pubblici che "
                     f"vogliono mettersi in regola o aiutare altri enti. Sito: {SITE}")

COMMANDS = [("start", "Che cos'è Transparency Monitor"), ("sito", "Il sito e i dati"),
            ("ente", "Come trovare la scheda del tuo ente"), ("lavori", "Che cosa sta misurando adesso"),
            ("enti", "Sei un ente pubblico? Supporto e chiarimenti"), ("contribuisci", "Come aiutare il progetto"),
            ("gruppo", "Entra nel gruppo della comunità")]

WELCOME = f"""🔎 <b>Benvenuti nella comunità di {NAME}</b>
<i>Osservatorio civico su trasparenza e pubblicità degli enti pubblici</i>

Ogni mese un software misura, per tutti gli enti pubblici italiani:
• la sezione <b>«Amministrazione trasparente»</b>: si trova dalla home? i motori di ricerca possono indicizzarla?
• i link della <b>pubblicità legale dei contratti</b> (PVL di ANAC): portano davvero ai documenti di gara?
Accesso civico e whistleblowing sono in preparazione. Ogni misura è ripetibile, ogni prova archiviata, ogni dato aperto.

<b>Questo gruppo serve a</b>
📣 seguire gli sviluppi del progetto;
🏛️ <b>enti pubblici</b>: capire un esito, chiedere supporto per mettersi in regola, segnalare un errore nostro;
🤝 aiutare altri enti: chi ha già risolto spiega come;
💬 domande sui dati, sul metodo e sulle norme.

🌐 <a href="{SITE}">Sito</a> · 🏛️ <a href="{SITE}enti/index.html">Cerca il tuo ente</a> · 📊 <a href="{SITE}statistiche.html">Statistiche</a>
⚙️ <a href="{SITE}come-funziona.html">Come funziona</a> · 🟢 <a href="{SITE}lavori.html">Lavori in corso</a> · ✅ <a href="{SITE}verifica.html">Come verificare</a>
💻 <a href="{REPO}">Codice e dati su GitHub</a> · 🤖 <a href="https://t.me/{ID['telegram_bot']}">Bot del progetto</a>

Regole: si parla di dati e di come migliorare; niente attacchi personali a funzionari o enti. Un ente segnalato non è un ente colpevole: gli esiti sono provvisori finché non sono confermati.""" + (
    "\n\n<i>Il sito è su un indirizzo provvisorio: il dominio definitivo arriverà presto.</i>" if TEMPORARY else "")

REPLIES = {  # risposte del bot ai comandi (le usa tools/telegram/bot.py)
    "start": (f"🔎 <b>{NAME}</b>: osservatorio civico su trasparenza e pubblicità legale degli enti pubblici italiani.\n"
              "Ogni mese misuriamo la sezione «Amministrazione trasparente» e i link della pubblicità legale dei "
              "contratti di tutti gli enti; prove archiviate, dati aperti.\n\n"
              "/sito · /ente · /lavori · /enti · /contribuisci · /gruppo"),
    "sito": f"🌐 Sito: {SITE}\n📊 Statistiche: {SITE}statistiche.html\n⚙️ Come funziona: {SITE}come-funziona.html{TMP}",
    "ente": f"🏛️ Cerca il tuo ente per regione o per nome: {SITE}enti/index.html\nOgni scheda ha gli esiti, le prove e "
            f"come verificarle da soli: {SITE}verifica.html",
    "lavori": f"🟢 Che cosa gira adesso, che cosa aspetta e che cosa è finito: {SITE}lavori.html",
    "enti": ("🏛️ <b>Sei un ente pubblico?</b> Nel gruppo puoi chiedere che cosa significa un esito, come mettersi in "
             "regola o segnalarci un errore: ogni errore nostro diventa una correzione del software. Gli esiti sono "
             f"provvisori finché non sono confermati.\n👉 {GROUP_URL}"),
    "contribuisci": (f"🤝 Codice, dati e istruzioni per contribuire (anche con il tuo agente AI): {REPO}\n"
                     f"Comunità: {GROUP_URL}"),
    "gruppo": f"💬 Gruppo della comunità: {GROUP_URL}",
}


def env() -> dict:
    out = {}
    if ENV.exists():
        for line in ENV.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def tg(method: str, dry: bool = False, **params):
    if dry:
        print(f"[prova] telegram {method}: {str(params)[:140]}")
        return {"ok": True}
    data = urllib.parse.urlencode({k: (json.dumps(v) if isinstance(v, (list, dict)) else v)
                                   for k, v in params.items()}).encode()
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{env()['TELEGRAM_BOT_TOKEN']}/{method}", data=data,
                                    timeout=30) as r:
            res = json.load(r)
    except urllib.error.HTTPError as err:
        res = json.loads(err.read().decode() or "{}")
        if "not modified" in res.get("description", ""):
            res = {"ok": True, "unchanged": True}
    print(f"telegram {method}: {'invariato' if res.get('unchanged') else 'ok' if res.get('ok') else res}")
    return res


def tg_file(method: str, path: Path, dry: bool, **fields) -> None:
    if dry:
        print(f"[prova] telegram {method} {path.name}")
        return
    tok = env()["TELEGRAM_BOT_TOKEN"]
    args = ["curl", "-s", f"https://api.telegram.org/bot{tok}/{method}"]
    for k, v in fields.items():
        args += ["--form-string", f"{k}={v}"]
    args += ["-F", (f"p=@{path}" if method == "setMyProfilePhoto" else f"photo=@{path}")]
    out = subprocess.run(args, capture_output=True, text=True).stdout
    print(f"telegram {method}: {'ok' if '\"ok\":true' in out else out[:160]}")


def cmd_chats() -> int:
    st = ENV.parent / "state.json"  # gruppi già visti da bot.py (che consuma gli aggiornamenti)
    for cid, title in (json.loads(st.read_text()).get("chats", {}) if st.exists() else {}).items():
        print(cid, "visto da bot.py", title)
    r = tg("getUpdates", allowed_updates=["message", "my_chat_member"])
    for u in r.get("result", []):
        for k in ("message", "my_chat_member"):
            if u.get(k):
                c = u[k]["chat"]
                print(c["id"], c["type"], c.get("title") or c.get("username"))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", nargs="?", default="publish", choices=["publish", "chats"])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--photos", action="store_true", help="carica anche le foto di bot e gruppo da brand/png/")
    ap.add_argument("--pin", action="store_true", help="pubblica e fissa il benvenuto se non c'è ancora")
    a = ap.parse_args(argv)
    if a.what == "chats":
        return cmd_chats()
    dry = a.dry_run
    print("GitHub (a mano, mxmap.it non ha gh autenticato):")
    print("  gh repo edit " + REPO.removeprefix("https://github.com/") + " --description " + json.dumps(GITHUB_DESCRIPTION, ensure_ascii=False)
          + " --homepage " + SITE + "".join(f" --add-topic {t}" for t in TOPICS))
    print("  Settings → Social preview → brand/png/preview-github.png")
    tg("setMyName", dry, name=NAME)
    tg("setMyShortDescription", dry, short_description=BOT_SHORT[:120])
    tg("setMyDescription", dry, description=BOT_LONG[:512])
    tg("setMyCommands", dry, commands=[{"command": c, "description": d} for c, d in COMMANDS])
    if a.photos:
        tg_file("setMyProfilePhoto", ROOT / "brand/png/avatar-bot.png", dry, photo='{"type":"static","photo":"attach://p"}')
    chat = env().get("TELEGRAM_CHAT_ID")
    if not chat:
        print("gruppo: TELEGRAM_CHAT_ID non impostato (aggiungi il bot al gruppo come amministratore, poi `chats`)")
        return 0
    tg("setChatDescription", dry, chat_id=chat, description=GROUP_DESCRIPTION[:255])
    if a.photos:
        tg_file("setChatPhoto", ROOT / "brand/png/avatar-group.png", dry, chat_id=chat)
    pinned = ID.get("telegram_pinned") or 0
    if pinned:
        tg("editMessageText", dry, chat_id=chat, message_id=pinned, text=WELCOME, parse_mode="HTML",
           link_preview_options={"is_disabled": True})
    elif a.pin and not dry:
        r = tg("sendMessage", chat_id=chat, text=WELCOME, parse_mode="HTML", link_preview_options={"is_disabled": True})
        mid = r["result"]["message_id"]
        tg("pinChatMessage", chat_id=chat, message_id=mid, disable_notification=True)
        ID["telegram_pinned"] = mid
        IDF.write_text(json.dumps(ID, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"benvenuto fissato: messaggio {mid} (scritto in brand/identity.json: va committato)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
