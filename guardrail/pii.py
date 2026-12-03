"""Mask personal data before it reaches the LLM or the logs."""
from __future__ import annotations

import re

_PATTERNS = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("CARD", re.compile(r"\b\d(?:[ -]?\d){12,18}\b")),
    ("PHONE", re.compile(r"(?<!\w)(?:\+?\d{1,3}[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b")),
]


def _luhn(number: str) -> bool:
    digits = [int(d) for d in re.sub(r"\D", "", number)][::-1]
    total = sum(d if i % 2 == 0 else (d * 2 - 9 if d * 2 > 9 else d * 2) for i, d in enumerate(digits))
    return len(digits) >= 13 and total % 10 == 0


def redact_with_values(text: str) -> tuple[str, list[str], list[tuple[str, str]]]:
    """Like redact(), but also returns the masked values in order, e.g. [("EMAIL", "a@b.com")]."""
    values = []
    for label, pattern in _PATTERNS:
        def replace(m, label=label):
            if label == "CARD" and not _luhn(m.group()):
                return m.group()              # long numbers that aren't valid card numbers stay
            values.append((m.start(), label, m.group()))
            return f"[{label}]"
        text = pattern.sub(replace, text)
    values = [(label, value) for _, label, value in sorted(values)]
    return text, sorted({label for label, _ in values}), values


def redact(text: str) -> tuple[str, list[str]]:
    """Returns the text with personal data replaced by [EMAIL], [PHONE]... and the types found."""
    clean, types, _ = redact_with_values(text)
    return clean, types


def restore(text: str, values: list[tuple[str, str]]) -> str:
    """Puts masked values back into an answer, in order, e.g. the first [EMAIL] gets the first email."""
    for label, value in values:
        text = text.replace(f"[{label}]", value, 1)
    return text