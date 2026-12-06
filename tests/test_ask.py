from dataclasses import replace
from datetime import date
from typing import Any

from loan_assistant.ask import format_answer
from loan_assistant.rag.generate import Source
from loan_assistant.rag.pipeline import Answer
from loan_assistant.rag.retrieve import RetrievedChunk

AS_OF = date(2026, 10, 28)


BASE = Answer(
    text="  Rate is 7.25% [1][3].  ",
    sources=[
        Source(3, "Home Loan", "https://bankofmaharashtra.bank.in/home"),
        Source(1, "Home Loan", "https://bankofmaharashtra.bank.in/home"),
        Source(2, "Car Loan", "https://bankofmaharashtra.bank.in/car"),
    ],
    chunks=[],
    provider="groq/model",
    latency_ms=812,
    data_as_of=AS_OF,
)


def make_answer(**overrides: Any) -> Answer:
    return replace(BASE, **overrides)


def test_sources_are_grouped_by_page_in_citation_order() -> None:
    out = format_answer(make_answer())
    lines = out.splitlines()
    assert lines[0] == "Rate is 7.25% [1][3]."  # surrounding whitespace stripped
    assert "Sources:" in lines
    assert "  [1][3] Home Loan - https://bankofmaharashtra.bank.in/home" in lines
    assert "  [2] Car Loan - https://bankofmaharashtra.bank.in/car" in lines
    assert lines.index("  [1][3] Home Loan - https://bankofmaharashtra.bank.in/home") < lines.index(
        "  [2] Car Loan - https://bankofmaharashtra.bank.in/car"
    )


def test_status_line_for_an_answer() -> None:
    last = format_answer(make_answer()).splitlines()[-1]
    assert last == "(answered; provider: groq/model; 812 ms; data as of 2026-10-28)"


def test_refusal_has_no_sources_and_says_why() -> None:
    out = format_answer(make_answer(sources=[], refused=True, reason="low-score", provider="none"))
    assert "Sources:" not in out
    assert out.splitlines()[-1].startswith("(refused: low-score; provider: none;")


def test_context_is_only_shown_when_asked() -> None:
    chunk = RetrievedChunk({"id": "home#rates#1"}, 0.0325, 0.812, 1, None)
    answer = make_answer(chunks=[chunk])
    assert "Retrieved context:" not in format_answer(answer)
    out = format_answer(answer, show_context=True)
    assert "Retrieved context:" in out
    assert (
        "  [1] score=0.033 cosine=0.812 vector_rank=1 bm25_rank=None id=home#rates#1"
        in out.splitlines()
    )
