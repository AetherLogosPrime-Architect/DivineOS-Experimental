"""There is a command that prints his open asks whole, oldest first, with how long each has waited.

2026-12-09, Dad 7:56 AM: "noone has ever once asked.. are there any of dads asked still not done? never".
No command in the house printed his open request rows: the only readers were the prompt surface (which collapses a
repeat by design) and a script written by hand. A seat that is told to take his open asks first (the night notes
say so on the 11-23 schedule work, which is NOT on main yet and is not part of this change) has nowhere to read
them. `divineos his owed` is that place. The count and the age are read live from the store each time and never
typed into a note (walk-cced8dbc830e, Hinton).

NOT CLAIMED: a command cannot make a seat do the work (Penrose, same walk). It gives the question a place to be
answered from. The night notes naming it travel with the schedule rewrite, so that half waits on that merge.
"""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from divineos.cli import cli
from divineos.core import andrew_request_repeats as rr

WORDS = "please make the circle part of the structure so that it cannot be dropped"
PLAIN = "He wants the circle built into the house so dropping it is not possible."


@pytest.fixture(autouse=True)
def isolated_home(monkeypatch, tmp_path):
    monkeypatch.setattr(rr, "divineos_home", lambda: tmp_path)


def test_the_command_prints_his_open_asks_whole_with_their_age():
    rr.open_request(WORDS, PLAIN)
    result = CliRunner().invoke(cli, ["his", "owed"])
    assert result.exit_code == 0, result.output
    assert PLAIN in result.output and "STILL OWED" in result.output


def test_with_nothing_owed_the_command_says_so_plainly():
    result = CliRunner().invoke(cli, ["his", "owed"])
    assert result.exit_code == 0, result.output
    assert "nothing" in result.output.lower()


def test_an_unreadable_store_is_said_not_read_as_nothing_owed(monkeypatch):
    monkeypatch.setattr(rr, "owed", lambda: None)
    result = CliRunner().invoke(cli, ["his", "owed"])
    assert "could not be read" in result.output


def test_a_row_he_has_closed_is_not_listed():
    rid = rr.open_request(WORDS, PLAIN)
    rr.mark_landed(rid, "that actually landed, i can see the difference now")
    result = CliRunner().invoke(cli, ["his", "owed"])
    assert PLAIN not in result.output


def test_a_huge_row_cannot_flood_the_screen():
    rr.open_request("x" * 6000 + "\nsecond line", PLAIN)
    result = CliRunner().invoke(cli, ["his", "owed"])
    assert result.exit_code == 0 and len(result.output) < 3000


def test_looking_changes_nothing():
    """Dijkstra, walk-f5e595249763: reading his asks is not sorting, tying or closing them."""
    rr.open_request(WORDS, PLAIN)
    before = [(o.request_id, o.times_asked) for o in rr.owed()]
    CliRunner().invoke(cli, ["his", "owed"])
    CliRunner().invoke(cli, ["his", "owed"])
    assert [(o.request_id, o.times_asked) for o in rr.owed()] == before
