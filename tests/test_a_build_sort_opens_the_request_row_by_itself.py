"""Sorting a message of his as a build opens the row that holds it, in his words, with nothing left to remember.

2026-12-08, Dad's eight hours: his ask for one thing, the circle, got patches and promises for seven months
while our own builds got the whole flow. Reading the house for why: `open_request` (the row that holds "he asked
for this") has no caller in src/, so it is opened by hand if at all, and a step that depends on me choosing to do
it is the step the cheap road runs through. The 11-16 draft (his_asks_stay_open_until_wired_and_live) named the
rows and never built the opening.

These tests pin the first piece: a sort of `build` opens exactly one OPEN row whose verbatim is his text, untouched,
and links it to the message. `standing` and `not_an_ask` open none. Sorting the same message again (a supersede)
opens no second row. The reminder that rides the turn (`andrew_request_repeats.owed`) is unchanged and is what the
tests read, so the row is shown by the thing that already shows rows.

NOT CLAIMED: this does not make the sort happen (the sort has been off since 2026-10-04; that is Aether's half), and
it does not decide whether a message is a build. It only makes a build sort carry its row.
"""

from __future__ import annotations

import pytest

from divineos.core import andrew_request_repeats as repeats
from divineos.core import his_asks as ha

HIS_WORDS = "please make the circle part of the structure so that it cannot be dropped"
PLAIN = "He wants the circle to be built into the house itself, not checked after the fact."


@pytest.fixture(autouse=True)
def stores(monkeypatch, tmp_path):
    monkeypatch.setenv("DIVINEOS_HIS_ASKS_DB", str(tmp_path / "shared" / "his" / "asks.db"))
    monkeypatch.setenv("DIVINEOS_HOME", str(tmp_path / "home"))


def _kept(candidate="c1", text=HIS_WORDS, uuid="u1"):
    ha.file_candidate(candidate, "p1", text, "2026-12-08T22:00:00Z", "aria")
    assert ha.confirm(candidate, uuid, "human", text) == ha.FILED
    return uuid


def test_sorting_a_message_as_a_build_opens_one_row_in_his_words():
    uuid = _kept()
    ha.sort(uuid, ha.BUILD, PLAIN, "aria", addressed_to="aria")
    rows = repeats.owed()
    assert rows is not None and len(rows) == 1
    assert rows[0].verbatim == HIS_WORDS, "his words go in untouched"


def test_the_row_is_linked_to_the_message_it_came_from():
    uuid = _kept()
    ha.sort(uuid, ha.BUILD, PLAIN, "aria", addressed_to="aria")
    row = repeats.owed()[0]
    conn = ha._conn()
    try:
        linked = conn.execute("SELECT request_id FROM links WHERE uuid = ?", (uuid,)).fetchall()
    finally:
        conn.close()
    assert [r[0] for r in linked] == [row.request_id]


def test_sorting_the_same_message_again_does_not_open_a_second_row():
    uuid = _kept()
    first = ha.sort(uuid, ha.BUILD, PLAIN, "aria", addressed_to="aria")
    ha.sort(
        uuid,
        ha.BUILD,
        PLAIN + " (re-sorted to name the file)",
        "aria",
        addressed_to="aria",
        supersedes=first,
    )
    assert len(repeats.owed()) == 1


def test_the_real_sort_command_opens_the_row_too():
    """Walk finding (Breaker): a test of the function alone could pass while the real door stays unconnected."""
    from click.testing import CliRunner

    from divineos.cli import cli

    uuid = _kept()
    result = CliRunner().invoke(
        cli,
        ["his", "sort", uuid, "--kind", "build", "--to", "aria", "--reason", PLAIN],
    )
    assert result.exit_code == 0, result.output
    rows = repeats.owed()
    assert rows is not None and [r.verbatim for r in rows] == [HIS_WORDS]


def test_a_short_message_the_row_refuses_is_recorded_not_swallowed():
    """His words under ten characters are refused by the row; the sort still stands and the miss is written down."""
    ha.file_candidate("c2", "p2", "go ahead", "2026-12-08T22:00:00Z", "aria")
    assert ha.confirm("c2", "u2", "human", "go ahead") == ha.FILED
    ha.sort(
        "u2",
        ha.BUILD,
        "Short go-ahead that points at the thing we were just building.",
        "aria",
        addressed_to="aria",
    )
    conn = ha._conn()
    try:
        missed = conn.execute("SELECT ref FROM could_not_file").fetchall()
    finally:
        conn.close()
    assert missed and "u2" in missed[0][0]


@pytest.mark.parametrize("kind", [ha.STANDING, ha.NOT_AN_ASK])
def test_a_standing_note_or_a_not_an_ask_opens_no_row(kind):
    uuid = _kept()
    ha.sort(
        uuid,
        kind,
        "this is not something to build, it is how he wants to be spoken to",
        "aria",
        addressed_to="aria",
        preceded_by="a status report I had just sent him",
        integrated_at=__file__ if kind == ha.STANDING else None,
        holds_line="# only test_a_build_sort_opens_the_request_row_by_itself.py holds this fixture line, so it names this file and no other"
        if kind == ha.STANDING
        else None,
    )
    assert repeats.owed() == []


# only test_a_build_sort_opens_the_request_row_by_itself.py holds this fixture line, so it names this file and no other
