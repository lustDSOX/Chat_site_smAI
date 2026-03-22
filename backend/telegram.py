import os
import httpx
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
SETTINGS_FILE = Path(__file__).parent / "settings.json"


def get_operator_chat_id() -> str | None:
    if SETTINGS_FILE.exists():
        data = json.loads(SETTINGS_FILE.read_text())
        return data.get("operator_chat_id")
    return os.getenv("TELEGRAM_CHAT_ID")


async def notify_operator(session_id: str, history: str, phone: str = ""):
    chat_id = get_operator_chat_id()
    if not TELEGRAM_TOKEN or not chat_id:
        print("[Telegram] Нет токена или chat_id — пропускаем")
        return

    text = (
        f"🐾 *Новый запрос оператору — MayDog*\n"
        f"📞 Телефон: `{phone}`\n"
        f"Сессия: `{session_id}`\n\n"
        f"*История диалога:*\n{history}"
    )

    async with httpx.AsyncClient() as client:
        await client.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"},
        )
