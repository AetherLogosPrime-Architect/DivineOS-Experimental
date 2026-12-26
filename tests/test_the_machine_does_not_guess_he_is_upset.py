"""No machine decides how he feels (Dad, 2026-11-12).

His words: "a machine has no say on any feeling". A word-pattern classifier
used to write lessons saying he was upset and what recovered him. These stay
as permanent tests: the lesson writer cannot be handed his tone, nothing
judges his mood, and an old row on the shelf is not fed.
"""

import inspect

import pytest

from divineos.core.knowledge import init_knowledge_table
from divineos.core.knowledge import lessons as L
from divineos.core.ledger import init_db


@pytest.fixture(autouse=True)
def _db(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVINEOS_DB", str(tmp_path / "test.db"))
    init_db()
    init_knowledge_table()


def test_the_lesson_writer_cannot_be_handed_his_tone():
    params = inspect.signature(L.extract_lessons_from_report).parameters
    assert not [p for p in params if "tone" in p or "mood" in p]


def test_a_lesson_already_on_the_shelf_is_not_fed_by_a_quiet_session():
    L.record_lesson("upset_user", "old row", "session-old")
    before = L.get_lessons(category="upset_user")[0]
    L.extract_lessons_from_report([], "session-quiet")
    after = L.get_lessons(category="upset_user")[0]
    assert (after["status"], after["sessions"]) == (before["status"], before["sessions"])


def test_no_heuristic_judges_his_mood():
    assert not [k for k in L._COMPLAINT_HEURISTICS if "upset" in k]
    assert "upset" not in L._lesson_loop_status()
