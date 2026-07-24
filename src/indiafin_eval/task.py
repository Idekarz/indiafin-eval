"""
Task definitions for IndiaFin-Eval.

Run a single config from the CLI:

    inspect eval src/indiafin_eval/task.py@indiafin_topk --model anthropic/claude-...
    inspect eval src/indiafin_eval/task.py@indiafin_fulldoc --model openai/gpt-...
    inspect eval src/indiafin_eval/task.py@indiafin_nocontext --model hf/local-model

`configs/models.yaml` records exactly which (model x retrieval) triples make up your
3 published configs so the run is reproducible. The task file just exposes the building
blocks; scripts/run_all.sh drives the 3 official runs.

QUESTION_FILE defaults to the example file so the pipeline is runnable out of the box.
Point it at your real questions.jsonl once you have written them.
"""

from __future__ import annotations

import os

from inspect_ai import Task, task

# Absolute imports (not relative): Inspect loads this file by path, so it runs without a
# package context. The package is installed (`pip install -e .`), so these resolve.
from indiafin_eval.dataset import load_questions
from indiafin_eval.paths import data_path
from indiafin_eval.scoring import financial_qa_scorer
from indiafin_eval.solver import financial_qa_solver

QUESTION_FILE = os.environ.get(
    "INDIAFIN_QUESTIONS", str(data_path("questions", "questions.example.jsonl"))
)
SPLIT = os.environ.get("INDIAFIN_SPLIT")  # None = all; "dev" / "heldout" for Project 2


def _task(retrieval: str) -> Task:
    return Task(
        dataset=load_questions(QUESTION_FILE, split=SPLIT),
        solver=financial_qa_solver(retrieval=retrieval),
        scorer=financial_qa_scorer(),
    )


@task
def indiafin_nocontext() -> Task:
    return _task("no_context")


@task
def indiafin_fulldoc() -> Task:
    return _task("full_document")


@task
def indiafin_topk() -> Task:
    return _task("topk_chunks")
