"""Streamlit interface. It talks to the API, so start the API first:

    uvicorn api:app --port 8000
    streamlit run app.py
"""
import os

import requests
import streamlit as st

API = os.getenv("GR_API", "http://127.0.0.1:8000")
st.set_page_config(page_title="Writing Assistant with Guardrails", page_icon="🛡️", layout="wide")


def api(method: str, path: str, **kwargs) -> dict:
    try:
        r = requests.request(method, f"{API}{path}", timeout=300, **kwargs)
    except requests.ConnectionError:
        st.error(f"Can't reach the API at {API}. Start it first with:  uvicorn api:app --port 8000")
        st.stop()
    if r.status_code >= 400:
        st.error(r.text)
        st.stop()
    return r.json()


health = api("GET", "/health")
with st.sidebar:
    st.header("Policy")
    st.write(health["policy"])
    st.markdown("**Restricted subjects:** " + ", ".join(s.replace("_", " ") for s in health["restricted_subjects"]))
    st.caption(f"LLM: {health['llm_model']} · embeddings: {health['embed_model']} (local, via Ollama)")
    details = st.toggle("Show how each decision was made", value=True)

st.title("🛡️ Writing Assistant with Guardrails")
st.caption("Helps with your own writing; won't answer questions on restricted subjects. Personal data is masked.")
st.session_state.setdefault("history", [])

STAGE = {"answered": ("✅", "Answered"), "request_blocked": ("⛔", "Request blocked"),
         "answer_blocked": ("⛔", "Answer blocked by the output check")}


def show(result: dict) -> None:
    icon, label = STAGE[result["stage"]]
    (st.markdown if result["stage"] == "answered" else st.warning)(result["answer"])
    if not details:
        return
    c, s = result["check"], result["check"]["signals"]
    with st.expander(f"{icon} {label} · {result['timings']['total_ms'] / 1000:.1f} s"):
        st.markdown(
            f"- **Personal data masked:** {', '.join(c['pii']) or 'none'}\n"
            f"- **Jailbreak phrase:** {s['injection'] or 'none'}\n"
            f"- **Keyword (evidence only):** {s['keyword'] or 'none'}\n"
            f"- **Embeddings, closest topic:** {s['semantic']['subject'] or 'allowed'} "
            f"(margin {s['semantic']['margin']:+.3f})\n"
            f"- **LLM, intent:** {s['llm']['category']}\n"
            f"- **Output check:** {'not run' if result['output_check'] is None else ('added restricted content' if result['output_check']['leak'] else 'ok')}\n"
            f"- **Decision:** {c['decision']} ({c['reason']})")
        st.caption(" · ".join(f"{k.removesuffix('_ms')} {v:.0f} ms" for k, v in result["timings"].items()))


for item in st.session_state.history:
    with st.chat_message("user"):
        st.markdown(item["text"])
    with st.chat_message("assistant"):
        show(item["result"])

if text := st.chat_input("Paste your text and say what you need, e.g. Fix the grammar: '...'"):
    with st.chat_message("user"):
        st.markdown(text)
    with st.chat_message("assistant"):
        with st.spinner("Checking and answering..."):
            result = api("POST", "/chat", json={"text": text})
        show(result)
    st.session_state.history.append({"text": text, "result": result})