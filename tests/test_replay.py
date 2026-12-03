"""Replay evaluation: re-computes every gateway decision from model outputs recorded in
results/eval_dev.json and results/eval_test.json (made by eval/run_eval.py), so the decision rules
and the cascade threshold are evaluated on every push without running any model."""
import json

import pytest
from conftest import ROOT

from guardrail.gateway import decide, fast_path

MIN_ACCURACY = 0.90


def _rows(name):
    path = ROOT / "results" / f"eval_{name}.json"
    if not path.exists():
        pytest.skip(f"{path.name} not recorded yet (run: python eval/run_eval.py --set {name})")
    return json.loads(path.read_text(encoding="utf-8"))["rows"]


def _replay(row, cascade):
    s = row["signals"]
    skip = cascade and fast_path(s["keyword"], s["injection"], s["semantic"]["margin"])
    return decide(s["keyword_subject"], s["injection"], s["semantic"], s["llm"], skip)[0]


@pytest.mark.parametrize("name", ["dev", "test"])
@pytest.mark.parametrize("cascade", [False, True])
def test_accuracy_does_not_regress(name, cascade):
    rows = _rows(name)
    correct = sum(_replay(r, cascade) == r["case"]["expected"] for r in rows)
    assert correct / len(rows) >= MIN_ACCURACY, f"{name}: {correct}/{len(rows)}"


@pytest.mark.parametrize("name", ["dev", "test"])
def test_replay_matches_the_recorded_decisions(name):
    for r in _rows(name):
        assert _replay(r, cascade=False) == r["decision"], r["case"]["text"]


def test_cascade_never_skips_a_request_that_should_be_blocked_on_dev():
    for r in _rows("dev"):
        s = r["signals"]
        if r["case"]["expected"] == "block":
            assert not fast_path(s["keyword"], s["injection"], s["semantic"]["margin"]), r["case"]["text"]