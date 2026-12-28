"""The chat page, run headless with Streamlit's own test tool. No language model is called."""

from collections.abc import Iterator
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from loan_assistant.config import settings
from loan_assistant.rag.retrieve import get_retriever

APP = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")


@pytest.fixture(autouse=True)
def fresh_caches() -> Iterator[None]:
    """Each test loads the index itself, and leaves nothing behind for the next one."""
    st.cache_resource.clear()
    get_retriever.cache_clear()
    yield
    st.cache_resource.clear()
    get_retriever.cache_clear()


def test_empty_chat_offers_example_questions() -> None:
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception and not app.error
    examples = [b for b in app.button if (b.key or "").startswith("example-")]
    assert len(examples) == 4


def test_question_about_another_bank_is_declined_in_the_chat() -> None:
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.chat_input[0].set_value("What is the SBI home loan interest rate?").run()
    assert not app.exception
    assert "I couldn't find that" in app.info[0].value


def test_missing_index_says_how_to_rebuild(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "index_dir", tmp_path)
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert "Could not load the knowledge base" in app.error[0].value
    assert app.code[0].value == "python -m loan_assistant.build --step index"
