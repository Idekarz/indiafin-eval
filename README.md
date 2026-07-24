# IndiaFin-Eval

An LLM evaluation benchmark for **question answering over Indian company annual reports**
(NSE/BSE-listed, sourced from investor-relations filings).

Existing financial-QA benchmarks — FinanceBench, FinQA, TAT-QA — are built on **US SEC**
filings. IndiaFin-Eval targets the Indian reporting context, where the failure surface is
different: figures are denominated in **lakh/crore**, and the same metric is routinely
reported on both a **consolidated** and a **standalone** basis. IndiaFin-Eval measures not
just accuracy but, separately, **hallucination rate** and **refusal rate** — because a
model that invents a plausible wrong figure is a different (and worse) risk than one that
declines.

> **Status:** harness complete and tested; question set and results in progress.
> Every metric below is a placeholder until produced by a run. **No numbers in this repo
> are fabricated** — empty cells mean "not yet measured."

## What's here

```
src/indiafin_eval/
  normalize.py   lakh/crore/million unit + number normalization (unit-tested)
  scoring.py     custom Inspect scorer: correct / hallucination / refusal / wrong_other
  dataset.py     loads your hand-written questions.jsonl
  retrieval.py   3 conditions: no_context / full_document / topk_chunks
  solver.py      fixed system prompt + context injection
  task.py        the 3 Inspect tasks
  report.py      reads eval logs -> benchmark table + taxonomy audit CSV
data/            question schema, ToS-safe sourcing guide, synthetic fixture
configs/         the 3 published (model x retrieval) configs
tests/           unit tests for normalization + classification
```

## Method (in one paragraph)

I hand-write ~40 questions with **verified** answers and page citations over **5** real
annual reports, tagging each with a `question_type` (unit_conversion,
consolidated_vs_standalone, yoy_change, multi_hop, …). Every question runs through
**[Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai)** under **3 configs**. A
custom scorer normalizes units, compares within tolerance, and classifies each response
as correct, a committed **hallucination**, or a **refusal**. I then hand-audit every
non-correct transcript to build the failure taxonomy. Methodology follows Hamel Husain's
[evals FAQ](https://hamel.dev/blog/posts/evals-faq/); design references FinanceBench and
FinQA.

## Quickstart

```bash
pip install -e ".[retrieval,dev]"
make test          # unit tests (no API key, no cost)
make smoke         # end-to-end on the synthetic fixture via mockllm (no API key)
# then, with your real questions + a model:
INDIAFIN_QUESTIONS=data/questions/questions.jsonl bash scripts/run_all.sh
python -m indiafin_eval.report logs
```

## Benchmark table

_Produced by `report.py` from your runs. Placeholders until then._

| Config | Model | Retrieval | n | Accuracy | Hallucination rate | Refusal rate |
|---|---|---|---|---|---|---|
| A | _frontier_ | full document | _TBD_ | _TBD_ | _TBD_ | _TBD_ |
| B | _frontier_ | top-k chunks | _TBD_ | _TBD_ | _TBD_ | _TBD_ |
| C | _open 7–8B (fine-tune base)_ | top-k chunks | _TBD_ | _TBD_ | _TBD_ | _TBD_ |

## Failure taxonomy

_Categories below are **hypotheses** based on the structure of Indian filings. They become
results only after hand-auditing the transcripts (`taxonomy_audit.csv`). Counts are
filled from what is actually observed — do not report a mode that did not occur._

| Failure mode | Hypothesis | Observed count | Example (from transcript) |
|---|---|---|---|
| Lakh/crore unit-conversion error | expected to be common | _TBD_ | _TBD_ |
| Consolidated vs standalone confusion | expected to be common | _TBD_ | _TBD_ |
| Fabricated figure not in source | _TBD_ | _TBD_ | _TBD_ |
| YoY / multi-hop arithmetic error | _TBD_ | _TBD_ | _TBD_ |

## Honesty note

The verified questions and the hand-audited taxonomy are the human core of this project.
The auto-classifier in `scoring.py` is a first pass to be corrected by hand before any
number is published. Results tables are generated from Inspect logs, never typed by hand.

## References

- Inspect AI — https://github.com/UKGovernmentBEIS/inspect_ai
- FinanceBench — https://github.com/patronus-ai/financebench
- FinQA — https://github.com/czyssrs/FinQA
- Evals FAQ (Hamel Husain) — https://hamel.dev/blog/posts/evals-faq/

## License

MIT for the code. The annual reports are the property of their respective companies and
are **not** redistributed here (see `data/README.md`).
