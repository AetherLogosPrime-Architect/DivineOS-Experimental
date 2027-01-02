"""The doorman holds work until it is tied to one of his open asks.

His words: "i have to beg and cry and ask just for a build to even start" (the open ask the house keeps as #3) and
2026-12-14: "If you can skip it then its not working is it?". #907 built `work-item bind` and the printout of his asks
at the door, and named the gap itself: binding stayed skippable. `station_marks.bind_to_request`'s docstring says the
tie and the counted bypass are the only ways through the door; the door never checked. This closes that.

Real pieces, not patched ones: a real request store and a real mark directory in a temporary home, and the real
`bind_to_request`. The only things replaced are the three OTHER marks (search, draft, walk), which this piece is not
about, and the ledger connection they would read.

It also pins a plumbing fault found while writing the red test: nothing called `station_marks.open_item`, so the bind
command the door prints refused every fresh item with "there is no open work item". Requiring a tie the door cannot
accept would have shut the door with the key on the wrong side.
"""

from __future__ import annotations

import sqlite3

import pytest
from click.testing import CliRunner

from divineos.cli import cli
from divineos.core import andrew_request_repeats as rr
from divineos.core import station_marks as sm
from divineos.core import work_item_doorman as doorman

TIE = "tied to one of his asks"
_HIS_WORDS = "please make the circle part of the structure so that it cannot be dropped"
_PLAIN = "He wants the circle built into the house so dropping it is not possible."
_HOW = "the piece called {item} changes the very thing this ask of his is about"


@pytest.fixture(autouse=True)
def isolated_home(monkeypatch, tmp_path):
    monkeypatch.setattr(sm, "divineos_home", lambda: tmp_path)
    monkeypatch.setattr(rr, "divineos_home", lambda: tmp_path)


@pytest.fixture()
def other_marks_present(monkeypatch):
    """The search, the draft and the walk are done: this piece is only about the tie."""
    monkeypatch.setattr(doorman, "_connect", lambda: sqlite3.connect(":memory:"))
    monkeypatch.setattr(doorman, "_prior_art_mark", lambda conn, since: True)
    monkeypatch.setattr(doorman, "_draft_mark", lambda since: True)
    monkeypatch.setattr(doorman, "_walk_mark", lambda conn, since: True)


def _tie(item: str, request_id: int) -> None:
    sm.bind_to_request(item, request_id, _HOW.format(item=item))


def test_the_tie_is_one_of_the_required_marks_and_is_spoken_plainly():
    assert TIE in doorman.REQUIRED_BEFORE_BUILD
    assert doorman._PLAIN.get(TIE), "a mark that refuses without saying what is missing"
    assert doorman._HOW.get(TIE), "a mark that refuses without saying what to do"
    assert "work-item bind" in doorman._HOW[TIE]


def test_work_with_every_other_mark_and_no_tie_is_held_while_an_ask_is_open(other_marks_present):
    rr.open_request(_HIS_WORDS, _PLAIN)
    sm.open_item("item-1")
    assert doorman.missing_marks("item-1", 0.0) == (TIE,)


def test_the_same_work_opens_once_it_is_tied(other_marks_present):
    rid = rr.open_request(_HIS_WORDS, _PLAIN)
    sm.open_item("item-1")
    _tie("item-1", rid)
    assert doorman.missing_marks("item-1", 0.0) == ()


def test_with_none_of_his_asks_open_there_is_nothing_to_tie_to(other_marks_present):
    sm.open_item("item-1")
    assert doorman.missing_marks("item-1", 0.0) == ()


def test_an_unreadable_store_of_his_asks_is_not_read_as_none_open(other_marks_present, monkeypatch):
    """Knuth: None is not zero. An unreadable answer is not a yes, so the door cannot tell and says so."""
    monkeypatch.setattr(rr, "owed", lambda: None)
    sm.open_item("item-1")
    assert doorman.missing_marks("item-1", 0.0) is None


def test_a_tie_file_that_cannot_be_read_is_not_a_tie_and_is_not_a_crash(other_marks_present):
    rr.open_request(_HIS_WORDS, _PLAIN)
    sm.open_item("item-1")
    (sm._item_dir("item-1") / "bound_request.json").write_text("{not json", encoding="utf-8")
    assert doorman.missing_marks("item-1", 0.0) is None


def test_a_tie_stays_a_tie_after_the_ask_it_was_made_to_is_closed(other_marks_present, monkeypatch):
    """The bind record is the fact. His later closing the row does not un-tie finished work."""
    rid = rr.open_request(_HIS_WORDS, _PLAIN)
    sm.open_item("item-1")
    _tie("item-1", rid)
    monkeypatch.setattr(rr, "owed", lambda: [])
    assert doorman.missing_marks("item-1", 0.0) == ()


def test_the_item_the_doorman_opens_can_be_tied_with_the_command_it_prints():
    """The plumbing fault: the door printed `work-item bind` and the command refused the item it had just opened."""
    rid = rr.open_request(_HIS_WORDS, _PLAIN)
    item = doorman.open_item(trigger="src/divineos/core/x.py")
    result = CliRunner().invoke(
        cli,
        ["work-item", "bind", item, "--request", str(rid), "--how", _HOW.format(item=item)],
    )
    assert result.exit_code == 0, result.output
    assert sm.bound_request_of(item) == rid
