import os
import re
import time
from html import escape

import requests
from dotenv import load_dotenv


DIRECTLINE_URL = "https://directline.botframework.com/v3/directline"
TELEGRAM_MAX_CHARS = 3900
POLL_INTERVAL_SECONDS = 0
COPILOT_TIMEOUT_SECONDS = 90
COPILOT_POLL_SECONDS = 1


def require_env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Falta configurar {name} en el archivo .env")
    return value


def directline_headers(secret):
    return {
        "Authorization": f"Bearer {secret}",
        "Content-Type": "application/json",
    }


def create_conversation(secret):
    response = requests.post(
        f"{DIRECTLINE_URL}/conversations",
        headers=directline_headers(secret),
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["conversationId"]


def send_copilot_message(secret, conversation_id, user_id, text):
    response = requests.post(
        f"{DIRECTLINE_URL}/conversations/{conversation_id}/activities",
        headers=directline_headers(secret),
        json={"type": "message", "from": {"id": user_id}, "text": text},
        timeout=30,
    )
    response.raise_for_status()


def read_copilot_response(secret, conversation_id, user_id, watermark=None):
    started = time.time()

    while time.time() - started < COPILOT_TIMEOUT_SECONDS:
        response = requests.get(
            f"{DIRECTLINE_URL}/conversations/{conversation_id}/activities",
            headers=directline_headers(secret),
            params={"watermark": watermark} if watermark else None,
            timeout=30,
        )
        response.raise_for_status()

        payload = response.json()
        watermark = payload.get("watermark", watermark)

        messages = []
        for activity in payload.get("activities", []):
            if activity.get("type") != "message":
                continue
            if activity.get("from", {}).get("id") == user_id:
                continue
            text = activity.get("text")
            if text:
                messages.append(text)

        if messages:
            return "\n\n".join(messages).strip(), watermark

        time.sleep(COPILOT_POLL_SECONDS)

    return "Haze no respondio a tiempo. Intenta otra vez.", watermark


def split_for_telegram(text):
    if len(text) <= TELEGRAM_MAX_CHARS:
        return [text]
    return [text[i : i + TELEGRAM_MAX_CHARS] for i in range(0, len(text), TELEGRAM_MAX_CHARS)]


def format_for_telegram(text):
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\2", text)
    lines = [line.rstrip() for line in text.splitlines()]
    output = []
    in_sources = False

    for line in lines:
        clean = line.strip()
        is_sources_title = clean in {"Fuentes", "<b>Fuentes</b>"}

        if is_sources_title:
            in_sources = True
            output.append("<b>Fuentes</b>")
            continue

        if in_sources and clean.startswith("http"):
            output.append(clean)
            continue

        output.append(line)

    return "\n".join(output).strip()


def telegram_api(bot_token, method, payload=None):
    response = requests.post(
        f"https://api.telegram.org/bot{bot_token}/{method}",
        json=payload or {},
        timeout=60,
        verify=os.getenv("TELEGRAM_CA_BUNDLE") or True,
    )
    response.raise_for_status()
    return response.json()


def send_telegram_message(bot_token, chat_id, text):
    text = format_for_telegram(text)
    for part in split_for_telegram(text):
        telegram_api(
            bot_token,
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": part,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
        )


def main():
    load_dotenv()

    directline_secret = require_env("DIRECTLINE_SECRET")
    telegram_bot_token = require_env("TELEGRAM_BOT_TOKEN")
    copilot_user_id = os.getenv("COPILOT_USER_ID", "luis")

    conversations = {}
    offset = None
    print("Bot escuchando mensajes de Telegram...")

    while True:
        updates = telegram_api(
            telegram_bot_token,
            "getUpdates",
            {"timeout": 30, "offset": offset, "allowed_updates": ["message"]},
        )

        for update in updates.get("result", []):
            offset = update["update_id"] + 1
            message = update.get("message", {})
            chat_id = message.get("chat", {}).get("id")
            text = message.get("text")

            if not chat_id or not text:
                continue

            user_id = f"{copilot_user_id}-{chat_id}"
            state = conversations.get(chat_id)
            if not state or text.strip() == "/reset":
                conversation_id = create_conversation(directline_secret)
                state = {"conversation_id": conversation_id, "watermark": None}
                conversations[chat_id] = state
                if text.strip() == "/reset":
                    send_telegram_message(telegram_bot_token, chat_id, "Conversacion reiniciada.")
                    continue

            try:
                telegram_api(telegram_bot_token, "sendChatAction", {"chat_id": chat_id, "action": "typing"})
                send_copilot_message(directline_secret, state["conversation_id"], user_id, text)
                answer, state["watermark"] = read_copilot_response(
                    directline_secret,
                    state["conversation_id"],
                    user_id,
                    state["watermark"],
                )
                send_telegram_message(telegram_bot_token, chat_id, answer)
            except requests.RequestException as exc:
                send_telegram_message(telegram_bot_token, chat_id, escape(f"Error conectando servicios: {exc}"))

        time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
