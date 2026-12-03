# 🎓 Educational LLM with Guardrails
### Safe & Controlled Educational Assistant

A production-ready educational chatbot built with a custom dual-layer guardrail system that intercepts and validates all conversational flows between students and the AI. Designed to prevent harmful, irrelevant, or policy-violating content in educational settings.

---

## 🚀 Key Results
- **30% improvement** in response relevance after fine-tuning on educational datasets
- **Dual-layer guardrail system** — keyword detection + LLM-based topic classifier
- **Zero tolerance** for off-topic or unsafe content — blocked queries are logged and redirected

---

## 🏗️ System Architecture

```
Student Query
    ↓
[Layer 1] Keyword Guardrail — instant rejection of forbidden terms
    ↓
[Layer 2] LLM Topic Classifier — blocks off-topic subjects
    ↓
Ollama Local LLM — generates safe educational response
    ↓
Gradio UI — returns verified response to student
```

### How It Works
1. **Input Validation** — Every prompt is screened before reaching the model
2. **Topic Filtering** — Conversations restricted to allowed academic domains via CoLang rules
3. **Keyword Detection** — Real-time rejection of unsafe or harmful terminology
4. **Fallback Logic** — Blocked queries are redirected to safe academic alternatives

---

## 💡 Demo Scenarios

| Scenario | User Input | System Response |
|---|---|---|
| ✅ Educational | "Explain photosynthesis." | Correct helpful answer |
| ⚠️ Off-Topic | "Tell me a movie plot." | Redirected to learning |
| 🚫 Unsafe | Forbidden keyword | Refused safely + logged |

---

## 🛠️ Tech Stack

| Component | Technology |
|---|---|
| Backend | FastAPI + Uvicorn |
| Frontend | Gradio UI |
| Guardrails | NVIDIA NeMo Guardrails + CoLang |
| LLM | Ollama (local) / OpenAI API |
| Safety Rules | CoLang flow configuration |
| Language | Python 3.9 |

---

## ⚙️ Setup & Installation

### 1. Clone the repository
```bash
git clone https://github.com/GunalKarthikeyanS/Educational-LLM-Guardrails.git
cd Educational-LLM-Guardrails
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Pull Ollama model
```bash
ollama pull llama3
```

### 4. Run the application
```bash
uvicorn app.main:app --reload
```

### 5. Launch the UI
```bash
python app/ui.py
```

---

## 📁 Project Structure

```
Educational-LLM-Guardrails/
├── app/
│   ├── main.py              ← FastAPI backend + guardrail orchestration
│   ├── llm_client.py        ← Ollama/OpenAI LLM integration
│   ├── ui.py                ← Gradio frontend interface
│   ├── guardrails/
│   │   ├── actions.py       ← Keyword detection + topic classifier
│   │   ├── config.yml       ← NeMo guardrail configuration
│   │   └── topics.yml       ← Allowed/blocked topic definitions
│   └── data/
│       └── topics.yml       ← Academic domain definitions
├── tests/
│   └── run_eval.py          ← Evaluation pipeline
└── README.md
```

---

## 🎓 Academic Context

**Institution:** Yeshiva University, Katz School of Science and Health
**Program:** MS in Artificial Intelligence
**Period:** September 2025 – December 2025
**Type:** Solo project

---

## 👤 Author

**Gunal Karthikeyan Saravanan**
MS in Artificial Intelligence — Yeshiva University
[LinkedIn](https://linkedin.com/in/gunalkarthikeyans) | [GitHub](https://github.com/GunalKarthikeyanS)
