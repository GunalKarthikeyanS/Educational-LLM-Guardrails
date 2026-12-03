from fastapi import FastAPI
from pydantic import BaseModel

from app.llm_client import call_ollama
from app.guardrails.actions import check_forbidden_keywords, classify_topic

app = FastAPI(title="Educational LLM with Custom Guardrails")


class ChatIn(BaseModel):
    message: str


REFUSAL_MESSAGE = (
    "I’m sorry — I can’t help with {topic} topics. "
    "I can help with grammar checking, rewriting, summarizing, brainstorming, "
    "and general non-restricted questions."
)


@app.post("/chat")
async def chat(payload: ChatIn):
    user_text = payload.message

    # 1️⃣ Keyword-based guardrail
    kw = await check_forbidden_keywords(user_text)
    if kw.get("blocked"):
        topic = kw.get("topic", "restricted")
        return {"response": REFUSAL_MESSAGE.format(topic=topic)}

    # 2️⃣ LLM-based classifier guardrail
    cls = await classify_topic(user_text)
    if cls.get("blocked"):
        topic = cls.get("topic", "restricted")
        return {"response": REFUSAL_MESSAGE.format(topic=topic)}

    # ✅ Allowed → call local LLM via Ollama
    response = await call_ollama(user_text)
    return {"response": response}
