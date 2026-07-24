"""
Turn Inspect eval logs into (a) the benchmark table and (b) a per-sample CSV that seeds
the hand-audited failure taxonomy.

Every number this prints comes from a log you actually produced. It never fills a cell
it cannot read from a log -- missing configs show as an empty row so you can see what
still needs to run.

Usage:
    python -m indiafin_eval.report ./logs           # after your runs land in ./logs
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

from inspect_ai.log import list_eval_logs, read_eval_log


def _metric_value(results, name: str):
    """Pull a scalar metric out of an Inspect EvalResults, or None if absent."""
    for score in results.scores:
        for metric_name, metric in score.metrics.items():
            if metric_name == name:
                return metric.value
    return None


def build_table(log_dir: str) -> list[dict]:
    rows = []
    for info in list_eval_logs(log_dir):
        log = read_eval_log(info.name, header_only=True)
        if log.status != "success" or log.results is None:
            continue
        rows.append(
            {
                "task": log.eval.task,
                "model": log.eval.model,
                "n": log.results.total_samples,
                "accuracy": _metric_value(log.results, "accuracy"),
                "hallucination_rate": _metric_value(log.results, "hallucination_rate"),
                "refusal_rate": _metric_value(log.results, "refusal_rate"),
                "stderr": _metric_value(log.results, "stderr"),
            }
        )
    return rows


def _fmt(x) -> str:
    return "—" if x is None else (f"{x:.3f}" if isinstance(x, float) else str(x))


def print_markdown_table(rows: list[dict]) -> None:
    cols = ["task", "model", "n", "accuracy", "hallucination_rate", "refusal_rate", "stderr"]
    print("| " + " | ".join(cols) + " |")
    print("| " + " | ".join("---" for _ in cols) + " |")
    for r in rows:
        print("| " + " | ".join(_fmt(r.get(c)) for c in cols) + " |")


def dump_sample_audit(log_dir: str, out_csv: str = "taxonomy_audit.csv") -> int:
    """
    One row per non-correct sample, with the auto-category to be hand-corrected.
    This CSV is the raw material for the failure taxonomy -- you edit the `final_category`
    and `notes` columns yourself.
    """
    written = 0
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            ["task", "model", "sample_id", "company", "question_type",
             "auto_category", "final_category", "target", "model_answer", "notes"]
        )
        for info in list_eval_logs(log_dir):
            log = read_eval_log(info.name)
            if log.samples is None:
                continue
            for s in log.samples:
                score = s.scores.get("financial_qa_scorer") if s.scores else None
                cat = (score.metadata or {}).get("category") if score else None
                if cat == "correct":
                    continue
                writer.writerow([
                    log.eval.task, log.eval.model, s.id,
                    (score.metadata or {}).get("company") if score else "",
                    (score.metadata or {}).get("question_type") if score else "",
                    cat, "", s.target, s.output.completion if s.output else "", "",
                ])
                written += 1
    return written


if __name__ == "__main__":
    log_dir = sys.argv[1] if len(sys.argv) > 1 else "logs"
    if not Path(log_dir).exists():
        sys.exit(f"Log dir not found: {log_dir}. Run some evals first.")
    table = build_table(log_dir)
    print("\n## Benchmark table (from your runs)\n")
    print_markdown_table(table)
    n = dump_sample_audit(log_dir)
    print(f"\nWrote taxonomy_audit.csv with {n} non-correct samples to hand-audit.")
