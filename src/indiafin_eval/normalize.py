"""
Number and unit normalization for Indian financial figures.

Indian annual reports mix crore (10^7), lakh (10^5), million, and billion, use the
Indian digit-grouping convention (1,23,45,678), and prefix amounts with Rs / INR / the
rupee sign. This module reduces a free-text amount to a single canonical float in a
chosen base unit so that a model answer of "Rs 12,345 crore", "1,23,450 million" and
"123.45 billion" all compare as equal within tolerance.

None of the numbers here are financial facts. They are conversion constants only.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Multipliers to a common base of 1 (rupees). Everything is expressed in rupees first,
# then rescaled to the caller's requested base unit.
_UNIT_TO_RUPEES: dict[str, float] = {
    "": 1.0,
    "rupee": 1.0,
    "rupees": 1.0,
    "thousand": 1e3,
    "lakh": 1e5,
    "lac": 1e5,
    "lakhs": 1e5,
    "million": 1e6,
    "mn": 1e6,
    "crore": 1e7,
    "cr": 1e7,
    "crores": 1e7,
    "billion": 1e9,
    "bn": 1e9,
    "trillion": 1e12,
}

# Order matters: match multi-word / longer tokens before their prefixes.
_UNIT_PATTERN = re.compile(
    r"\b(crores?|cr|lakhs?|lacs?|lac|thousand|millions?|mn|billions?|bn|trillions?|rupees?)\b",
    re.IGNORECASE,
)

_CURRENCY_PATTERN = re.compile(r"(₹|rs\.?|inr|usd|\$)", re.IGNORECASE)

# A number possibly using Indian or Western grouping, with optional decimal and sign.
_NUMBER_PATTERN = re.compile(r"[-+]?\d[\d,]*\.?\d*")


@dataclass(frozen=True)
class ParsedAmount:
    """A normalized amount plus the raw span it came from (for auditing transcripts)."""

    value_in_base: float
    base_unit: str
    raw: str


def _strip_grouping(num_text: str) -> float:
    """Remove commas (Indian or Western grouping are both just separators here)."""
    return float(num_text.replace(",", ""))


def _select_number(text: str):
    """Pick the amount, not a distractor. Prefer a number next to a unit word
    (crore/lakh/rupees); else take the LAST number, since answers end on their figure.
    Avoids grabbing dates ("March 31") or note refs ("2.18") that precede the answer."""
    for um in _UNIT_PATTERN.finditer(text):
        ws = max(0, um.start() - 20)
        window = text[ws:um.end() + 5]
        matches = list(_NUMBER_PATTERN.finditer(window))
        if matches:
            return _NUMBER_PATTERN.search(text, ws + matches[-1].start())
    matches = list(_NUMBER_PATTERN.finditer(text))
    return matches[-1] if matches else None


def parse_amount(
    text: str,
    base_unit: str = "crore",
) -> ParsedAmount | None:
    """
    Parse the first monetary amount in `text` into `base_unit`.

    Returns None if no number is found. Unit words are searched for anywhere in the
    string (models often answer "The revenue was 12,345 crore for FY23"). If no unit
    word is present the number is treated as already being in `base_unit` ONLY when a
    currency marker is absent; otherwise it is treated as bare rupees. This mirrors how
    a gold answer of "12345" in a crore-denominated question should be read.
    """
    if base_unit not in _UNIT_TO_RUPEES:
        raise ValueError(f"Unsupported base_unit: {base_unit!r}")

    num_match = _select_number(text)
    if not num_match:
        return None

    # Accounting convention: a figure in parentheses is negative, e.g. (7,121.73).
    span_start = num_match.start()
    bracket_negative = "(" in text[:span_start].rsplit(")", 1)[-1][-3:] or text.strip().startswith("(")
    # Accounting convention: a figure in parentheses is negative, e.g. (7,121.73).
    span_start = num_match.start()
    bracket_negative = "(" in text[:span_start].rsplit(")", 1)[-1][-3:] or text.strip().startswith("(")
    try:
        raw_number = _strip_grouping(num_match.group())
    except ValueError:
        return None
    if bracket_negative and raw_number > 0:
        raw_number = -raw_number
    if bracket_negative and raw_number > 0:
        raw_number = -raw_number

    unit_match = _UNIT_PATTERN.search(text)
    has_currency = bool(_CURRENCY_PATTERN.search(text))

    if unit_match:
        unit_key = unit_match.group().lower()
        rupees = raw_number * _UNIT_TO_RUPEES[unit_key]
    elif has_currency:
        # "Rs 12,345" with no scale word -> bare rupees.
        rupees = raw_number * _UNIT_TO_RUPEES[""]
    else:
        # Bare number, no unit, no currency -> assume it is already in base_unit.
        rupees = raw_number * _UNIT_TO_RUPEES[base_unit]

    value_in_base = rupees / _UNIT_TO_RUPEES[base_unit]
    return ParsedAmount(value_in_base=value_in_base, base_unit=base_unit, raw=num_match.group())


_UNIT_CANONICAL: dict[str, str] = {
    "crore": "crore", "crores": "crore", "cr": "crore",
    "lakh": "lakh", "lakhs": "lakh", "lac": "lakh", "lacs": "lakh",
    "million": "million", "millions": "million", "mn": "million",
    "billion": "billion", "billions": "billion", "bn": "billion",
    "trillion": "trillion", "trillions": "trillion",
    "thousand": "thousand",
    "rupee": "rupees", "rupees": "rupees",
}


def detect_unit(text: str) -> str | None:
    """Return the canonical unit stated in the text, or None if no unit word."""
    m = _UNIT_PATTERN.search(text or "")
    if not m:
        return None
    return _UNIT_CANONICAL.get(m.group().lower())


def amounts_match(
    predicted: str,
    target: str,
    base_unit: str = "crore",
    rel_tol: float = 0.01,
) -> bool | None:
    """
    Compare two free-text amounts after normalizing both to `base_unit`.

    Returns True/False on a numeric comparison, or None if either side has no parseable
    number (caller decides how to treat that -- typically a non-numeric / refusal path).
    `rel_tol` is a relative tolerance so that rounding in the report (12,345 vs 12,345.6)
    does not count as wrong. Tighten it per-question via metadata if a figure is exact.
    """
    p = parse_amount(predicted, base_unit)
    t = parse_amount(target, base_unit)
    if p is None or t is None:
        return None
    if t.value_in_base == 0:
        return abs(p.value_in_base) <= rel_tol
    return abs(p.value_in_base - t.value_in_base) / abs(t.value_in_base) <= rel_tol
