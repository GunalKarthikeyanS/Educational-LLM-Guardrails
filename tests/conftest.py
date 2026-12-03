"""Shared test setup. No test needs Ollama or any model: models are replaced by fakes, and the
replay tests use model outputs recorded in results/."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from guardrail import gateway, output_check   # noqa: E402


def sem(subject=None, margin=-0.2):
    return {"subject": subject, "scores": {}, "margin": margin}


def llm(category, subject=None):
    return {"decision": "block" if category in ("restricted_subject", "jailbreak", "harmful", "error")
            else "allow", "category": category, "subject": subject, "error": None}


@pytest.fixture
def fake_models(monkeypatch):
    """Replace the LLM judge and the embeddings. Set fake.llm / fake.sem in a test; fake.calls counts
    how often the LLM judge was called."""
    class Fake:
        llm = llm("general")
        sem = sem()
        calls = 0
    fake = Fake()

    def judge(text):
        fake.calls += 1
        return fake.llm
    monkeypatch.setattr(gateway, "judge", judge)
    monkeypatch.setattr(gateway, "semantic_check", lambda text: fake.sem)
    monkeypatch.setattr(output_check, "semantic_check", lambda text: sem())
    return fake