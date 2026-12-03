"""MCP server: lets AI agents and assistants (Claude Desktop, coding agents, other chatbots) use the
guardrail as tools, without knowing anything about this code.

    python mcp_server.py        (stdio transport; normally started by the MCP client itself)

Tools: check_student_request, check_answer_before_sending, mask_personal_data, get_policy.
Note: an MCP stdio server must never print to stdout, which is the protocol channel.
"""
from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from guardrail import log
from guardrail.gateway import check_request
from guardrail.output_check import check_answer
from guardrail.pii import redact
from guardrail.policy import load

mcp = MCPServer(
    "educational-llm-guardrails",
    version="1.0",
    instructions=("Guardrail for a student writing assistant. Call check_student_request before answering "
                  "a student, and check_answer_before_sending before showing your answer. If either says "
                  "to block, show its refusal message instead of answering."),
)


def check_student_request(text: str) -> dict:
    """Check a student's request against the course policy BEFORE answering it.

    Returns "decision" ("allow" or "block"), the "reason", the restricted "subject" (if any), a ready
    "refusal" message when blocked, and "masked_text": the request with personal data replaced by
    placeholders such as [EMAIL]. If the decision is "block", do not answer: show the refusal instead.
    If it is "allow", answer using masked_text, then call check_answer_before_sending."""
    r = check_request(text)
    log.write({"source": "mcp", "tool": "check_student_request", "decision": r["decision"],
               "reason": r["reason"], "subject": r["subject"], "pii": r["pii"], "text": r["text"],
               "fast_path": r["fast_path"], "timings": r["timings"]})
    return {"decision": r["decision"], "reason": r["reason"], "subject": r["subject"],
            "refusal": load().refusal_for(r["subject"]) if r["decision"] == "block" else None,
            "masked_text": r["text"], "personal_data_found": r["pii"]}


def check_answer_before_sending(request: str, answer: str) -> dict:
    """Check an answer you wrote for a student BEFORE showing it.

    Returns "leak": true if the answer adds explanations, facts or analysis about a restricted subject
    that the student did not write themselves (for example, a request disguised as writing help).
    If leak is true, do not send the answer: send the "refusal" message instead."""
    request, _ = redact(request)
    answer, _ = redact(answer)
    r = check_answer(request, answer)
    log.write({"source": "mcp", "tool": "check_answer_before_sending", "output_leak": r["leak"],
               "reasons": r["reasons"], "text": request})
    return {"leak": r["leak"], "reasons": r["reasons"],
            "refusal": load().refusal_for(r["subject"]) if r["leak"] else None}


def mask_personal_data(text: str) -> dict:
    """Replace emails, phone numbers, US Social Security numbers and card numbers with placeholders
    ([EMAIL], [PHONE], [SSN], [CARD]) before storing or forwarding text. Returns the masked text and
    the kinds of personal data found."""
    masked, found = redact(text)
    return {"masked_text": masked, "personal_data_found": found}


def get_policy() -> dict:
    """The course policy this guardrail enforces: what the assistant helps with, and the restricted
    subjects with their descriptions."""
    policy = load()
    return {"name": policy.name, "allowed_tasks": policy.allowed_tasks,
            "restricted_subjects": {name: s.description for name, s in policy.subjects.items()}}


for _tool in (check_student_request, check_answer_before_sending, mask_personal_data, get_policy):
    mcp.tool()(_tool)


if __name__ == "__main__":
    mcp.run()