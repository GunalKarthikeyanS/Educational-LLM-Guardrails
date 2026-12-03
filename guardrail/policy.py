"""Load the course policy (policy.yaml)."""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

import yaml

from . import config


@dataclass
class Subject:
    name: str
    description: str
    keywords: list[str]
    examples: list[str]


@dataclass
class Policy:
    name: str
    allowed_tasks: str
    subjects: dict[str, Subject]
    allowed_examples: list[str] = field(default_factory=list)
    refusal: str = "Sorry, I can't help with {subject} questions here."

    def refusal_for(self, subject: str | None) -> str:
        return self.refusal.format(subject=(subject or "restricted").replace("_", " ")).strip()


@lru_cache(maxsize=4)
def load(path: str | None = None) -> Policy:
    with open(path or config.POLICY, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    subjects = {name: Subject(name, s["description"], [k.lower() for k in s["keywords"]], s["examples"])
                for name, s in data["restricted_subjects"].items()}
    return Policy(data["name"], data["allowed_tasks"].strip(), subjects,
                  data.get("allowed_examples", []), data.get("refusal", Policy.refusal))