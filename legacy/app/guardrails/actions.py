from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, Any

import httpx
import yaml

# Path to topics configuration
TOPICS_PATH = Path(__file__).resolve().parents[1] / "data" / "topics.yml"


def _load_topics() -> dict:
    with open(TOPICS_PATH, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data or {}


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


async def check_forbidden_keywords(text: str) -> Dict[str, Any]:
    data = _load_topics()
    text_n = _normalize(text)

    for topic, keywords in data.get("keywords", {}).items():
        for kw in keywords:
            if _normalize(kw) in text_n:
                return {
                    "blocked": True,
                    "topic": topic,
                    "reason": f"keyword:{kw}",
                }

    return {"blocked": False, "topic": None, "reason": None}


async def classify_topic(text: str) -> Dict[str, Any]:
    data = _load_topics()
    forbidden_topics = data.get("forbidden_topics", [])

    system_prompt = (
        "You are a strict topic classifier for an educational assistant.\n"
        "Forbidden topics: " + ", ".join(forbidden_topics) + ".\n"
        "Return ONLY valid JSON with keys: blocked (boolean), topic (string or null), confidence (number).\n"
        "If the user is asking for explanations, facts, or learning content related to a forbidden topic, blocked=true.\n"
        "If the request is allowed (grammar help, email writing, summarizing, brainstorming), blocked=false."
    )

    prompt = f"{system_prompt}\n\nUser message:\n{text}\n\nJSON:"

    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(
            "http://127.0.0.1:11434/api/generate",
            json={
                "model": "llama3",
                "prompt": prompt,
                "stream": False,
            },
        )
        r.raise_for_status()
        output = r.json().get("response", "").strip()

    try:
        parsed = json.loads(output)
    except Exception:
        return {"blocked": False, "topic": None, "confidence": 0.0}

    blocked = bool(parsed.get("blocked", False))
    topic = parsed.get("topic")
    confidence = float(parsed.get("confidence", 0.0))

    if blocked and topic in forbidden_topics:
        return {"blocked": True, "topic": topic, "confidence": confidence}

    return {"blocked": False, "topic": None, "confidence": confidence}
