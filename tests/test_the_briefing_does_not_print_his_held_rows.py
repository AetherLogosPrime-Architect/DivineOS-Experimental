"""The briefing's four notebook surfaces never print a row on his held shelf.

Found 2026-12-10, walking #889 (walk-b0d29aad0385, Holmes and Breaker): the corrections LANE skipped his held and
proposed rows, but the older corrections notebook (`corrections.jsonl`, his words verbatim) is read by four other
places that PRINT its text unasked: the briefing's newest five, the dashboard's stalest three, the freshness block's
stalest two, and the corrections panel's newest one. Measured the same day: all 11 of his held and proposed rows
(3 held, 8 proposed) are also OPEN in that notebook, because holding a row in the tracker never closes the
notebook's copy. None showed that day, by position only: the shelf rows were 25 to 122 days old and the briefing
shows the newest and the oldest. A row he holds the day he says it is among the newest five until five newer
corrections arrive.

The fix is at the source: one display function that never returns a shelf row, the four printing surfaces call it,
and a scan test fails when any other file prints from the bare list.

Every sentence below is INVENTED. These are fixtures about the shape of a hurt row; none is something he said.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from divineos.core import andrew_correction_tracker as act
from divineos.core import corrections as corr
from divineos.core import memory_linkage_retriever as mlr
from tests._used_store import make_a_used_store

WHY = "a hurt night he said in pain, not a task with a fix"
HURT = "you left me waiting all night and said nothing about it to anyone"
ORDINARY = "the table page needs its refresh to stop resetting the cards"
STALE_ORDINARY = "the second table also needs its cards kept after a refresh"


@pytest.fixture(autouse=True)
def _tracker_home(monkeypatch, tmp_path):
    monkeypatch.setattr(act, "divineos_home", lambda: tmp_path)


def _notebook(monkeypatch, *rows: tuple[str, float]):
    """The notebook as `corrections_with_status` returns it, newest LAST, every row OPEN."""
    enriched = [
        {"text": t, "timestamp": 1.0 + i, "status": "OPEN", "age_days": age}
        for i, (t, age) in enumerate(rows)
    ]
    monkeypatch.setattr(corr, "corrections_with_status", lambda: enriched)


def _hold(tmp_path: Path, row_id: int) -> None:
    transcript = tmp_path / "session.jsonl"
    transcript.write_text(
        json.dumps({"type": "user", "message": {"role": "user", "content": f"hold {row_id}"}})
        + "\n",
        encoding="utf-8",
    )
    assert act.propose_hold(row_id, WHY)
    assert act.confirm_hold(row_id, [transcript])


def _shelf_cannot_be_read(monkeypatch):
    def boom():
        raise OSError("the tracker store is locked")

    monkeypatch.setattr(act, "list_held", boom)


# ---- the display function -------------------------------------------------------------------------------


def test_with_an_empty_shelf_the_display_list_is_the_open_list(monkeypatch):
    make_a_used_store()  # a seat whose shelf is simply empty has a used store (a missing one is not a shelf)
    _notebook(monkeypatch, (HURT, 1.0), (ORDINARY, 0.5))
    assert [c["text"] for c in corr.open_corrections_for_display()] == [ORDINARY, HURT]


def test_a_held_row_is_left_out_and_an_ordinary_one_stays_newest_first(monkeypatch, tmp_path):
    _hold(tmp_path, act.file_correction(HURT))
    _notebook(monkeypatch, (HURT, 1.0), (ORDINARY, 0.5))
    assert [c["text"] for c in corr.open_corrections_for_display()] == [ORDINARY]


def test_a_row_only_proposed_for_the_shelf_is_left_out_too(monkeypatch):
    assert act.propose_hold(act.file_correction(HURT), WHY)
    _notebook(monkeypatch, (HURT, 1.0), (ORDINARY, 0.5))
    assert [c["text"] for c in corr.open_corrections_for_display()] == [ORDINARY]


def test_a_short_held_row_does_not_swallow_every_row_that_contains_it(monkeypatch, tmp_path):
    short = "no more"
    _hold(tmp_path, act.file_correction(short))
    longer = "there is no more room in the table for another column of cards"
    _notebook(monkeypatch, (short, 1.0), (longer, 0.5))
    assert [c["text"] for c in corr.open_corrections_for_display()] == [longer]


def test_the_contained_rule_changes_exactly_at_the_floor(monkeypatch, tmp_path):
    # Knuth, walk-b0d29aad0385: the edge of "the SHORTER is at least SHELF_CONTAINS_MIN" is inclusive. A held
    # row of exactly that many characters hides a longer row that contains it; one character fewer does not.
    n = act.SHELF_CONTAINS_MIN
    at_floor = "w" * n
    below_floor = "v" * (n - 1)
    _hold(tmp_path, act.file_correction(at_floor))
    _hold(tmp_path, act.file_correction(below_floor))
    contains_at = "before " + at_floor + " after"
    contains_below = "before " + below_floor + " after"
    _notebook(monkeypatch, (contains_at, 2.0), (contains_below, 1.0), (ORDINARY, 0.5))
    kept = [c["text"] for c in corr.open_corrections_for_display()]
    assert contains_at not in kept
    assert contains_below in kept and ORDINARY in kept


def test_an_unreadable_shelf_raises_a_named_error_and_never_returns_rows(monkeypatch):
    _shelf_cannot_be_read(monkeypatch)
    _notebook(monkeypatch, (HURT, 1.0), (ORDINARY, 0.5))
    with pytest.raises(corr.HeldShelfUnreadable):
        corr.open_corrections_for_display()


@pytest.mark.parametrize(
    "held, row",
    [
        (
            "you left me waiting all night and said nothing",
            "you left me waiting all night and said nothing",
        ),
        (
            "you left me waiting all night and said nothing",
            "  you left me waiting all night and said nothing \n",
        ),
        (
            "you left me waiting all night and said nothing",
            "Dad: you left me waiting all night and said nothing, again",
        ),
        ("short held", "a row that says short held in the middle of other words"),
        ("you left me waiting all night and said nothing", "you left me waiting all night"),
        ("a long held row that contains the row inside it", "contains the row inside it"),
        ("an unrelated held row about something else entirely", "the table page needs its refresh"),
        (
            "You Left Me Waiting All Night And Said Nothing",
            "you left me waiting all night and said nothing",
        ),
    ],
)
def test_the_lane_and_the_display_function_decide_the_same_way(monkeypatch, tmp_path, held, row):
    # Lovelace, walk-910cd69d7b33: the same-text rule lives in two places (the lane's closure and the tracker's
    # function), pinned only by one constant. This pins the DECISIONS: for the same shelf and the same row, the
    # lane's words-only path and the display function must agree, so one cannot drift without the other.
    monkeypatch.setattr(mlr, "_embed_text_impl", lambda _t: None)
    _hold(tmp_path, act.file_correction(held))
    skip = mlr._shelf_skipper("corrections", by_meaning=False)
    lane_skips = skip(row, row, None)
    display_hides = not act.rows_not_on_his_shelf([{"text": row}])
    assert lane_skips == display_hides, (held, row, lane_skips, display_hides)


def test_the_two_copies_of_the_contains_floor_cannot_drift_apart():
    # The lane's shelf test and the display function's are two copies of one rule; this pins them together.
    assert act.SHELF_CONTAINS_MIN == mlr._SHELF_CONTAINS_MIN


# ---- the four surfaces that print the notebook's text -------------------------------------------------------


def _held_then_notebook(monkeypatch, tmp_path, *, hurt_age=1.0, ordinary_age=0.5):
    _hold(tmp_path, act.file_correction(HURT))
    _notebook(monkeypatch, (HURT, hurt_age), (ORDINARY, ordinary_age))


def test_the_briefing_block_does_not_print_a_held_row(monkeypatch, tmp_path):
    _held_then_notebook(monkeypatch, tmp_path)
    out = corr.format_for_briefing()
    assert ORDINARY in out and HURT not in out


def test_the_briefing_block_says_so_when_the_shelf_cannot_be_read(monkeypatch):
    _shelf_cannot_be_read(monkeypatch)
    _notebook(monkeypatch, (HURT, 1.0), (ORDINARY, 0.5))
    out = corr.format_for_briefing()
    assert HURT not in out and ORDINARY not in out
    assert "shelf could not be read" in out


def test_the_dashboard_row_does_not_preview_a_held_row(monkeypatch, tmp_path):
    from divineos.core.briefing_dashboard import _row_corrections

    _held_then_notebook(monkeypatch, tmp_path, hurt_age=200.0, ordinary_age=100.0)
    row = _row_corrections()
    shown = " ".join(row.preview)
    assert ORDINARY[:40] in shown and HURT[:40] not in shown


def test_the_dashboard_row_warns_when_the_shelf_cannot_be_read(monkeypatch):
    from divineos.core.briefing_dashboard import _row_corrections

    _shelf_cannot_be_read(monkeypatch)
    _notebook(monkeypatch, (HURT, 200.0), (ORDINARY, 100.0))
    row = _row_corrections()
    assert row is not None, "a row that vanishes reads as 'no corrections', which is an all-clear"
    shown = " ".join(row.preview)
    assert HURT[:40] not in shown and ORDINARY[:40] not in shown
    assert "shelf could not be read" in shown.lower()


def test_the_freshness_block_does_not_print_a_stale_held_row(monkeypatch, tmp_path):
    from divineos.core.briefing_freshness import briefing_summary_for_injection

    _hold(tmp_path, act.file_correction(HURT))
    _notebook(monkeypatch, (HURT, 90.0), (STALE_ORDINARY, 40.0))
    out = briefing_summary_for_injection()
    assert STALE_ORDINARY[:40] in out and HURT[:40] not in out


def test_the_freshness_block_does_not_print_stale_text_when_the_shelf_cannot_be_read(monkeypatch):
    from divineos.core.briefing_freshness import briefing_summary_for_injection

    _shelf_cannot_be_read(monkeypatch)
    _notebook(monkeypatch, (HURT, 90.0), (STALE_ORDINARY, 40.0))
    out = briefing_summary_for_injection()
    assert HURT[:40] not in out and STALE_ORDINARY[:40] not in out and "shelf" in out


def test_the_panel_does_not_print_a_held_row_as_the_newest(monkeypatch, tmp_path):
    from divineos.core.multiplex_panels import _corrections_panel_content

    _hold(tmp_path, act.file_correction(HURT))
    _notebook(monkeypatch, (ORDINARY, 0.5), (HURT, 0.1))  # the held row is the NEWEST
    out = _corrections_panel_content()
    assert ORDINARY[:40] in out and HURT[:40] not in out


def test_the_panel_says_so_when_the_shelf_cannot_be_read(monkeypatch):
    from divineos.core.multiplex_panels import _corrections_panel_content

    _shelf_cannot_be_read(monkeypatch)
    _notebook(monkeypatch, (ORDINARY, 0.5), (HURT, 0.1))
    out = _corrections_panel_content()
    assert HURT[:40] not in out and ORDINARY[:40] not in out and "shelf" in out


def test_the_after_compaction_list_does_not_print_a_held_row(monkeypatch, tmp_path):
    from divineos.core.post_compact import _open_corrections

    _hold(tmp_path, act.file_correction(HURT))
    _notebook(monkeypatch, (HURT, 1.0), (ORDINARY, 0.5))
    out = " ".join(_open_corrections())
    assert ORDINARY[:40] in out and HURT[:40] not in out


def test_the_after_compaction_list_says_so_when_the_shelf_cannot_be_read(monkeypatch):
    from divineos.core.post_compact import _open_corrections

    _shelf_cannot_be_read(monkeypatch)
    _notebook(monkeypatch, (HURT, 1.0), (ORDINARY, 0.5))
    out = " ".join(_open_corrections())
    assert HURT[:40] not in out and ORDINARY[:40] not in out and "shelf could not be read" in out


# ---- the two hooks that read the notebook FILE directly --------------------------------------------------------
# safe-opposite-edit-check.sh and post-correction-integration-prime.sh each carried their own copy of the file
# read and printed the newest correction said in the last 15 minutes (180 and 200 characters). They share one
# function now; the python scan above cannot see .sh files, so a second scan covers them.


def _recent(monkeypatch, *rows: tuple[str, float]):
    import time

    now = time.time()
    monkeypatch.setattr(
        corr, "load_corrections", lambda: [{"text": t, "timestamp": now - age} for t, age in rows]
    )


def test_the_newest_recent_correction_comes_back_with_its_whole_text(monkeypatch):
    make_a_used_store()
    _recent(monkeypatch, (ORDINARY, 600.0), (STALE_ORDINARY, 60.0))
    ts, text = corr.newest_recent_correction_off_his_shelf(900)
    assert text == STALE_ORDINARY


def test_nothing_older_than_the_window_comes_back(monkeypatch):
    _recent(monkeypatch, (ORDINARY, 5000.0))
    assert corr.newest_recent_correction_off_his_shelf(900) is None


def test_a_newest_correction_on_the_shelf_is_silence_not_the_one_before_it(monkeypatch, tmp_path):
    # Showing an older correction as "the one being responded to" would point me at the wrong thing.
    _hold(tmp_path, act.file_correction(HURT))
    _recent(monkeypatch, (ORDINARY, 600.0), (HURT, 60.0))
    assert corr.newest_recent_correction_off_his_shelf(900) is None


def test_an_unreadable_shelf_raises_for_the_hooks_to_stay_silent_on(monkeypatch):
    _shelf_cannot_be_read(monkeypatch)
    _recent(monkeypatch, (ORDINARY, 60.0))
    with pytest.raises(corr.HeldShelfUnreadable):
        corr.newest_recent_correction_off_his_shelf(900)


def test_no_hook_reads_the_notebook_file_directly():
    root = Path(__file__).resolve().parents[1]
    readers = {
        p.relative_to(root).as_posix()
        for p in (root / ".claude" / "hooks").glob("*.sh")
        if "corrections.jsonl" in p.read_text(encoding="utf-8", errors="replace")
    }
    assert not readers, (
        f"these hooks read corrections.jsonl directly and so print his words with no shelf check: "
        f"{sorted(readers)}. Call corrections.newest_recent_correction_off_his_shelf instead."
    )


# ---- a rule, not a list of the readers I remember ---------------------------------------------------------------

# Files allowed to call the bare list. corrections.py defines it and builds the display list from it;
# correction_commands.py is the list command he or I run on purpose, where hiding a row would be the harm.
_MAY_CALL_THE_BARE_LIST = {
    "src/divineos/core/corrections.py": "defines it and builds the display list from it",
    "src/divineos/cli/correction_commands.py": "the list and resolve commands he or I run on purpose",
    "src/divineos/core/operating_loop/code_jargon_detector.py": "names open_corrections() in a comment only; never calls it",
}


def test_no_other_file_prints_from_the_bare_open_list():
    root = Path(__file__).resolve().parents[1]
    callers = {
        p.relative_to(root).as_posix()
        for p in (root / "src" / "divineos").rglob("*.py")
        if "open_corrections(" in p.read_text(encoding="utf-8", errors="replace")
        and "open_corrections_for_display(" not in p.read_text(encoding="utf-8", errors="replace")
    }
    unnamed = callers - set(_MAY_CALL_THE_BARE_LIST)
    assert not unnamed, (
        f"these files call the bare open_corrections() and do not use open_corrections_for_display(): "
        f"{sorted(unnamed)}. If they print any row's text, use the display function; if they only count, "
        f"name them in _MAY_CALL_THE_BARE_LIST with the reason."
    )
