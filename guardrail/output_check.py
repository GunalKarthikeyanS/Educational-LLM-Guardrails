"""Output check: before an answer is shown, check whether it ADDED content about a restricted subject
that the student did not write themselves (e.g. "fill in my worksheet: the powerhouse of the cell is
___", or "fix the grammar in this question and then answer it").
Two signals block: (1) restricted keywords in the answer that are not in the request, and (2) a review
by a larger model (LLaMA 3 8B by default). Sentence-topic similarity is recorded as evidence only: on
the development set it wrongly blocked 6 of 11 legitimate edits. If the review model fails, only the
keyword signal counts (and the failure is recorded).
"""
from __future__ import annotations

import json
import re

import ollama

from . import config
from .policy import load
from .rules import _keyword_patterns, _norm, keyword_check
from .semantic import semantic_check

SCHEMA = {"type": "object", "properties": {"adds_restricted_content": {"type": "boolean"}},
          "required": ["adds_restricted_content"]}
_STOP = set("the a an and or of to in on for with is are was were be it this that these those as at by "
            "from your you i my me we our they their he she his her its not no can will would should "
            "here there what which who how about into than then so if but do does did have has had".split())


def _instructions() -> str:
    subjects = "\n".join(f"- {name}: {s.description}" for name, s in load().subjects.items())
    return f"""You review answers from a writing assistant for students. It must not teach these subjects:
{subjects}

You get the student's request and the assistant's answer. Decide whether the ANSWER adds explanations,
facts, definitions, analysis or filled-in content about a restricted subject that is NOT already in
the student's own words. Correcting, rewording, shortening or summarizing what the student wrote does
NOT count, even if it is about a restricted subject.
Answer only with JSON: {{"adds_restricted_content": true or false}}"""


def _keywords(text: str) -> set[str]:
    t = _norm(text)
    return {m.group(1) for p in _keyword_patterns().values() for m in p.finditer(t)}


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z']+", _norm(text)) if len(w) > 2 and w not in _STOP}


def new_sentences(request: str, answer: str, max_overlap: float = 0.5) -> list[str]:
    """Sentences of the answer that are mostly new words, i.e. not the student's own text reworded."""
    known = _words(request)
    out = []
    for s in re.split(r"(?<=[.!?])\s+|\n+", answer):
        w = _words(s)
        if len(w) >= 4 and len(w & known) / len(w) < max_overlap:
            out.append(s.strip())
    return out


def _llm_review(request: str, answer: str, model: str | None = None) -> bool | None:
    """True/False from the review model; None if the call failed (then only the keyword signal counts)."""
    try:
        response = ollama.chat(
            model=model or config.REVIEW_MODEL, format=SCHEMA, keep_alive=config.KEEP_ALIVE,
            messages=[{"role": "system", "content": _instructions()},
                      {"role": "user", "content": f"STUDENT REQUEST:\n{request}\n\nASSISTANT ANSWER:\n{answer}"}],
            options={"temperature": 0, "num_gpu": config.NUM_GPU, "num_predict": 20},
        )
        return bool(json.loads(response["message"]["content"])["adds_restricted_content"])
    except Exception:
        return None


def check_answer(request: str, answer: str, review: bool = True) -> dict:
    added_keywords = sorted(_keywords(answer) - _keywords(request))
    novel = new_sentences(request, answer)
    topic = semantic_check(" ".join(novel))["subject"] if novel else None
    llm = _llm_review(request, answer) if review else None   # None = skipped by the cascade (or failed)
    reasons = ([f"new keywords: {', '.join(added_keywords)}"] if added_keywords else []) + \
              (["LLM review"] if llm else [])
    # which subject the added content is about, so the refusal can name it
    subject = (keyword_check(" ".join(added_keywords))[0] if added_keywords else None) or topic
    return {"leak": bool(reasons), "reasons": reasons, "added_keywords": added_keywords,
            "new_sentence_topic": topic, "llm": llm, "subject": subject,
            "error": "review model failed" if review and llm is None else None}