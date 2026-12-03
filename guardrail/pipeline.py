"""The full assistant: check the request -> answer -> check the answer -> log."""
from __future__ import annotations

import time

from . import config, log
from .assistant import answer
from .gateway import check_request
from .output_check import check_answer
from .pii import redact_with_values, restore
from .policy import load


def chat(text: str, check_output: bool | None = None) -> dict:
    check_output = config.OUTPUT_CHECK if check_output is None else check_output
    t0 = time.perf_counter()
    check = check_request(text)
    result = {"stage": None, "answer": None, "draft": None, "check": check, "output_check": None,
              "timings": dict(check["timings"])}

    if check["decision"] == "block":
        result.update(stage="request_blocked", answer=load().refusal_for(check["subject"]))
    else:
        t = time.perf_counter()
        reply = answer(check["text"])                     # the LLM only ever sees the masked text
        result["draft"] = reply                           # kept for evaluation; never shown if blocked
        result["timings"]["answer_ms"] = round((time.perf_counter() - t) * 1000, 1)
        if check_output:
            t = time.perf_counter()
            # cascade: a request that took the fast path skips the slow review model
            result["output_check"] = check_answer(check["text"], reply, review=not check["fast_path"])
            result["timings"]["output_check_ms"] = round((time.perf_counter() - t) * 1000, 1)
        if result["output_check"] and result["output_check"]["leak"]:
            result.update(stage="answer_blocked",
                          answer=load().refusal_for(check["subject"] or result["output_check"]["subject"]))
        else:
            # put the student's own masked details (e.g. their email) back for them to see;
            # the models and the log only ever see the placeholders
            result.update(stage="answered", answer=restore(reply, redact_with_values(text)[2]))

    result["timings"]["total_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    log.write({"stage": result["stage"], "decision": check["decision"], "reason": check["reason"],
               "subject": check["subject"], "pii": check["pii"], "text": check["text"],
               "keyword": check["signals"]["keyword"], "injection": check["signals"]["injection"],
               "semantic_subject": check["signals"]["semantic"]["subject"],
               "semantic_margin": check["signals"]["semantic"]["margin"],
               "llm_category": check["signals"]["llm"]["category"], "fast_path": check["fast_path"],
               "output_leak": (result["output_check"] or {}).get("leak"),
               "timings": result["timings"]})
    return result