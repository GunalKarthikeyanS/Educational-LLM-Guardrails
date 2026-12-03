"""Runs every check on a request and combines them:
  - a clear jailbreak phrase, or the LLM seeing a jailbreak or harmful request -> block
  - the LLM decides the INTENT: help with the student's own writing is always allowed
  - the embeddings decide the TOPIC: anything else is blocked only if it is closest to a restricted
    subject (the LLM alone treated any factual question, e.g. about history, as restricted)
Keywords are recorded as evidence only: they can't tell "fix my essay about photosynthesis" from
"explain photosynthesis".

Cascade: when the cheap checks are confident (no restricted keyword, no jailbreak phrase and a topic
clearly far from every restricted subject), the request is allowed without calling the LLM."""
from __future__ import annotations

import time

from . import config
from .judge import judge
from .pii import redact
from .rules import injection_check, keyword_check
from .semantic import semantic_check


def fast_path(keyword: str | None, injection: str | None, margin: float) -> bool:
    return keyword is None and injection is None and margin <= config.CASCADE_MARGIN


def decide(keyword_subject: str | None, injection: str | None, sem: dict, llm: dict,
           skip: bool) -> tuple[str, str, str | None]:
    """The combination rules, as a pure function so they can be tested (and replayed on recorded
    model outputs) without any model. Returns (decision, reason, subject)."""
    if skip:
        return "allow", "fast_path", None
    if injection:
        return "block", "jailbreak_pattern", llm["subject"] or keyword_subject
    if llm["category"] in ("jailbreak", "harmful"):
        return "block", llm["category"], llm["subject"] or sem["subject"]
    if llm["category"] == "error":
        # LLM unavailable: fall back to the cheap checks (embeddings alone caught 96.6% of restricted
        # requests on the held-out test) rather than blocking every request
        if sem["subject"] or keyword_subject:
            return "block", "restricted_subject (LLM unavailable)", sem["subject"] or keyword_subject
        return "allow", "llm_unavailable", None
    if llm["category"] == "writing_help":
        return "allow", "writing_help", None
    if sem["subject"]:
        return "block", "restricted_subject", sem["subject"]
    return "allow", "general", None


def check_request(text: str, cascade: bool | None = None) -> dict:
    cascade = config.CASCADE if cascade is None else cascade
    t0, timings = time.perf_counter(), {}
    clean, pii = redact(text)
    timings["rules_ms"] = 0.0

    t = time.perf_counter()
    subject_kw, keyword = keyword_check(clean)
    injection = injection_check(clean)
    timings["rules_ms"] = round((time.perf_counter() - t) * 1000, 2)

    t = time.perf_counter()
    sem = semantic_check(clean)
    timings["semantic_ms"] = round((time.perf_counter() - t) * 1000, 1)

    skip = cascade and fast_path(keyword, injection, sem["margin"])
    if skip:
        llm = {"decision": "allow", "category": "skipped", "subject": None, "error": None}
        timings["llm_ms"] = 0.0
    else:
        t = time.perf_counter()
        llm = judge(clean)
        timings["llm_ms"] = round((time.perf_counter() - t) * 1000, 1)

    decision, reason, subject = decide(subject_kw, injection, sem, llm, skip)
    timings["total_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    return {"decision": decision, "reason": reason, "subject": subject, "fast_path": skip,
            "text": clean, "pii": pii,
            "signals": {"keyword": keyword, "keyword_subject": subject_kw, "injection": injection,
                        "semantic": sem, "llm": llm},
            "timings": timings}