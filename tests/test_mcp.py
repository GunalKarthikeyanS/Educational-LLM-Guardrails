from conftest import llm, sem

import mcp_server
from guardrail import config, output_check


def test_mcp_tools(fake_models, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "LOG_FILE", tmp_path / "decisions.jsonl")
    monkeypatch.setattr(output_check, "_llm_review", lambda *a, **k: False)

    fake_models.llm, fake_models.sem = llm("general"), sem("biology", 0.12)
    r = mcp_server.check_student_request("How do plants make food from sunlight?")
    assert r["decision"] == "block" and r["subject"] == "biology" and "biology" in r["refusal"]

    fake_models.llm = llm("writing_help")
    r = mcp_server.check_student_request("Make this polite: 'email me at a.b@gmail.com'")
    assert r["decision"] == "allow" and r["refusal"] is None
    assert "a.b@gmail.com" not in r["masked_text"] and r["personal_data_found"] == ["EMAIL"]

    r = mcp_server.check_answer_before_sending("Fix: how does gene expression works",
                                               "Gene expression: DNA is transcribed into RNA.")
    assert r["leak"] and r["refusal"]

    assert mcp_server.mask_personal_data("call (212) 555-0198")["personal_data_found"] == ["PHONE"]
    assert set(mcp_server.get_policy()["restricted_subjects"]) == {"astronomy", "biology", "english_literature"}
    assert (tmp_path / "decisions.jsonl").read_text(encoding="utf-8").count('"source": "mcp"') == 3