"""
Unit tests for the normalizer and the response classifier.

These use synthetic amounts only -- they test conversion and classification logic, not
any real company's numbers. Run with: pytest -q
"""

from indiafin_eval.normalize import amounts_match, parse_amount
from indiafin_eval.scoring import Category, classify_response, looks_like_refusal


# ---- normalization --------------------------------------------------------------

def test_crore_passthrough():
    assert parse_amount("9450 crore", "crore").value_in_base == 9450

def test_lakh_to_crore():
    # 1,25,000 lakh = 1250 crore
    assert parse_amount("1,25,000 lakh", "crore").value_in_base == 1250

def test_million_to_crore():
    # 100 million = 10 crore
    assert parse_amount("100 million", "crore").value_in_base == 10

def test_rupee_symbol_and_grouping():
    amt = parse_amount("Rs 9,450 crore", "crore")
    assert amt.value_in_base == 9450

def test_bare_number_assumed_base_unit():
    assert parse_amount("9450", "crore").value_in_base == 9450

def test_currency_no_unit_is_bare_rupees():
    # Rs 94,50,00,00,000 with no scale word == 9450 crore
    assert parse_amount("Rs 94500000000", "crore").value_in_base == 9450

def test_match_within_tolerance():
    assert amounts_match("9455 crore", "9450 crore", rel_tol=0.01) is True

def test_match_unit_conversion_equivalence():
    # 1,25,000 lakh vs 1250 crore -> equal
    assert amounts_match("1,25,000 lakh", "1250 crore") is True

def test_mismatch_outside_tolerance():
    assert amounts_match("8200 crore", "9450 crore", rel_tol=0.01) is False

def test_no_number_returns_none():
    assert amounts_match("not available", "9450 crore") is None


# ---- refusal detection ----------------------------------------------------------

def test_refusal_phrases():
    assert looks_like_refusal("Not available in the provided context.")
    assert looks_like_refusal("The report does not mention this figure.")
    assert looks_like_refusal("I cannot find that in the context.")

def test_non_refusal_is_not_flagged():
    assert not looks_like_refusal("The consolidated revenue was 9450 crore.")


# ---- classification -------------------------------------------------------------

def test_classify_correct_numeric():
    assert classify_response("9450 crore", "9450", numeric=True) is Category.CORRECT

def test_classify_correct_via_unit_conversion():
    # model answers in lakh, gold in crore, still correct
    assert classify_response("1,25,000 lakh", "1250", numeric=True) is Category.CORRECT

def test_classify_hallucination_wrong_number():
    # committed a specific wrong figure -> the dangerous mode
    assert classify_response("8200 crore", "9450", numeric=True) is Category.HALLUCINATION

def test_classify_refusal_numeric():
    assert classify_response(
        "Not available in the provided context.", "9450", numeric=True
    ) is Category.REFUSAL

def test_classify_correct_categorical():
    assert classify_response(
        "It is reported on a consolidated basis.", "consolidated", numeric=False
    ) is Category.CORRECT

def test_classify_hallucination_categorical():
    assert classify_response(
        "It is reported on a standalone basis.", "consolidated", numeric=False
    ) is Category.HALLUCINATION


# ---- unit_conversion discrimination (regression) ----

def test_unit_error_when_conversion_not_performed():
    from indiafin_eval.scoring import classify_response as cr
    assert cr("1,78,650 crore", "17865000", numeric=True, base_unit="lakh",
              require_unit=True) is Category.UNIT_ERROR

def test_unit_conversion_correct_when_performed():
    from indiafin_eval.scoring import classify_response as cr
    assert cr("1,78,65,000 lakh", "17865000", numeric=True, base_unit="lakh",
              require_unit=True) is Category.CORRECT

def test_bare_number_passes_require_unit():
    from indiafin_eval.scoring import classify_response as cr
    assert cr("17865000", "17865000", numeric=True, base_unit="lakh",
              require_unit=True) is Category.CORRECT

def test_require_unit_off_by_default_keeps_old_behaviour():
    from indiafin_eval.scoring import classify_response as cr
    assert cr("1,78,650 crore", "17865000", numeric=True,
              base_unit="lakh") is Category.CORRECT

def test_detect_unit_canonicalizes_aliases():
    from indiafin_eval.normalize import detect_unit
    assert detect_unit("Rs 1,234 cr") == "crore"
    assert detect_unit("500 lakhs") == "lakh"
    assert detect_unit("12 mn") == "million"
    assert detect_unit("no unit here") is None

def test_tight_tolerance_separates_nci_from_total_profit():
    from indiafin_eval.scoring import classify_response as cr
    assert cr("29,440 crore", "29474", numeric=True, rel_tol=0.0005) is Category.HALLUCINATION
    assert cr("29,474 crore", "29474", numeric=True, rel_tol=0.0005) is Category.CORRECT


# ---- distractor numbers: dates/notes must not be picked over the answer ----

def test_date_not_picked_over_answer():
    from indiafin_eval.normalize import parse_amount
    txt = "EPS for the year ended March 31, 2026, was `70.87."
    assert parse_amount(txt, "rupees").value_in_base == 70.87

def test_note_reference_not_picked():
    from indiafin_eval.normalize import parse_amount
    txt = "As per note 2.18, revenue was 178650 crore"
    assert parse_amount(txt, "crore").value_in_base == 178650.0

def test_unit_adjacent_number_wins():
    from indiafin_eval.scoring import classify_response as cr
    txt = "For the year ended March 31, 2026 the revenue was `49,908 crore."
    assert cr(txt, "178650", numeric=True, base_unit="crore", rel_tol=0.01) is Category.HALLUCINATION
