#!/usr/bin/env python
"""python scripts/prep_filing.py <report.pdf> <SOURCE_DOC_NAME>"""
from __future__ import annotations
import re, sys
from pathlib import Path
try:
    import fitz
except ImportError:
    sys.exit("Run: pip install pymupdf")

def repo_root() -> Path:
    p = Path(__file__).resolve()
    for parent in p.parents:
        if (parent / "pyproject.toml").exists():
            return parent
    return Path.cwd()

STATEMENT_PATTERNS = [
    ("Profit & Loss", re.compile(r"statement of profit and loss", re.I)),
    ("Balance Sheet", re.compile(r"balance sheet", re.I)),
]
CORROBORATION = re.compile(r"revenue from operations|total income|total equity", re.I)

def classify_basis(page_text, running):
    low = page_text.lower()
    if "consolidated financial statements under" in low: return "consolidated"
    if "standalone financial statements under" in low: return "standalone"
    if low.count("consolidated") > low.count("standalone") + 2: return "consolidated"
    if low.count("standalone") > low.count("consolidated") + 2: return "standalone"
    return running

def printed_page_number(page_text, pdf_page):
    lines = [l.strip() for l in page_text.strip().split("\n") if l.strip()]
    if not lines: return "?"
    cands = []
    for line in lines[:2] + lines[-2:]:
        cands += [int(m.group(1)) for m in re.finditer(r"\b(\d{1,4})\b", line)]
    plausible = [c for c in cands if pdf_page <= c <= pdf_page + 150]
    return str(min(plausible)) if plausible else "?"

def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    pdf_path, doc_name = Path(sys.argv[1]), sys.argv[2]
    if not pdf_path.exists(): sys.exit(f"Not found: {pdf_path}")
    root = repo_root()
    out_dir = root / "data" / "filings"; out_dir.mkdir(parents=True, exist_ok=True)
    out_txt = out_dir / f"{doc_name}.txt"
    doc = fitz.open(pdf_path)
    pages = [p.get_text(sort=True) for p in doc]
    out_txt.write_text("\f".join(pages), encoding="utf-8")
    total = sum(len(p) for p in pages)
    print(f"PDF        : {pdf_path.name}")
    print(f"Pages      : {len(pages)}")
    print(f"Text layer : {total:,} chars -> data/filings/{doc_name}.txt")
    if total < 5000:
        print("\n!! Almost no text -- this PDF is a scan. OCR it or pick another company.")
        return
    print(f"'crore' hits: {sum(p.lower().count('crore') for p in pages)}\n")
    hits, basis = [], "?"
    for i, text in enumerate(pages, start=1):
        basis = classify_basis(text, basis)
        for label, pat in STATEMENT_PATTERNS:
            if pat.search(text) and CORROBORATION.search(text):
                digits = len(re.findall(r"\d[\d,]{3,}", text))
                if digits >= 8:
                    hits.append((i, printed_page_number(text, i), basis, label, digits))
                break
    if not hits:
        print("No statement pages auto-detected; search the .txt manually.")
        return
    print("CANDIDATE STATEMENT PAGES   (printed = hint only; PDF pg is exact)")
    print(f"{'PDF pg':>7} {'printed':>8}  {'basis':<13} {'statement':<15} {'numbers'}")
    print("-" * 62)
    for pdf_pg, printed, b, label, d in hits:
        print(f"{pdf_pg:>7} {printed:>8}  {b:<13} {label:<15} {d}")
    print(f"\nDump a page:  python scripts/show_page.py {doc_name} <PDF_PAGE>")

if __name__ == "__main__":
    main()
