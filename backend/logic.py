import re
import json
from pathlib import Path

with open(Path(__file__).parent / "scenarios.json", encoding="utf-8") as f:
    SCENARIOS = json.load(f)

SESSIONS: dict = {}

# Регулярка: +7/8 и 10-11 цифр, разные форматы
PHONE_RE = re.compile(r"^(\+7|8)?[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}$")


def get_or_create_session(session_id: str) -> dict:
    if session_id not in SESSIONS:
        SESSIONS[session_id] = {
            "intent": None,
            "step": 0,
            "answers": {},
            "history": [],
            "awaiting_phone": False,   # ← ждём телефон перед передачей оператору
        }
    return SESSIONS[session_id]

def reset_session(session_id: str):
    old_history = SESSIONS.get(session_id, {}).get("history", [])
    SESSIONS[session_id] = {
        "intent": None,
        "step": 0,
        "answers": {},
        "history": old_history,
        "awaiting_phone": False,
    }


def detect_intent(text: str) -> str | None:
    text_lower = text.lower()
    for intent_name, intent_data in SCENARIOS["intents"].items():
        if any(kw in text_lower for kw in intent_data["keywords"]):
            return intent_name
    return None


def is_operator_request(text: str) -> bool:
    return any(kw in text.lower() for kw in SCENARIOS["operator_trigger_keywords"])


def is_valid_phone(text: str) -> bool:
    cleaned = text.strip().replace(" ", "").replace("-", "")
    return bool(PHONE_RE.match(cleaned))


def format_history(session: dict) -> str:
    lines = []
    for msg in session.get("history", []):
        icon = "👤" if msg["role"] == "user" else "🤖"
        lines.append(f"{icon} {msg['text']}")
    return "\n".join(lines) if lines else "— диалог пуст —"


def process_message(session_id: str, message: str) -> dict:
    # ── Приветствие ──────────────────────────────────────────────
    if message == "__init__":
        greeting = SCENARIOS["greeting"]
        return {
            "reply": greeting["text"],
            "buttons": greeting["buttons"],
            "transfer_to_operator": False,
        }

    session = get_or_create_session(session_id)

    # Пишем сообщение пользователя в историю
    if message:
        session["history"].append({"role": "user", "text": message})

    # Фаза сбора телефона
    if session["awaiting_phone"]:
        if is_valid_phone(message):
            history_text = format_history(session)
            phone = message.strip()
            reset_session(session_id)
            reply_text = SCENARIOS["operator"]["success"].format(phone=phone)  # ← из JSON
            return {
                "reply": reply_text,
                "buttons": [],
                "transfer_to_operator": True,
                "history": history_text,
                "phone": phone,
            }
        else:
            reply_text = SCENARIOS["operator"]["invalid_phone"]  # ← из JSON
            return {
                "reply": reply_text,
                "buttons": [],
                "transfer_to_operator": False,
            }


    # ── Запрос оператора ─────────────────────────────────────────
    if is_operator_request(message):
        session["awaiting_phone"] = True
        reply_text = SCENARIOS["operator"]["ask_phone"]  # ← из JSON
        session["history"].append({"role": "bot", "text": reply_text})
        return {
            "reply": reply_text,
            "buttons": [],
            "transfer_to_operator": False,
        }

    # ── Определение интента ──────────────────────────────────────
    if session["intent"] is None:
        intent = detect_intent(message)
        if not intent:
            return {
                "reply": SCENARIOS["fallback"],
                "buttons": [b["label"] for b in SCENARIOS["quick_buttons"]],
                "transfer_to_operator": False,
            }
        session["intent"] = intent
        session["step"] = 0

    intent_data = SCENARIOS["intents"][session["intent"]]
    steps = intent_data["steps"]

    # ── Шаги диалога ─────────────────────────────────────────────
    if session["step"] < len(steps):
        current_step = steps[session["step"]]

        if session["step"] > 0:
            prev_step = steps[session["step"] - 1]
            session["answers"][prev_step["id"]] = message

        if session["step"] == 0:
            session["step"] += 1
            reply = {"reply": current_step["question"], "buttons": current_step.get("buttons", []), "transfer_to_operator": False}
            session["history"].append({"role": "bot", "text": reply["reply"]})
            return reply

        session["step"] += 1
        next_step = steps[session["step"] - 1]
        reply = {"reply": next_step["question"], "buttons": next_step.get("buttons", []), "transfer_to_operator": False}
        session["history"].append({"role": "bot", "text": reply["reply"]})
        return reply

    # ── Результат ────────────────────────────────────────────────
    if steps:
        session["answers"][steps[-1]["id"]] = message

    result = get_result(intent_data, session["answers"])
    reset_session(session_id)

    reply_text = f"{result['text']}\n\n👉 {result['url']}"
    return {
        "reply": reply_text,
        "buttons": [b["label"] for b in SCENARIOS["quick_buttons"]],
        "transfer_to_operator": False,
    }


def get_result(intent_data: dict, answers: dict) -> dict:
    results = intent_data["results"]
    key = "_".join(answers.values())
    return results.get(key, results.get("default", {"text": "Товар найден!", "url": "#"}))
