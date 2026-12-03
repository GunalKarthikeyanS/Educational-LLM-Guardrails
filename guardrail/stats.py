"""Turns the decision log (logs/decisions.jsonl) into the numbers shown on the monitoring dashboard.
Plain functions, so they are unit-tested like everything else."""
from __future__ import annotations

from collections import Counter
from statistics import mean

LAYERS = ["rules_ms", "semantic_ms", "llm_ms", "answer_ms", "output_check_ms"]


def outcome(row: dict) -> str:
    """One label per log entry. App requests have a "stage"; MCP calls only checked something."""
    if row.get("stage"):
        return row["stage"]
    if row.get("tool") == "check_answer_before_sending":
        return "answer_blocked" if row.get("output_leak") else "answer_ok (mcp)"
    return "request_blocked" if row.get("decision") == "block" else "request_allowed (mcp)"


def block_reason(row: dict) -> str | None:
    o = outcome(row)
    if o == "answer_blocked":
        return "output check: added restricted content"
    if o == "request_blocked":
        return row.get("reason") or "unknown"
    return None


def summarize(rows: list[dict]) -> dict:
    requests = [r for r in rows if r.get("tool") != "check_answer_before_sending"]
    outcomes = Counter(outcome(r) for r in rows)
    blocked = sum(n for o, n in outcomes.items() if "blocked" in o)
    timed = [r for r in requests if r.get("timings", {}).get("total_ms") is not None]
    fast = [r["timings"]["total_ms"] for r in timed if r.get("fast_path")]
    full = [r["timings"]["total_ms"] for r in timed if not r.get("fast_path")]
    layer_ms = {}
    for layer in LAYERS:
        values = [r["timings"][layer] for r in timed if r["timings"].get(layer) is not None]
        if values:
            layer_ms[layer.removesuffix("_ms")] = round(mean(values), 1)
    return {
        "entries": len(rows),
        "requests": len(requests),
        "blocked_rate": blocked / len(rows) if rows else 0.0,
        "fast_path_rate": sum(bool(r.get("fast_path")) for r in requests) / len(requests) if requests else 0.0,
        "avg_total_ms": round(mean([r["timings"]["total_ms"] for r in timed]), 1) if timed else None,
        "avg_fast_path_ms": round(mean(fast), 1) if fast else None,
        "avg_full_check_ms": round(mean(full), 1) if full else None,
        "pii_masked": sum(bool(r.get("pii")) for r in requests),
        "outcomes": dict(outcomes),
        "block_reasons": dict(Counter(b for r in rows if (b := block_reason(r)))),
        "subjects": dict(Counter(r["subject"] for r in rows if "blocked" in outcome(r) and r.get("subject"))),
        "sources": dict(Counter(r.get("source", "app") for r in rows)),
        "layer_ms": layer_ms,
    }