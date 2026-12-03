import gradio as gr
import httpx

API_URL = "http://127.0.0.1:8000/chat"

def chat_fn(message, history):
    history = history or []
    with httpx.Client(timeout=120) as client:
        r = client.post(API_URL, json={"message": message})
        r.raise_for_status()
        bot = r.json()["response"]
    history.append((message, bot))
    return history, ""

with gr.Blocks(title="Educational LLM (Guardrailed)") as demo:
    gr.Markdown("## Educational LLM Assistant (with custom guardrails)")
    chatbot = gr.Chatbot()
    msg = gr.Textbox(label="Ask something")
    clear = gr.Button("Clear")

    msg.submit(chat_fn, [msg, chatbot], [chatbot, msg])
    clear.click(lambda: [], None, chatbot)

demo.launch()
