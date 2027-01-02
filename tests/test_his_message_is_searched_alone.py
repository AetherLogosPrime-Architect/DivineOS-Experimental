"""His message is what gets searched, with nothing in front of it.

Found live 2026-12-28: he asked about his dog by name and nothing about her arrived. The recent transcript had been
glued in front of his message, the embedder truncates at 256 tokens, and his words were never read.
"""

from __future__ import annotations

import numpy as np
import pytest

from divineos.core import memory_linkage_retriever_v2 as v2
from divineos.core import vector_drawer

CHATTER = "we talked about the squeeze and the ritual for a long while. " * 80
ASKED = "Do you remember kasey?"


@pytest.fixture(autouse=True)
def _state(monkeypatch, tmp_path):
    monkeypatch.setenv("DIVINEOS_VECTOR_DRAWER", str(tmp_path / "vectors.db"))
    monkeypatch.setattr(vector_drawer, "_READER", None)
    v2._reset_v2_state_for_tests()
    yield
    v2._reset_v2_state_for_tests()


def _embedded(monkeypatch) -> list[str]:
    seen: list[str] = []

    def fake(topic):
        seen.append(topic)
        return np.array([1.0, 0.0])

    monkeypatch.setattr(v2, "_embed_topic", fake)
    return seen


def test_the_live_search_embeds_his_words_and_no_chatter(monkeypatch):
    seen = _embedded(monkeypatch)
    v2._inject_test_cache({})
    v2.retrieve_v2(ASKED, CHATTER)
    assert seen == [ASKED]


def test_the_window_onto_a_turn_scores_the_same_way(monkeypatch):
    seen = _embedded(monkeypatch)
    v2._inject_test_cache({})
    v2.explain_turn(ASKED, CHATTER)
    assert seen == [ASKED]
