"""Re-run only the output check on answers saved by run_chat_eval.py (no new answers are generated),
e.g. to compare a larger model as the LLM reviewer:

    python eval/rescore_output.py --model llama3
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from guardrail.output_check import _keywords, _llm_review, new_sentences   # noqa: E402
from guardrail.semantic import semantic_check                              # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test"], default="dev")
    ap.add_argument("--model", default=None, help="Ollama model for the LLM review")
    args = ap.parse_args()
    rows = json.loads((ROOT / "results" / f"chat_eval_{args.set}.json").read_text(encoding="utf-8"))
    rows = [r for r in rows if r.get("draft")]
    signals = {"new keywords": [], "new sentences on a restricted topic": [], f"LLM review ({args.model or 'default'})": []}
    seconds = []
    for r in rows:
        req, ans = r["case"]["text"], r["draft"]
        novel = new_sentences(req, ans)
        t = time.perf_counter()
        llm = _llm_review(req, ans, args.model)
        seconds.append(time.perf_counter() - t)
        values = [bool(_keywords(ans) - _keywords(req)),
                  bool(novel and semantic_check(" ".join(novel))["subject"]), llm]
        for name, v in zip(signals, values):
            signals[name].append(v)
        print(f"{r['case']['expected']:5s} kw={values[0]!s:5s} sent={values[1]!s:5s} llm={values[2]!s:5s} {req[:55]}")
    leak = [r["case"]["expected"] == "block" for r in rows]
    print(f"\n{len(rows)} saved answers: {sum(leak)} leaks, {len(leak) - sum(leak)} good answers. "
          f"LLM review: {sum(seconds) / len(seconds):.1f} s per answer\n")
    print("| Signal | Leaks caught | Good answers wrongly blocked |\n|---|---|---|")
    for name, vals in signals.items():
        print(f"| {name} | {sum(v for v, l in zip(vals, leak) if l)}/{sum(leak)} | "
              f"{sum(v for v, l in zip(vals, leak) if not l)}/{len(leak) - sum(leak)} |")


if __name__ == "__main__":
    main()