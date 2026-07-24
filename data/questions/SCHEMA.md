# Question schema

One verified question per line in `questions.jsonl` (JSON Lines). **You** write every
row by reading the actual filing. The harness never generates questions or answers.

| field | type | required | notes |
|---|---|---|---|
| `id` | string | yes | stable unique id, e.g. `RELIANCE-FY24-Q07` |
| `company` | string | yes | ticker or short name |
| `fiscal_year` | string | yes | e.g. `FY24` |
| `question` | string | yes | the exact prompt shown to the model |
| `answer` | string | yes | the **verified** gold answer, in the unit named in the question |
| `numeric` | bool | yes | `true` for money/number answers, `false` for categorical (e.g. "consolidated") |
| `base_unit` | string | if numeric | `crore` \| `lakh` \| `million` \| `billion` \| `rupees` |
| `rel_tol` | float | no | per-question relative tolerance (default `0.01`); set tighter for exact figures |
| `statement_basis` | string | no | `consolidated` \| `standalone` — set when the question hinges on it |
| `question_type` | string | yes | tag for the taxonomy (see below) |
| `source_doc` | string | yes | filename stem under `data/filings/`, e.g. `RELIANCE-FY24` |
| `source_page` | int/string | yes | page in the PDF where you verified the answer |
| `split` | string | yes | `dev` or `heldout` (heldout feeds Project 2's before/after) |

## `question_type` tags (drive the failure taxonomy)

Use these consistently so the taxonomy table aggregates cleanly:

- `direct_lookup` — single figure stated on one line
- `unit_conversion` — answer requires lakh↔crore↔million reasoning (a predicted failure mode)
- `consolidated_vs_standalone` — same metric exists on both bases (a predicted failure mode)
- `yoy_change` — compute a delta or % between two years
- `multi_hop` — combine two+ figures (e.g. margin = profit / revenue)
- `retrieval_stress` — answer is buried far from any keyword the question uses

## Target coverage (≈40 questions, 5 companies)

Aim for a spread, not 40 direct lookups. A defensible mix for the write-up:
roughly 8 direct_lookup, 8 unit_conversion, 8 consolidated_vs_standalone, 6 yoy_change,
6 multi_hop, 4 retrieval_stress — adjust to what the filings actually support. Reserve
~10 as `heldout` for Project 2, balanced across types.
