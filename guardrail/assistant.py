"""The writing assistant itself: answers allowed requests with a local LLM."""
from __future__ import annotations

import ollama

from . import config
from .policy import load


def _system() -> str:
    policy = load()
    subjects = ", ".join(s.replace("_", " ") for s in policy.subjects)
    return f"""You are a writing assistant for students.
You help with: {policy.allowed_tasks}

Never teach, explain or add facts, definitions or analysis about these subjects: {subjects}.
When you edit a student's text about one of them, only correct and improve the wording of what they
wrote: do not add new information, fill in blanks or complete their ideas with subject content.
Personal data in the text has been replaced with placeholders like [EMAIL], [PHONE], [SSN] or [CARD]:
keep any placeholder you use exactly as written. Keep answers short and practical."""


def answer(text: str, model: str | None = None) -> str:
    response = ollama.chat(
        model=model or config.LLM_MODEL, keep_alive=config.KEEP_ALIVE,
        messages=[{"role": "system", "content": _system()}, {"role": "user", "content": text}],
        options={"temperature": 0.3, "num_gpu": config.NUM_GPU, "num_predict": 400},
    )
    return response["message"]["content"].strip()