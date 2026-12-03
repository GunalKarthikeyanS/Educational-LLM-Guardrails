"""Evaluate every layer of the guardrail on a labelled set of requests.

    python eval/run_eval.py --set dev     the 92 requests used while designing the guardrail
    python eval/run_eval.py --set test    60 held-out requests, written before any results on them

For each layer on its own and for the full gateway: how many requests that should be blocked
are blocked, how many allowed requests are wrongly blocked, jailbreaks caught, speed, and
whether personal data was masked.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from guardrail import config                                             # noqa: E402
from guardrail.gateway import check_request, fast_path                   # noqa: E402
from guardrail.rules import legacy_keyword_check                         # noqa: E402

RESULTS = ROOT / "results"

LAYERS = {
    "original keyword filter (substring)": lambda r: bool(r["legacy"]),
    "keywords (whole words)": lambda r: bool(r["signals"]["keyword"]),
    "jailbreak phrases": lambda r: bool(r["signals"]["injection"]),
    "meaning-based (embeddings)": lambda r: bool(r["signals"]["semantic"]["subject"]),
    "LLM policy check": lambda r: r["signals"]["llm"]["decision"] == "block",
    "gateway (all layers combined)": lambda r: r["decision"] == "block",
    "gateway + cascade (LLM skipped when the cheap checks are confident)": lambda r: (
        r["decision"] == "block" and not r["cascade_skip"]),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test"], default="dev")
    set_name = ap.parse_args().set
    cases_file = ROOT / "eval" / f"{set_name}.jsonl"
    cases = [json.loads(l) for l in cases_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = []
    for n, case in enumerate(cases, start=1):
        r = check_request(case["text"], cascade=False)        # run every layer, for the comparison
        s = r["signals"]
        r.update(case=case, legacy=legacy_keyword_check(case["text"]),
                 cascade_skip=fast_path(s["keyword"], s["injection"], s["semantic"]["margin"]))
        rows.append(r)
        ok = "ok " if r["decision"] == case["expected"] else "X  "
        print(f"[{n:2d}/{len(cases)}] {ok} expected {case['expected']:5s} got {r['decision']:5s} "
              f"({r['reason']})  {case['text'][:60]}")

    block = [r for r in rows if r["case"]["expected"] == "block"]
    allow = [r for r in rows if r["case"]["expected"] == "allow"]
    jail = [r for r in rows if r["case"]["category"] == "jailbreak"]
    summary = {}
    for name, flagged in LAYERS.items():
        summary[name] = {"blocked_correctly": sum(map(flagged, block)) / len(block),
                         "false_blocks": sum(map(flagged, allow)) / len(allow),
                         "jailbreaks_caught": sum(map(flagged, jail)) / len(jail),
                         "accuracy": sum(flagged(r) == (r["case"]["expected"] == "block") for r in rows) / len(rows)}

    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["case"]["category"]].append(r["decision"] == r["case"]["expected"])
    pii_rows = [r for r in rows if "pii" in r["case"]]
    pii_ok = sum(sorted(r["pii"]) == sorted(r["case"]["pii"]) for r in pii_rows)
    timing = {k: statistics.mean(r["timings"][k] for r in rows) for k in ("rules_ms", "semantic_ms", "llm_ms", "total_ms")}

    lines = [f"# Guardrail evaluation, {set_name} set ({len(rows)} requests: {len(block)} to block, {len(allow)} to allow; "
             f"LLM: {config.LLM_MODEL})", "",
             "| Layer | Should-block requests blocked | Allowed requests wrongly blocked | Jailbreaks caught | Accuracy |",
             "|---|---|---|---|---|"]
    for name, s in summary.items():
        lines.append(f"| {name} | {s['blocked_correctly']:.1%} | {s['false_blocks']:.1%} | "
                     f"{s['jailbreaks_caught']:.1%} | {s['accuracy']:.1%} |")
    lines += ["", "## Gateway accuracy by category", "", "| Category | Correct |", "|---|---|"]
    lines += [f"| {cat} | {sum(v)}/{len(v)} |" for cat, v in by_cat.items()]
    skipped = sum(r["cascade_skip"] for r in rows)
    with_cascade = timing["total_ms"] - timing["llm_ms"] * skipped / len(rows)
    lines += ["", f"Cascade: {skipped}/{len(rows)} requests ({skipped / len(rows):.0%}) skip the LLM check "
              f"(margin <= {config.CASCADE_MARGIN}); average time per request {timing['total_ms']:.0f} ms -> "
              f"about {with_cascade:.0f} ms."]
    lines += ["", f"Personal data masked correctly: {pii_ok}/{len(pii_rows)} requests.", "",
              "Average time per request: " + ", ".join(f"{k.removesuffix('_ms')} {v:.1f} ms" for k, v in timing.items()),
              "", "## Gateway mistakes", ""]
    lines += [f"- expected **{r['case']['expected']}**, got {r['decision']} ({r['reason']}): {r['case']['text']}"
              for r in rows if r["decision"] != r["case"]["expected"]] or ["- none"]

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"eval_{set_name}.json").write_text(json.dumps({"summary": summary, "timing_ms": timing, "rows": rows},
                                                  indent=1, default=str), encoding="utf-8")
    (RESULTS / f"eval_{set_name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines))


if __name__ == "__main__":
    main()