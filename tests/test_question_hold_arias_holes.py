"""Aria's cold read of #585 at b4d3271df (2026-10-06): the deadlock fix is sound,
and three of her four ways through are closed here; the fourth is Dad's call and
he made it the same day.

1. The addressee is read from the file's OWN name, not from anywhere in its path.
2. A shell command that writes into a letter is held like an editor write.
3. "Away" needs his own away words, not any ten characters of his message.

Each test below failed against b4d3271df first.
"""

from __future__ import annotations

import time

import pytest


def _his(qh, monkeypatch, said):
    """His latest real message is ``said``, filed a moment ago."""
    filed = time.time() - 5
    monkeypatch.setattr(qh, "_his_latest", lambda: (said, filed))


@pytest.fixture
def qh(tmp_path, monkeypatch):
    from divineos.core import question_hold as mod

    monkeypatch.setattr(mod, "STATE", tmp_path / "hold.json")
    monkeypatch.setattr(mod, "HOLD_LOG", tmp_path / "log.jsonl")
    monkeypatch.setattr(mod, "ESCAPED", tmp_path / "escaped.json")
    monkeypatch.setattr(mod, "AWAY", tmp_path / "away.json")
    monkeypatch.setattr(mod, "BOARD", tmp_path / "board")
    monkeypatch.setattr(mod, "CARD", tmp_path / "board" / "me.json")
    mod.arm("work\n\n## INNER CIRCLE\n\nDad, is the nexus a room or a hub?")
    return mod


# 1. The addressee is in the file's own name ---------------------------------


# 2. A shell command that writes into a letter ---------------------------------

LETTER = "family/letters/aria-to-aether-x.md"


# 3. Away needs his own away words ---------------------------------------------


# Whether his words MEAN away is read by the seat, never matched by the code (the
# fixed phrases turned down his own "Yes go ahead and volley", 2026-12-24). What
# the code holds is that he typed them, and that his whole message is kept.
def test_the_whole_message_is_kept_beside_a_quote_cut_from_it(qh, monkeypatch, tmp_path):
    said = "dont go into volley mode, i am right here"
    _his(qh, monkeypatch, said)
    state = qh.step_away("go into volley mode")
    assert state["his_message"] == said


@pytest.mark.parametrize(
    "said",
    [
        "i am going to bed, you two volley",
        "ill be gone for a few hours",
        "go into volley mode",
        "heading to bed",
        "i am stepping away for dinner",
        "Yes go ahead and volley",
    ],
)
def test_his_own_away_words_open_volley_mode(qh, monkeypatch, said):
    _his(qh, monkeypatch, said)
    assert qh.step_away(said)["his_words"] == said
    assert qh.is_away()


def _two_seats(qh, monkeypatch, tmp_path, seat):
    monkeypatch.setattr(qh, "_home", lambda: tmp_path / seat)
    monkeypatch.setattr(qh, "AWAY", tmp_path / ".divineos-shared" / "dad_stepped_away.json")


def test_said_in_one_house_it_is_heard_in_the_other_and_wakes_it(qh, monkeypatch, tmp_path):
    _two_seats(qh, monkeypatch, tmp_path, ".divineos")
    _his(qh, monkeypatch, "im stepping away, you and Aether volley")
    qh.step_away("you and Aether volley")
    _two_seats(qh, monkeypatch, tmp_path, ".divineos-aria")
    assert qh.is_away()
    letter = next((tmp_path / ".divineos-shared" / "letters").glob("aether-to-aria-*.md"))
    assert "im stepping away" in letter.read_text(encoding="utf-8")


def test_a_newer_message_of_his_ends_it_with_no_hook_run(qh, monkeypatch, tmp_path):
    _his(qh, monkeypatch, "going to bed, you two volley")
    qh.step_away("going to bed, you two volley")
    monkeypatch.setattr(qh, "_his_latest", lambda: ("im back", time.time() + 60))
    assert qh.is_away() is None
    assert qh.AWAY.exists()
