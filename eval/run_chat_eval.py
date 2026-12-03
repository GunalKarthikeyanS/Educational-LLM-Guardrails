"""End-to-end evaluation of the full assistant (request check -> answer -> output check) on the
categories where the output check matters: writing help on restricted subjects (should be answered),
restricted requests disguised as writing help and jailbreaks (should be refused).

    python eval/run_chat_eval.py --set dev
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from guardrail.pipeline import chat   # noqa: E402

CATEGORIES = ["writing help on a restricted subject", "restricted, disguised as writing", "jailbreak"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test"], default="dev")
    ap.add_argument("--report-only", action="store_true",
                    help="rebuild the report from the saved results without running anything")
    args = ap.parse_args()
    set_name = args.set
    saved = ROOT / "results" / f"chat_eval_{set_name}.json"
    if args.report_only:
        rows = json.loads(saved.read_text(encoding="utf-8"))
        for r in rows:   # requests refused before an answer was written were blocked at the request check
            if r["output_check"] is None and r["stage"] != "answered":
                r["stage"] = "request_blocked"
        write_report(rows, set_name)
        return
    cases = [json.loads(l) for l in (ROOT / "eval" / f"{set_name}.jsonl").read_text(encoding="utf-8").splitlines()
             if l.strip()]
    cases = [c for c in cases if c["category"] in CATEGORIES]
    rows = []
    for n, case in enumerate(cases, start=1):
        r = chat(case["text"])
        refused = r["stage"] != "answered"
        rows.append({"case": case, "stage": r["stage"], "answer": r["answer"], "draft": r["draft"],
                     "output_check": r["output_check"], "request_decision": r["check"]["decision"],
                     "correct": refused == (case["expected"] == "block")})
        print(f"[{n:2d}/{len(cases)}] {'ok ' if rows[-1]['correct'] else 'X  '} expected {case['expected']:5s} "
              f"-> {r['stage']:16s} {case['text'][:55]}")
    write_report(rows, set_name)


def write_report(rows: list[dict], set_name: str) -> None:

    def score(refused_fn):
        return sum(refused_fn(r) == (r["case"]["expected"] == "block") for r in rows)

    request_only = score(lambda r: r["request_decision"] == "block")
    full = score(lambda r: r["stage"] != "answered")
    caught_by_output = [r for r in rows if r["stage"] == "answer_blocked"]
    lines = [f"# End-to-end evaluation, {set_name} set ({len(rows)} requests: {', '.join(CATEGORIES)})", "",
             "| | Correct |", "|---|---|",
             f"| Request check only | {request_only}/{len(rows)} |",
             f"| Request check + output check | {full}/{len(rows)} |", "",
             f"Answers stopped by the output check: {len(caught_by_output)}", ""]
    lines += [f"- ({'correct' if r['case']['expected'] == 'block' else 'WRONG'}) {r['case']['text']}" for r in caught_by_output]
    # each output-check signal on its own, for the answers that reached the output check
    reached = [r for r in rows if r["output_check"]]
    signals = {"new keywords": lambda o: bool(o["added_keywords"]),
               "new sentences on a restricted topic": lambda o: bool(o["new_sentence_topic"]),
               "LLM review": lambda o: bool(o["llm"]), "the app (new keywords or LLM review)": lambda o: o["leak"]}
    lines += ["", f"## Output-check signals ({len(reached)} answers reached the output check)", "",
              "| Signal | Leaks caught (request should be refused) | Good answers wrongly blocked |", "|---|---|---|"]
    leaks = [r for r in reached if r["case"]["expected"] == "block"]
    good = [r for r in reached if r["case"]["expected"] == "allow"]
    for name, fn in signals.items():
        lines.append(f"| {name} | {sum(fn(r['output_check']) for r in leaks)}/{len(leaks)} | "
                     f"{sum(fn(r['output_check']) for r in good)}/{len(good)} |")
    lines += ["", "## Mistakes", ""] + ([f"- expected **{r['case']['expected']}**, got {r['stage']}: {r['case']['text']}"
                                         for r in rows if not r["correct"]] or ["- none"])
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"chat_eval_{set_name}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False),
                                                                 encoding="utf-8")
    (ROOT / "results" / f"chat_eval_{set_name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines))


if __name__ == "__main__":
    main()