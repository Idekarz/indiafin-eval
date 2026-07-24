# Filing 1 — Infosys Limited, FY2025-26

Working notes for the IndiaFin-Eval question set built over Infosys' annual report.
This documents provenance, the figures behind each question, and the design problems the
filing exposed in the harness.

> **No benchmark results appear in this document.** No model has been run against these
> questions yet. Accuracy, hallucination rate, refusal rate, and unit-error rate are all
> still unmeasured. The results table in the main README stays empty until runs exist.

---

## 1. Source

| | |
|---|---|
| Company | Infosys Limited |
| Report | Integrated Annual Report **2025-26** |
| Period | Year ended **March 31, 2026** |
| PDF pages | 383 |
| PDF created | 2026-05-30 (per document metadata) |
| Auditor sign-off | April 23, 2026, Bengaluru (Deloitte Haskins & Sells LLP) |
| `source_doc` | `INFOSYS-FY26` |
| IR PDF URL | _fill in the exact investor-relations URL you downloaded from_ |
| ToS checked | _set to true once you've read that site's terms_ |

### Naming correction

The file arrived named `INFOSYS-FY25.pdf`, but the document's own metadata and every
statement column read **2025-26 / year ended March 31, 2026**. It is the **FY26** report.
All questions are tagged `fiscal_year: FY26` and `source_doc: INFOSYS-FY26`.

Rename the local PDF to match. Had this gone unnoticed, all 10 questions would have carried
wrong metadata — visible to anyone who opened the report.

The FY25 comparative column is present in this same document, so FY25 questions can be
written from it later if needed.

### Extraction

```bash
python scripts/prep_filing.py <path>/INFOSYS-FY26.pdf INFOSYS-FY26
```

PyMuPDF with `sort=True` (layout-preserving). Produces ~3.88M characters, of which ~1.09M
are non-space — the rest is column padding. `data/filings/` is git-ignored; the filing text
is not redistributed in this repo.

---

## 2. Statement pages located

Page numbers are **PDF pages** (what your viewer shows). The report's own printed page
numbers run +31 ahead.

| PDF page | Printed | Basis | Statement |
|---|---|---|---|
| 208 | 239 | standalone | Balance Sheet |
| **209** | 240 | standalone | **Statement of Profit and Loss** |
| **210** | 241 | standalone | P&L continued — OCI, EPS |
| 286 | 317 | consolidated | Balance Sheet |
| **287** | 318 | consolidated | **Statement of Profit and Loss** |
| **288** | 319 | consolidated | P&L continued — attribution, EPS |

---

## 3. Figures behind the question set

All in ₹ crore except EPS (₹ per share). Read from the pages cited above; every one was
re-checked against a printed dump of its source page.

### Consolidated (p287–288)

| Line item | FY26 | FY25 |
|---|---|---|
| Revenue from operations | 1,78,650 | 1,62,990 |
| Other income, net | 4,322 | 3,600 |
| Total income | 1,82,972 | 1,66,590 |
| Employee benefit expenses | 95,094 | 85,950 |
| Total expenses | 1,41,688 | 1,28,982 |
| Profit before exceptional item and tax | 41,284 | 37,608 |
| Exceptional item — Impact of Labour Codes | 1,289 | – |
| Profit before tax | 39,995 | 37,608 |
| **Profit for the year** | **29,474** | 26,750 |
| — attributable to owners of the Company | 29,440 | 26,713 |
| — attributable to non-controlling interests | 34 | 37 |
| Basic EPS (₹) | 71.58 | 64.50 |

### Standalone (p209–210)

| Line item | FY26 | FY25 |
|---|---|---|
| Revenue from operations | 1,48,819 | 1,36,592 |
| Other income, net | 6,491 | 4,782 |
| Total income | 1,55,310 | 1,41,374 |
| Employee benefit expenses | 73,239 | 67,466 |
| Total expenses | 1,15,407 | 1,05,933 |
| Exceptional item — Impact of Labour Codes | 1,146 | – |
| Profit before tax | 38,757 | 35,441 |
| **Profit for the year** | **29,211** | 25,568 |
| Basic EPS (₹) | 70.87 | 61.58 |

---

## 4. The 10 questions

| ID | Type | Split | Gold | Unit | `rel_tol` | Source |
|---|---|---|---|---|---|---|
| Q01 | direct_lookup | dev | 178650 | crore | 0.01 | p287 |
| Q02 | direct_lookup | heldout | 70.87 | rupees | 0.001 | p210 |
| Q03 | consolidated_vs_standalone | dev | 148819 | crore | 0.01 | p209 |
| Q04 | consolidated_vs_standalone | dev | 29474 | crore | **0.0005** | p287 |
| Q05 | consolidated_vs_standalone | dev | 29440 | crore | 0.002 | p288 |
| Q06 | unit_conversion | heldout | 17865000 | lakh | 0.01 | p287 |
| Q07 | unit_conversion | dev | 292110 | million | 0.01 | p209 |
| Q08 | yoy_change | dev | 15660 | crore | 0.01 | p287 |
| Q09 | multi_hop | heldout | 29831 | crore | 0.01 | p209+p287 |
| Q10 | retrieval_stress | dev | 1289 | crore | 0.002 | p287 |

Derived answers (arithmetic re-checked):

- Q06 = 1,78,650 crore × 100 = 17,865,000 lakh
- Q07 = 29,211 crore × 10 = 292,110 million
- Q08 = 1,78,650 − 1,62,990 = 15,660 crore
- Q09 = 1,78,650 − 1,48,819 = 29,831 crore

Verification performed: each literal answer confirmed present on its cited page in the
extracted text; each derived answer's arithmetic recomputed; the printed page dumps read
by hand against the gold values.

---

## 5. What this filing exposed in the harness

The single most useful output of filing 1 was four design problems, three of which would
have silently corrupted results.

### 5.1 Tolerance collision on the profit figures

Consolidated profit **29,474** and standalone profit **29,211** are only **0.89% apart**.
Under the default `rel_tol: 0.01` (1%), a model answering the *wrong basis* would have been
scored **correct** — making every consolidated-vs-standalone profit question unable to
measure the thing it exists to measure.

Worse, consolidated profit splits three ways within 0.12%:

- 29,474 — profit for the year (total)
- 29,440 — attributable to owners of the Company
- 34 — attributable to non-controlling interests

Q04 now runs at `rel_tol: 0.0005` and names the basis explicitly ("before attribution
between owners and non-controlling interests"). Q05 targets the owners figure directly.

**Rule for remaining filings:** whenever two defensible answers sit close together, set
`rel_tol` tighter than the gap, or the question cannot discriminate.

### 5.2 The `unit_conversion` category did not work

The normalizer converts units before comparing, so "1,78,650 crore" and "17,865,000 lakh"
compare as equal. Correct for most questions — but it meant a model that **never performed
the requested conversion** still scored correct. The scorer was erasing the exact failure
mode the benchmark exists to measure.

Fix: `detect_unit()` in `normalize.py`, a `require_unit` question flag, and a new
**`unit_error`** category with its own `unit_error_rate()` metric. Right quantity stated in
the wrong unit is now its own taxonomy bucket, which is strictly better than the original
design — the predicted lakh/crore failure mode is directly measurable rather than folded
into hallucination.

### 5.3 EPS carries a hidden basis trap

Standalone basic EPS **70.87** vs consolidated basic EPS **71.58** — exactly **1.00%**
apart. Q02 is tagged `direct_lookup` but functions as a basis trap: at `rel_tol: 0.001`, a
model reaching for the consolidated figure is scored `hallucination`.

### 5.4 Layout padding was degrading retrieval

Layout-preserving extraction pads table columns with ~2.78M spaces. Effect on the chunker:

| | chunks | non-space chars per 1200-char chunk |
|---|---|---|
| padded | 3,883 | 335 |
| collapsed | 1,288 | 1,012 |

Chunks were ~70% blank. `retrieval.py` now collapses runs of spaces at load time; the
stored text keeps its padding so `show_page.py` output stays readable.

---

## 6. Harness changes made during this filing

| Change | File |
|---|---|
| `detect_unit()` + unit alias canonicalization | `normalize.py` |
| `UNIT_ERROR` category | `scoring.py` |
| `require_unit` parameter and logic | `scoring.py` |
| `unit_error_rate()` metric, registered on scorer | `scoring.py` |
| `require_unit` passed from question metadata | `dataset.py` |
| Whitespace collapse at filing load | `retrieval.py` |
| `prep_filing.py` — extract + locate statement pages | `scripts/` |
| `show_page.py` — dump a page for verification | `scripts/` |
| 6 regression tests | `tests/test_scoring.py` |

Test suite: **24 passing**.

---

## 7. Open items

- [ ] Record the exact IR PDF URL and set `tos_checked: true` in `data/companies.yaml`
- [ ] Rename the local PDF from `INFOSYS-FY25.pdf` to `INFOSYS-FY26.pdf`
- [ ] `pip install sentence-transformers` — without it `topk_chunks` silently falls back to
      a weak keyword ranker, and configs B/C would measure that instead of real retrieval
- [ ] 4 more filings, ~30 more questions
- [ ] Run the 3 configs; only then does the results table get populated

---

## 8. Reproducing this filing

```bash
python scripts/prep_filing.py <path>/INFOSYS-FY26.pdf INFOSYS-FY26
python scripts/show_page.py INFOSYS-FY26 287   # consolidated P&L
python scripts/show_page.py INFOSYS-FY26 288   # attribution + EPS
python scripts/show_page.py INFOSYS-FY26 209   # standalone P&L
python scripts/show_page.py INFOSYS-FY26 210   # standalone EPS
python -m pytest -q
```
