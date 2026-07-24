"""
Retrieval strategies -- the "R" that varies across the 3 benchmark configs.

Each strategy takes a question sample and returns the context string that gets injected
into the prompt. Keeping this dead simple on purpose: the research question is about
model + retrieval-condition behaviour, not about building the world's best RAG stack.

  no_context   : model answers from parametric memory only (upper bound on hallucination)
  full_document: whole filing text in the prompt (long-context condition)
  topk_chunks  : naive character-chunk + embedding top-k (realistic RAG condition)

Filing text lives under data/filings/<source_doc>.txt -- you extract these yourself from
the investor-relations PDFs (see data/README.md). The harness never fetches them.
"""

from __future__ import annotations

import re
from functools import lru_cache

from .paths import data_path

FILINGS_DIR = data_path("filings")


class RetrievalError(RuntimeError):
    pass


@lru_cache(maxsize=32)
def _load_filing(source_doc: str) -> str:
    fp = FILINGS_DIR / f"{source_doc}.txt"
    if not fp.exists():
        raise RetrievalError(
            f"Missing filing text: {fp}. Extract it from the IR PDF first "
            f"(see data/README.md)."
        )
    text = fp.read_text(encoding="utf-8", errors="ignore")
    # Layout-preserving extraction pads table columns with runs of spaces -- good for
    # reading, bad for chunking (a 1200-char window ends up ~70% blank). Collapse runs
    # so each chunk carries real content. Newlines and page breaks are preserved.
    return re.sub(r"[ \t]{2,}", " ", text)


def no_context(_meta: dict) -> str:
    return ""


def full_document(meta: dict) -> str:
    return _load_filing(meta["source_doc"])


def _chunk(text: str, size: int = 1200, overlap: int = 200) -> list[str]:
    step = max(1, size - overlap)
    return [text[i : i + size] for i in range(0, len(text), step)]


def topk_chunks(meta: dict, question: str, k: int = 6) -> str:
    """
    Embedding top-k over character chunks. Uses sentence-transformers if available and
    falls back to a keyword-overlap ranker so the pipeline still runs on a machine
    without the embedding model installed (the fallback is clearly weaker -- note which
    one ran in your write-up).
    """
    text = _load_filing(meta["source_doc"])
    chunks = _chunk(text)
    if not chunks:
        return ""

    try:
        ranked = _embed_rank(question, chunks, k)
    except Exception:  # noqa: BLE001 - deliberate graceful degradation
        ranked = _keyword_rank(question, chunks, k)
    return "\n\n---\n\n".join(ranked)


@lru_cache(maxsize=1)
def _embedder():
    from sentence_transformers import SentenceTransformer  # lazy import

    return SentenceTransformer("all-MiniLM-L6-v2")


def _embed_rank(question: str, chunks: list[str], k: int) -> list[str]:
    import numpy as np

    model = _embedder()
    q = model.encode([question], normalize_embeddings=True)
    c = model.encode(chunks, normalize_embeddings=True, batch_size=64)
    scores = (c @ q.T).ravel()
    top = np.argsort(-scores)[:k]
    return [chunks[i] for i in sorted(top)]


def _keyword_rank(question: str, chunks: list[str], k: int) -> list[str]:
    terms = {t for t in question.lower().split() if len(t) > 3}
    scored = sorted(
        range(len(chunks)),
        key=lambda i: sum(chunks[i].lower().count(t) for t in terms),
        reverse=True,
    )
    return [chunks[i] for i in sorted(scored[:k])]


STRATEGIES = {
    "no_context": no_context,
    "full_document": full_document,
    "topk_chunks": topk_chunks,
}
