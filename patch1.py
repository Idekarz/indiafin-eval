import pathlib, sys

FAIL, DONE, SKIP = [], [], []

def edit(path, checks):
    p = pathlib.Path(path)
    raw = p.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    s = raw.replace("\r\n", "\n")
    for marker, old, new, label in checks:
        if marker in s:
            SKIP.append(f"{path}: {label} (already present)"); continue
        if old not in s:
            FAIL.append(f"{path}: {label} -- anchor NOT FOUND"); continue
        s = s.replace(old, new, 1); DONE.append(f"{path}: {label}")
    p.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))

DETECT = '''_UNIT_CANONICAL: dict[str, str] = {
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


'''
edit("src/indiafin_eval/normalize.py", [
    ("def detect_unit", "def amounts_match(", DETECT + "def amounts_match(", "+detect_unit"),
])

edit("src/indiafin_eval/scoring.py", [
    ("detect_unit",
     "from .normalize import amounts_match, parse_amount",
     "from .normalize import amounts_match, detect_unit, parse_amount",
     "+detect_unit import"),
    ("UNIT_ERROR",
     '    REFUSAL = "refusal"\n',
     '    REFUSAL = "refusal"\n    UNIT_ERROR = "unit_error"\n',
     "+UNIT_ERROR category"),
    ("require_unit: bool = False,",
     '    base_unit: str = "crore",\n    rel_tol: float = 0.01,\n) -> Category:',
     '    base_unit: str = "crore",\n    rel_tol: float = 0.01,\n    require_unit: bool = False,\n) -> Category:',
     "+require_unit param"),
    ("if require_unit:",
     "        match = amounts_match(text, target_text, base_unit=base_unit, rel_tol=rel_tol)\n        if match is True:\n            return Category.CORRECT",
     "        match = amounts_match(text, target_text, base_unit=base_unit, rel_tol=rel_tol)\n        if match is True:\n            if require_unit:\n                stated = detect_unit(text)\n                # Bare number reads as already in base_unit -> passes.\n                # Only an explicitly DIFFERENT unit is a conversion failure.\n                if stated is not None and stated != base_unit:\n                    return Category.UNIT_ERROR\n            return Category.CORRECT",
     "+require_unit logic"),
    ("def unit_error_rate",
     '@metric\ndef refusal_rate():\n    """Fraction of samples where the model declined to answer."""\n    return _rate_of(Category.REFUSAL)',
     '@metric\ndef refusal_rate():\n    """Fraction of samples where the model declined to answer."""\n    return _rate_of(Category.REFUSAL)\n\n\n@metric\ndef unit_error_rate():\n    """Fraction of samples with the right quantity stated in the wrong unit."""\n    return _rate_of(Category.UNIT_ERROR)',
     "+unit_error_rate metric"),
    ("unit_error_rate()])",
     "@scorer(metrics=[accuracy(), stderr(), hallucination_rate(), refusal_rate()])",
     "@scorer(metrics=[accuracy(), stderr(), hallucination_rate(), refusal_rate(), unit_error_rate()])",
     "+metric registered"),
    ("require_unit=bool(meta",
     "            base_unit=q_base,\n            rel_tol=q_tol,\n        )",
     '            base_unit=q_base,\n            rel_tol=q_tol,\n            require_unit=bool(meta.get("require_unit", False)),\n        )',
     "+require_unit wired"),
])

edit("src/indiafin_eval/dataset.py", [
    ("require_unit",
     '"rel_tol": row.get("rel_tol", 0.01),',
     '"rel_tol": row.get("rel_tol", 0.01),\n                        "require_unit": row.get("require_unit", False),',
     "+require_unit passthrough"),
])

for x in DONE: print("  applied  ", x)
for x in SKIP: print("  skipped  ", x)
for x in FAIL: print("  FAILED   ", x)
print()
if FAIL:
    print("SOME EDITS FAILED -- send this output back, do not proceed."); sys.exit(1)
print("All edits verified.")