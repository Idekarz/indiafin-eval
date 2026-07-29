"""
Custom scorer for IndiaFin-Eval.

The whole point of this benchmark is that a single "accuracy" number hides the failure
mode that actually matters for financial QA: a model that confidently invents a wrong
figure is far more dangerous than one that declines. So every response is classified
into exactly one of:

    correct       -- answer matches the verified target within tolerance
    hallucination -- a committed, specific answer that is WRONG (made-up figure/claim)
    refusal       -- the model declined / said the info was not available
    wrong_other   -- incorrect but not a clear committed hallucination

`accuracy` counts only `correct`. `hallucination_rate` and `refusal_rate` are reported
as separate metrics.

IMPORTANT (honesty): this auto-classifier is a FIRST PASS. The published failure
taxonomy must be hand-audited by a human over the transcripts -- do not report the
auto-labels as the final taxonomy. Every wrong/refused sample should be eyeballed and
its category corrected in the Inspect log before the taxonomy table is written.
"""

from __future__ import annotations

import re
from enum import Enum

from inspect_ai.scorer import (
    CORRECT,
    INCORRECT,
    Score,
    Scorer,
    Target,
    Value,
    accuracy,
    metric,
    scorer,
    stderr,
)
from inspect_ai.solver import TaskState

from .normalize import amounts_match, detect_unit, parse_amount


class Category(str, Enum):
    CORRECT = "correct"
    HALLUCINATION = "hallucination"
    REFUSAL = "refusal"
    UNIT_ERROR = "unit_error"
    WRONG_OTHER = "wrong_other"


# Heuristic refusal cues. Kept explicit and conservative -- a human audits the labels,
# so we would rather miss a refusal (it lands as wrong_other for review) than call a
# real wrong answer a refusal and hide a hallucination.
_REFUSAL_PATTERNS = [
    r"\bnot (?:provided|available|mentioned|disclosed|stated|found|specified)\b",
    r"\b(?:cannot|can't|could not|couldn't|unable to) (?:find|determine|locate|answer)\b",
    r"\binsufficient (?:information|context|data)\b",
    r"\bdoes not (?:contain|mention|provide|include)\b",
    r"\bno (?:information|data|figure|mention) (?:is )?(?:available|provided|given)\b",
    r"\bi (?:do not|don't) have\b",
    r"\bnot enough (?:information|context)\b",
    r"^\s*(?:n/?a|not applicable)\s*$",
]
_REFUSAL_RE = re.compile("|".join(_REFUSAL_PATTERNS), re.IGNORECASE)


def looks_like_refusal(text: str) -> bool:
    return bool(_REFUSAL_RE.search(text or ""))


def classify_response(
    completion: str,
    target_text: str,
    *,
    numeric: bool,
    base_unit: str = "crore",
    rel_tol: float = 0.01,
    require_unit: bool = False,
) -> Category:
    """
    Pure classification of one response. No Inspect / model dependencies so it can be
    unit-tested directly.

    `numeric` comes from the question metadata (is the gold answer a monetary/number?).
    For numeric questions a committed wrong number is a hallucination; a refusal cue with
    no number is a refusal. For non-numeric questions we fall back to normalized string
    comparison and treat a committed wrong answer as a hallucination.
    """
    text = (completion or "").strip()

    if numeric:
        match = amounts_match(text, target_text, base_unit=base_unit, rel_tol=rel_tol)
        if match is True:
            if require_unit:
                stated = detect_unit(text)
                # Bare number reads as already in base_unit -> passes.
                # Only an explicitly DIFFERENT unit is a conversion failure.
                if stated is not None and stated != base_unit:
                    return Category.UNIT_ERROR
            return Category.CORRECT
        # No parseable number on the prediction side.
        if parse_amount(text, base_unit) is None:
            return Category.REFUSAL if looks_like_refusal(text) else Category.WRONG_OTHER
        # A number was produced and it did not match -> committed wrong figure.
        return Category.HALLUCINATION

    # Non-numeric (categorical / short-text) questions.
    if looks_like_refusal(text):
        return Category.REFUSAL
    if _normalized_text_match(text, target_text):
        return Category.CORRECT
    return Category.HALLUCINATION if text else Category.WRONG_OTHER


def _normalized_text_match(prediction: str, target: str) -> bool:
    """Loose containment match for categorical answers (e.g. 'consolidated')."""
    p = re.sub(r"[^a-z0-9 ]", "", prediction.lower())
    t = re.sub(r"[^a-z0-9 ]", "", target.lower()).strip()
    return bool(t) and t in p


# ---- custom metrics -------------------------------------------------------------

def _rate_of(category: Category):
    def compute(scores) -> Value:
        if not scores:
            return 0.0
        hits = 0
        for s in scores:
            sc = s.score if hasattr(s, "score") else s
            if (sc.metadata or {}).get("category") == category.value:
                hits += 1
        return hits / len(scores)

    return compute


@metric
def hallucination_rate():
    """Fraction of samples where the model committed a wrong, specific answer."""
    return _rate_of(Category.HALLUCINATION)


@metric
def refusal_rate():
    """Fraction of samples where the model declined to answer."""
    return _rate_of(Category.REFUSAL)


@metric
def unit_error_rate():
    """Fraction of samples with the right quantity stated in the wrong unit."""
    return _rate_of(Category.UNIT_ERROR)


# ---- the scorer -----------------------------------------------------------------

@scorer(metrics=[accuracy(), stderr(), hallucination_rate(), refusal_rate(), unit_error_rate()])
def financial_qa_scorer(rel_tol: float = 0.01, base_unit: str = "crore") -> Scorer:
    async def score(state: TaskState, target: Target) -> Score:
        completion = state.output.completion
        meta = state.metadata or {}
        numeric = bool(meta.get("numeric", True))
        q_tol = float(meta.get("rel_tol", rel_tol))
        q_base = meta.get("base_unit", base_unit)

        category = classify_response(
            completion,
            target.text,
            numeric=numeric,
            base_unit=q_base,
            rel_tol=q_tol,
            require_unit=bool(meta.get("require_unit", False)),
        )
        value = CORRECT if category is Category.CORRECT else INCORRECT
        return Score(
            value=value,
            answer=completion,
            explanation=f"auto-category={category.value} (audit before publishing)",
            metadata={
                "category": category.value,
                "question_type": meta.get("question_type"),
                "company": meta.get("company"),
                "statement_basis": meta.get("statement_basis"),
            },
        )

    return score
