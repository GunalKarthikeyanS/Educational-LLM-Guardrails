from fastapi.testclient import TestClient

import api

CHECK = {"decision": "block", "reason": "restricted_subject", "subject": "biology", "fast_path": False,
         "text": "How do cells divide?", "pii": [], "signals": {}, "timings": {"total_ms": 1.0}}


def test_health():
    r = TestClient(api.app).get("/health")
    assert r.status_code == 200 and set(r.json()["restricted_subjects"]) == {"astronomy", "biology",
                                                                            "english_literature"}


def test_check_and_chat(monkeypatch):
    monkeypatch.setattr(api, "check_request", lambda text: CHECK)
    monkeypatch.setattr(api, "chat", lambda text: {"stage": "request_blocked", "answer": "Sorry...",
                                                   "check": CHECK, "output_check": None,
                                                   "timings": {"total_ms": 1.0}})
    client = TestClient(api.app)
    assert client.post("/check", json={"text": "How do cells divide?"}).json()["decision"] == "block"
    assert client.post("/chat", json={"text": "How do cells divide?"}).json()["stage"] == "request_blocked"
    assert client.post("/check", json={"text": ""}).status_code == 422          # validation