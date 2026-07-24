"""
Load the hand-written question set into Inspect Samples.

Question file format: JSON Lines, one verified question per line. See
data/questions/SCHEMA.md for the field contract. Every question you write is a row here;
the harness never invents questions or answers.
"""

from __future__ import annotations

import json
from pathlib import Path

from inspect_ai.dataset import MemoryDataset, Sample


def load_questions(path: str | Path, split: str | None = None) -> MemoryDataset:
    """
    Read a JSONL question file into a MemoryDataset.

    `split` optionally filters on the `split` field ("dev" / "heldout") so Project 2 can
    train on dev and report before/after on the held-out set through the same harness.
    """
    path = Path(path)
    samples: list[Sample] = []
    with path.open(encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            raw = raw.strip()
            if not raw or raw.startswith("//"):
                continue
            try:
                row = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc

            if split is not None and row.get("split") != split:
                continue

            samples.append(
                Sample(
                    id=row["id"],
                    input=row["question"],
                    target=str(row["answer"]),
                    metadata={
                        "company": row.get("company"),
                        "fiscal_year": row.get("fiscal_year"),
                        "question_type": row.get("question_type"),
                        "statement_basis": row.get("statement_basis"),  # consolidated / standalone
                        "numeric": row.get("numeric", True),
                        "base_unit": row.get("base_unit", "crore"),
                        "rel_tol": row.get("rel_tol", 0.01),
                        "require_unit": row.get("require_unit", False),
                        "source_page": row.get("source_page"),
                        "source_doc": row.get("source_doc"),
                        "split": row.get("split", "dev"),
                    },
                )
            )
    if not samples:
        raise ValueError(f"No questions loaded from {path} (split={split!r}).")
    return MemoryDataset(samples)
