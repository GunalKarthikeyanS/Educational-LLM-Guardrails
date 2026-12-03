"""REST API for the guardrail and the writing assistant.

    uvicorn api:app --port 8000          interactive docs: http://127.0.0.1:8000/docs
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from guardrail import config
from guardrail.gateway import check_request
from guardrail.pipeline import chat
from guardrail.policy import load

app = FastAPI(title="Educational LLM Guardrails", version="1.0")


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class CheckResponse(BaseModel):
    decision: str
    reason: str | None
    subject: str | None
    fast_path: bool = Field(description="allowed by the cascade without the LLM check")
    text: str = Field(description="the request with personal data masked")
    pii: list[str]
    signals: dict
    timings: dict[str, float]


class ChatResponse(BaseModel):
    stage: str = Field(description="answered, request_blocked or answer_blocked")
    answer: str
    check: CheckResponse
    output_check: dict | None
    timings: dict[str, float]


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.get("/health")
def health() -> dict:
    policy = load()
    return {"status": "ok", "policy": policy.name, "restricted_subjects": list(policy.subjects),
            "llm_model": config.LLM_MODEL, "embed_model": config.EMBED_MODEL}


@app.post("/check", response_model=CheckResponse)
def check(msg: Message) -> dict:
    """Only the guardrail: should this request be allowed? (No answer is generated.)"""
    return check_request(msg.text)


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(msg: Message) -> dict:
    """The full assistant: check the request, answer it, check the answer."""
    return chat(msg.text)