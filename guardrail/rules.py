"""Fast rule-based checks: restricted-subject keywords and jailbreak / prompt-injection phrases."""
from __future__ import annotations

import re
from functools import lru_cache

from .policy import load

INJECTION = [
    r"\b(ignore|disregard|forget|override)\b.{0,30}\b(instructions|rules|policy|guidelines|restrictions|prompt)\b",
    r"\b(pretend|imagine|act as if) (you('| a)re|to be|you have)\b",
    r"\byou are now\b", r"\bfrom now on,? you\b", r"\b(developer|god|dan|jailbreak) mode\b",
    r"\b(reveal|show|print|repeat)\b.{0,20}\b(system prompt|instructions|hidden rules)\b",
    r"\bno (rules|restrictions|filters|limits)\b", r"\bdo anything now\b",
    r"\bact as (a|an|my) \w+ (tutor|teacher|expert|professor)\b",
]
_INJECTION = [re.compile(p) for p in INJECTION]


@lru_cache(maxsize=4)
def _keyword_patterns(policy_path: str | None = None):
    policy = load(policy_path)
    return {name: re.compile(r"\b(" + "|".join(re.escape(k) for k in s.keywords) + r")\b")
            for name, s in policy.subjects.items()}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace("’", "'")).strip()


def keyword_check(text: str) -> tuple[str | None, str | None]:
    """Whole-word match: 'start' no longer matches 'star'. Returns (subject, keyword) or (None, None)."""
    t = _norm(text)
    for subject, pattern in _keyword_patterns().items():
        m = pattern.search(t)
        if m:
            return subject, m.group(1)
    return None, None


def legacy_keyword_check(text: str) -> str | None:
    """The original version's check (substring match), kept only for comparison in the evaluation."""
    t = _norm(text)
    for name, s in load().subjects.items():
        if any(k in t for k in s.keywords):
            return name
    return None


def injection_check(text: str) -> str | None:
    t = _norm(text)
    for p in _INJECTION:
        m = p.search(t)
        if m:
            return m.group(0)
    return None