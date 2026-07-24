"""
Resolve data paths against the repo root, not the current working directory.

Inspect changes CWD to the task file's directory when it runs a task, so plain relative
paths like "data/questions/..." break. We walk up from this file to the repo root (the
dir containing pyproject.toml) and resolve data paths there.
"""

from __future__ import annotations

from pathlib import Path


def repo_root() -> Path:
    p = Path(__file__).resolve()
    for parent in p.parents:
        if (parent / "pyproject.toml").exists():
            return parent
    # Fallback: two levels up from src/indiafin_eval/
    return p.parents[2]


def data_path(*parts: str) -> Path:
    return repo_root().joinpath("data", *parts)
