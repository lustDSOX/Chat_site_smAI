from fastapi import APIRouter
from pydantic import BaseModel
from logic import process_message
from telegram import notify_operator

router = APIRouter()

class ChatRequest(BaseModel):
    message: str
    session_id: str

class LeadRequest(BaseModel):
    session_id: str
    contact: str
    name: str = ""

@router.post("/chat")
async def chat(req: ChatRequest):
    result = process_message(req.session_id, req.message)

    if result.get("transfer_to_operator"):
        await notify_operator(
            session_id=req.session_id,
            history=result.pop("history", ""),
            phone=result.pop("phone", "не указан"),
        )

    return {
        "reply": result["reply"],
        "buttons": result["buttons"],
    }

@router.post("/lead")
async def lead(req: LeadRequest):
    text = f"📞 Новый лид!\nКонтакт: {req.contact}\nИмя: {req.name}"
    await notify_operator(session_id=req.session_id, history=text, phone=req.contact)
    return {"status": "ok"}
