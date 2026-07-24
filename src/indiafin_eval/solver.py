"""
Solver: build the prompt (system + retrieved context + question) and generate.

The system prompt deliberately gives the model an explicit licence to refuse ("If the
answer is not in the provided context, say so") so that refusal is a real option and we
can measure refusal_rate honestly rather than forcing a guess. Do NOT tune this prompt
per config -- keep it fixed across all 3 configs so the comparison is clean.
"""

from __future__ import annotations

from inspect_ai.solver import Generate, Solver, TaskState, solver

from .retrieval import STRATEGIES

SYSTEM_PROMPT = (
    "You are a careful financial analyst answering questions about an Indian company's "
    "annual report. Answer only from the provided context when context is given. "
    "Report figures in the unit the question asks for. State whether a figure is on a "
    "consolidated or standalone basis if the question specifies one. If the answer is "
    "not present in the context, reply exactly: 'Not available in the provided context.' "
    "Do not guess."
)


@solver
def financial_qa_solver(retrieval: str = "topk_chunks") -> Solver:
    if retrieval not in STRATEGIES:
        raise ValueError(f"Unknown retrieval strategy: {retrieval!r}")
    strat = STRATEGIES[retrieval]

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        meta = state.metadata or {}
        question = state.input_text

        if retrieval == "topk_chunks":
            context = strat(meta, question)
        else:
            context = strat(meta)

        if context:
            prompt = (
                f"Context from the annual report:\n\n{context}\n\n"
                f"Question: {question}\n\nAnswer:"
            )
        else:
            prompt = f"Question: {question}\n\nAnswer:"

        state.messages.insert(0, _system_message())
        state.user_prompt.text = prompt
        return await generate(state)

    return solve


def _system_message():
    from inspect_ai.model import ChatMessageSystem

    return ChatMessageSystem(content=SYSTEM_PROMPT)
