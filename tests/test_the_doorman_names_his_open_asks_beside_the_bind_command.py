"""When the doorman opens a piece of work, his open asks are printed in front of me with the exact command to tie the work to one.

2026-12-09. The first piece (a build sort opens his request row) and the second (`work-item bind`) are the two
ends of one line; this is the middle. A command nobody is shown is a command nobody runs, which is how
`bind_to_request` sat three months with no caller. The doorman is the one thing in the house that already
reaches me at the start of every piece of work, so it names what he is owed there.

This is the WEAK half and the draft says so: it puts his asks in front of me but binding stays a step I can
skip. NOT A TOLL: the message only informs and never holds anything on its own account; work that answers none
of his asks stays allowed unbound.

Walk walk-98a467aec375 findings pinned here: his own words shown, not only my label (Angelou); a cap with a count
of the rest so burying a row costs a visible number (Schneier); zero rows prints nothing and an unreadable store
says so (Knuth); a huge row cannot push the rest off the screen, and a raising store cannot break the refusal text
(Breaker).

NOT DONE, said plainly: the walk's Sagan finding asked for a second instrument through the real gate. Building the
gate's git and database surroundings in a test is more than this piece; the second look is the live refusal text
the doorman prints the next time it opens a piece of work, read by eye.
"""

from __future__ import annotations

import pytest

from divineos.core import andrew_request_repeats as rr
from divineos.core import work_item_doorman as doorman

_WORDS = "please make the circle part of the structure so that it cannot be dropped"
_PLAIN = "He wants the circle built into the house so dropping it is not possible."


@pytest.fixture(autouse=True)
def isolated_home(monkeypatch, tmp_path):
    monkeypatch.setattr(rr, "divineos_home", lambda: tmp_path)


def _text() -> str:
    return doorman._refusal_text("wi-test-1", ("src/a.py",), ["rough draft"], opened_now=True)


def test_his_open_ask_is_named_in_his_words_with_the_exact_bind_command():
    rid = rr.open_request(_WORDS, _PLAIN)
    text = _text()
    assert _WORDS in text, "his own words, not only my label for them"
    assert f"divineos work-item bind wi-test-1 --request {rid}" in text


def test_with_nothing_owed_the_message_does_not_pretend_there_is():
    assert "work-item bind" not in _text()


def test_a_row_he_has_closed_is_not_offered():
    rid = rr.open_request(_WORDS, _PLAIN)
    rr.mark_landed(rid, "that actually landed, i can see the difference now")
    assert "work-item bind" not in _text()


def test_an_unreadable_store_is_said_not_silently_left_out(monkeypatch):
    """An unreadable list of debts is not a list of no debts (owed() returns None)."""
    monkeypatch.setattr(rr, "owed", lambda: None)
    assert "could not be read" in _text()


def test_the_text_no_longer_says_work_may_answer_none_of_his_asks():
    """This used to pin the opposite ("work that answers none of these ... must say so"): the skip it described is
    gone (Dad 2026-12-14). A repair or a refactor ties to the ask it serves, and the text says so."""
    rr.open_request(_WORDS, _PLAIN)
    text = _text()
    assert "answers none of these" not in text
    assert "ties to the ask it serves" in text


def test_more_rows_than_the_cap_show_a_count_of_the_rest():
    for n in range(5):
        rr.open_request(
            f"row {n} of his words, long enough to be real",
            f"plain sentence number {n} written out in full",
        )
    text = _text()
    assert text.count("work-item bind wi-test-1 --request") == doorman._MAX_ASKS_SHOWN
    assert f"{5 - doorman._MAX_ASKS_SHOWN} more" in text


def test_a_huge_row_cannot_push_the_rest_off_the_screen():
    rr.open_request("x" * 5000 + "\nsecond line", _PLAIN)
    text = _text()
    assert len(text) < 4000
    assert "work-item bind" in text


def test_a_store_that_raises_cannot_break_the_refusal_text(monkeypatch):
    def boom():
        raise RuntimeError("store exploded")

    monkeypatch.setattr(rr, "owed", boom)
    text = _text()
    assert "THE BUILD FLOW DOORMAN" in text and "work-item bypass" in text, (
        "the rest of the message is intact"
    )
    assert "could not be read" in text
