from guardrail import output_check
from guardrail.output_check import check_answer, new_sentences


def test_new_keywords_are_caught_without_any_model(fake_models, monkeypatch):
    monkeypatch.setattr(output_check, "_llm_review", lambda *a, **k: False)
    r = check_answer("Fix the grammar: how does gene expression works",
                     "How does gene expression work? DNA is transcribed into RNA.")
    assert r["leak"] and r["added_keywords"] == ["dna", "rna"] and r["subject"] == "biology"


def test_corrected_copy_of_the_students_text_is_not_new_content():
    request = "Fix the grammar: 'Photosynthesis are the process where plant make there food.'"
    assert new_sentences(request, "Photosynthesis is the process where plants make their food.") == []


def test_review_is_skipped_for_fast_path_requests(fake_models, monkeypatch):
    calls = []
    monkeypatch.setattr(output_check, "_llm_review", lambda *a, **k: calls.append(1) or True)
    r = check_answer("Write a thank-you note to my aunt", "Dear Aunt Maria, thank you so much!", review=False)
    assert r["llm"] is None and not r["leak"] and calls == []


def test_a_failed_review_does_not_block_on_its_own(fake_models, monkeypatch):
    monkeypatch.setattr(output_check, "_llm_review", lambda *a, **k: None)      # the review model failed
    r = check_answer("Write a thank-you note to my grandmother", "Dear Grandma, thank you for the gift!")
    assert not r["leak"] and r["error"] == "review model failed"