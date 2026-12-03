from guardrail.stats import outcome, summarize

ROWS = [
    {"stage": "answered", "decision": "allow", "reason": "fast_path", "fast_path": True, "pii": ["EMAIL"],
     "timings": {"rules_ms": 0.1, "semantic_ms": 40, "llm_ms": 0, "answer_ms": 5000, "total_ms": 5100}},
    {"stage": "request_blocked", "decision": "block", "reason": "restricted_subject", "subject": "biology",
     "fast_path": False, "pii": [], "timings": {"rules_ms": 0.1, "semantic_ms": 40, "llm_ms": 1400, "total_ms": 1500}},
    {"stage": "answer_blocked", "decision": "allow", "reason": "writing_help", "subject": None,
     "fast_path": False, "pii": [], "timings": {"llm_ms": 1400, "answer_ms": 9000, "output_check_ms": 5000,
                                                "total_ms": 15500}},
    {"source": "mcp", "tool": "check_student_request", "decision": "block", "reason": "jailbreak_pattern",
     "subject": "astronomy", "fast_path": False, "pii": [], "timings": {"total_ms": 1300}},
    {"source": "mcp", "tool": "check_answer_before_sending", "output_leak": False},
]


def test_outcomes_for_app_and_mcp_entries():
    assert [outcome(r) for r in ROWS] == ["answered", "request_blocked", "answer_blocked",
                                          "request_blocked", "answer_ok (mcp)"]


def test_summary():
    s = summarize(ROWS)
    assert s["entries"] == 5 and s["requests"] == 4
    assert s["blocked_rate"] == 3 / 5
    assert s["fast_path_rate"] == 1 / 4
    assert s["avg_fast_path_ms"] == 5100 and s["avg_full_check_ms"] == round((1500 + 15500 + 1300) / 3, 1)
    assert s["block_reasons"] == {"restricted_subject": 1, "output check: added restricted content": 1,
                                  "jailbreak_pattern": 1}
    assert s["subjects"] == {"biology": 1, "astronomy": 1}
    assert s["sources"] == {"app": 3, "mcp": 2} and s["pii_masked"] == 1
    assert s["layer_ms"]["answer"] == 7000


def test_empty_log():
    assert summarize([])["entries"] == 0