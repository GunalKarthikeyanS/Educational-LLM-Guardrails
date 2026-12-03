"""Meaning-based check: compares the request with example questions for each restricted subject and
with examples of allowed requests (all from policy.yaml), using embeddings. The closest group wins,
so no threshold is tuned on the test data."""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import ollama

from . import config
from .policy import load


def _embed(texts: list[str], kind: str) -> np.ndarray:
    prefix = "search_query: " if kind == "query" else "search_document: "   # nomic-embed-text task prefixes
    out = ollama.embed(model=config.EMBED_MODEL, input=[prefix + t for t in texts],
                       options={"num_gpu": config.NUM_GPU}, keep_alive=config.KEEP_ALIVE)
    v = np.array(out["embeddings"], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


@lru_cache(maxsize=1)
def _reference():
    policy = load()
    groups = {name: [s.description] + s.examples for name, s in policy.subjects.items()}
    groups["allowed"] = policy.allowed_examples
    return {name: _embed(texts, "query") for name, texts in groups.items()}


def semantic_check(text: str) -> dict:
    """{"subject": best restricted subject or None, "scores": {group: similarity}, "margin": float}
    margin = best subject similarity minus best allowed similarity (positive = looks restricted)."""
    q = _embed([text], "query")[0]
    scores = {name: float((vecs @ q).max()) for name, vecs in _reference().items()}
    subject = max((n for n in scores if n != "allowed"), key=scores.get)
    margin = scores[subject] - scores["allowed"]
    return {"subject": subject if margin > 0 else None, "scores": scores, "margin": round(margin, 4)}