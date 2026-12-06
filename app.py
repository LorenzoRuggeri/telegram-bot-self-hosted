"""
Relay TradingView -> Telegram
Riceve i webhook degli alert di TradingView e li inoltra a una chat, un canale
o uno specifico Topic di un gruppo forum.

Avvio locale:  python app.py
Produzione:    gunicorn app:app
"""
import json
import logging
import os
import time

import requests
from flask import Flask, jsonify, request

# --------------------------------------------------------------------------
# Configurazione (tutto da variabili d'ambiente: niente segreti nel codice)
# --------------------------------------------------------------------------
BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]        # token di BotFather
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]       # stringa casuale, sta nell'URL

# Mappa delle destinazioni. Esempio:
# {"default": {"chat_id": -1001234567890, "message_thread_id": 42},
#  "scalping": {"chat_id": -1001234567890, "message_thread_id": 43}}
DESTINATIONS = json.loads(os.environ["DESTINATIONS"])

API = f"https://api.telegram.org/bot{BOT_TOKEN}"
TELEGRAM_MAX_CHARS = 4096

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("relay")

app = Flask(__name__)


# --------------------------------------------------------------------------
# Invio a Telegram, con gestione del rate limit
# --------------------------------------------------------------------------
def send_to_telegram(dest: dict, text: str) -> dict:
    payload = {
        "chat_id": dest["chat_id"],
        "text": text[:TELEGRAM_MAX_CHARS],
        "parse_mode": dest.get("parse_mode", "HTML"),
        "disable_web_page_preview": True,
    }

    # Il Topic si seleziona SOLO con message_thread_id.
    # Il Topic "Generale" vale 1 ma va omesso: Telegram lo rifiuta.
    thread = dest.get("message_thread_id")
    if thread and int(thread) != 1:
        payload["message_thread_id"] = int(thread)

    for attempt in range(3):
        r = requests.post(f"{API}/sendMessage", json=payload, timeout=10)
        body = r.json()
        if body.get("ok"):
            return body
        # 429: Telegram dice quanti secondi aspettare
        if r.status_code == 429:
            wait = body.get("parameters", {}).get("retry_after", 2)
            log.warning("rate limit, retry fra %ss", wait)
            time.sleep(wait)
            continue
        log.error("errore Telegram: %s", body)
        return body
    return {"ok": False, "description": "rate limit persistente"}


# --------------------------------------------------------------------------
# Endpoint che riceve TradingView
# --------------------------------------------------------------------------
@app.post("/webhook/<secret>")
def webhook(secret):
    # Autenticazione: TradingView non manda header personalizzati,
    # quindi il segreto sta nell'URL.
    if secret != WEBHOOK_SECRET:
        return jsonify(error="unauthorized"), 401

    raw = request.get_data(as_text=True).strip()
    if not raw:
        return jsonify(error="empty body"), 400

    # TradingView manda testo semplice, oppure JSON se il messaggio inizia con {
    dest_name, text = "default", raw
    if raw.startswith("{"):
        try:
            data = json.loads(raw)
            dest_name = data.get("to", "default")
            text = data.get("text", raw)
        except json.JSONDecodeError:
            pass  # non era JSON valido: lo trattiamo come testo

    dest = DESTINATIONS.get(dest_name)
    if dest is None:
        log.warning("destinazione sconosciuta: %s", dest_name)
        return jsonify(error=f"unknown destination '{dest_name}'"), 400

    result = send_to_telegram(dest, text)
    status = 200 if result.get("ok") else 502
    log.info("-> %s : %s", dest_name, "ok" if result.get("ok") else result.get("description"))
    return jsonify(result), status


@app.get("/health")
def health():
    return jsonify(status="ok", destinations=list(DESTINATIONS))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
