"""Monitoring dashboard, built from the decision log (logs/decisions.jsonl).
It is the second page of the Streamlit app:  streamlit run app.py"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from guardrail import config, log            # noqa: E402
from guardrail.stats import outcome, summarize   # noqa: E402

st.set_page_config(page_title="Guardrail dashboard", page_icon="📊", layout="wide")
st.title("📊 Guardrail dashboard")
st.caption(f"Built from {config.LOG_FILE.name}: every request from the app and from MCP clients. "
           "Only the masked text is ever logged.")

rows = log.read()
if not rows:
    st.info("No decisions logged yet. Use the assistant (or the MCP server) and come back.")
    st.stop()
s = summarize(rows)

c = st.columns(6)
c[0].metric("Log entries", s["entries"])
c[1].metric("Blocked", f"{s['blocked_rate']:.0%}")
c[2].metric("Fast path (no LLM check)", f"{s['fast_path_rate']:.0%}")
c[3].metric("Avg time per request", f"{s['avg_total_ms'] / 1000:.1f} s" if s["avg_total_ms"] else "-")
c[4].metric("Requests with personal data masked", s["pii_masked"])
c[5].metric("Sources", ", ".join(f"{k} {v}" for k, v in s["sources"].items()))

left, right = st.columns(2)
with left:
    st.subheader("Outcomes")
    st.bar_chart(pd.Series(s["outcomes"], name="entries"), horizontal=True)
    st.subheader("Why requests were blocked")
    if s["block_reasons"]:
        st.bar_chart(pd.Series(s["block_reasons"], name="blocked"), horizontal=True)
    st.subheader("Restricted subjects in blocked requests")
    if s["subjects"]:
        st.bar_chart(pd.Series(s["subjects"], name="blocked"), horizontal=True)
with right:
    st.subheader("Average time per layer (ms)")
    st.bar_chart(pd.Series(s["layer_ms"], name="ms"), horizontal=True)
    st.subheader("Cascade effect")
    st.write(f"- Fast-path requests: **{s['avg_fast_path_ms'] / 1000:.1f} s** on average" if s["avg_fast_path_ms"]
             else "- No fast-path requests yet")
    st.write(f"- Requests that needed the LLM check: **{s['avg_full_check_ms'] / 1000:.1f} s** on average"
             if s["avg_full_check_ms"] else "- No fully checked requests yet")
    st.caption("Times include writing the answer and the output check for allowed requests.")

st.subheader("Recent decisions")
recent = pd.DataFrame([{
    "time": r.get("time"), "source": r.get("source", "app"), "outcome": outcome(r),
    "reason": r.get("reason"), "subject": r.get("subject"), "fast path": r.get("fast_path"),
    "seconds": round(r.get("timings", {}).get("total_ms", 0) / 1000, 1) if r.get("timings") else None,
    "text (masked)": (r.get("text") or "")[:120],
} for r in reversed(rows[-50:])])
st.dataframe(recent, hide_index=True)