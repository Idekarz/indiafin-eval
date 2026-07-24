#!/usr/bin/env python
"""python scripts/show_page.py <SOURCE_DOC_NAME> <PDF_PAGE_NUMBER>"""
from __future__ import annotations
import sys
from pathlib import Path

def repo_root() -> Path:
    p = Path(__file__).resolve()
    for parent in p.parents:
        if (parent / "pyproject.toml").exists():
            return parent
    return Path.cwd()

def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    doc_name, page_arg = sys.argv[1], sys.argv[2]
    try:
        page_no = int(page_arg)
    except ValueError:
        sys.exit(f"Page must be an integer, got {page_arg!r}")
    fp = repo_root() / "data" / "filings" / f"{doc_name}.txt"
    if not fp.exists(): sys.exit(f"Not found: {fp}\nRun prep_filing.py first.")
    pages = fp.read_text(encoding="utf-8", errors="ignore").split("\f")
    if not 1 <= page_no <= len(pages):
        sys.exit(f"Page {page_no} out of range (1-{len(pages)}).")
    print(f"===== {doc_name} | PDF page {page_no} of {len(pages)} =====\n")
    print(pages[page_no - 1].rstrip())
    print(f"\n===== end of page {page_no} =====")

if __name__ == "__main__":
    main()
