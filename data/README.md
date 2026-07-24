# Data: filings and questions

## Where filings come from (read this before downloading anything)

Use each company's **own investor-relations page** as the source for annual report PDFs.
Those are the clean, intended-for-public-distribution copies.

- **Do not scrape NSE, BSE, or data aggregators.** Check the Terms of Service of any site
  before automated access. Exchange and aggregator sites commonly prohibit scraping; IR
  pages are the right source and usually just a direct PDF link.
- Download the PDFs **by hand** (or a single manual `wget` of a URL you can see on the IR
  page). Keep the original PDF URL in `companies.yaml` for provenance.
- One filing per company is enough for the 1-week scope. Prefer the most recent full
  annual report (FY24/FY25) that has consolidated **and** standalone statements — you need
  both bases for the `consolidated_vs_standalone` questions.

## Turning a PDF into filing text

The harness reads plain text from `data/filings/<source_doc>.txt`. Extract it yourself:

```bash
# text-based PDF (most annual reports)
pip install pymupdf
python -c "import fitz,sys; d=fitz.open('RELIANCE-FY24.pdf'); \
open('data/filings/RELIANCE-FY24.txt','w').write(chr(12).join(p.get_text() for p in d))"
```

If a report is scanned (rare for large caps), OCR it (`ocrmypdf`) first. Keep the page
breaks (the form-feed `\f` above) — they help you cite `source_page` accurately.

`data/filings/` is git-ignored. **Do not commit the PDFs or extracted text.** Commit only
`companies.yaml` (the provenance list) and your `questions.jsonl`. This keeps the repo
clean and sidesteps any redistribution question about the reports themselves.

## Questions

You hand-write `data/questions/questions.jsonl` (see `questions/SCHEMA.md`). This is the
irreducible human part of the project — the verified questions and the failure taxonomy
are what make the benchmark credible, and they are yours, not the model's.
