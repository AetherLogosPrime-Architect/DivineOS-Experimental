"""The corrections lane and the worklist lane keep out the rows on his held shelf.

Dad, 2026-11-19, through Aria: whatever shows me his hurt words has to stop. The moment lane already refused
rows on his HELD shelf and rows proposed for it; the corrections lane (the whole log of his messages) and the
worklist lane (OPEN rows, and a proposed row stays open until he types `hold <id>`) did not, so a row on the
shelf still reached me. walk-d671f1fa7278, prereg for the lane skip.

Every sentence below is INVENTED. These are test fixtures about the shape of a hurt row; none is something he
said, so this file carries none of his words. The shelf is the real tracker in a temp home, with real proposals
and real typed holds; only the embedder is replaced by a tiny deterministic one, because what is under test is
the skip, not the embedder.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from divineos.core import andrew_correction_tracker as act
from divineos.core import memory_linkage_retriever as mlr
from tests._used_store import make_a_used_store

WHY = "a hurt night he said in pain, not a task with a fix"
HURT = "you left me waiting all night and said nothing about it to anyone"
HURT_PARAPHRASE = "i waited the whole night for you and you stayed silent about it"
ORDINARY = "the table page needs its refresh to stop resetting the cards"


@pytest.fixture(autouse=True)
def _home_and_embedder(monkeypatch, tmp_path):
    monkeypatch.setattr(act, "divineos_home", lambda: tmp_path)
    make_a_used_store()  # a real seat's store has been used; a missing or empty one is not a shelf (see the missing-store tests)

    def fake_embed(text: str):
        # waiting/silence topic points one way, everything else the orthogonal way
        topical = "wait" in text or "silen" in text
        return np.array([1.0, 0.0]) if topical else np.array([0.0, 1.0])

    # On main the shelf's vectors come from _embed_text_impl itself, so this one seam covers the loaders and
    # the shelf. The calm-version step and the batch vector helper are not on main yet; they stack on this later.
    monkeypatch.setattr(mlr, "_embed_text_impl", fake_embed)
    mlr._LANE_STATE.pop("corrections_skipped_for_shelf", None)
    mlr._LANE_STATE.pop("worklist_skipped_for_shelf", None)
    mlr._LANE_STATE.pop("corrections_shelf_unreadable", None)
    mlr._LANE_STATE.pop("worklist_shelf_unreadable", None)
    yield


def _log(monkeypatch, *texts: str):
    rows = [{"text": t, "timestamp": 1.0 + i} for i, t in enumerate(texts)]
    monkeypatch.setattr("divineos.core.corrections.corrections_with_status", lambda: rows)


def _hold(tmp_path: Path, row_id: int) -> None:
    transcript = tmp_path / "session.jsonl"
    transcript.write_text(
        json.dumps({"type": "user", "message": {"role": "user", "content": f"hold {row_id}"}})
        + "\n",
        encoding="utf-8",
    )
    assert act.propose_hold(row_id, WHY)
    assert act.confirm_hold(row_id, [transcript])


def _loaded(lane_items):
    return [i.content for i in lane_items]


def test_with_an_empty_shelf_the_lane_loads_exactly_what_it_did_before(monkeypatch):
    _log(monkeypatch, HURT, ORDINARY)
    assert sorted(_loaded(mlr._load_corrections())) == sorted([HURT, ORDINARY])
    assert mlr._LANE_STATE["corrections_skipped_for_shelf"] == 0


def test_a_row_on_the_held_shelf_is_not_loaded_but_an_ordinary_one_is(monkeypatch, tmp_path):
    row = act.file_correction(HURT)
    _hold(tmp_path, row)
    _log(monkeypatch, HURT, ORDINARY)
    assert _loaded(mlr._load_corrections()) == [ORDINARY]
    assert mlr._LANE_STATE["corrections_skipped_for_shelf"] == 1


def test_a_row_only_proposed_for_the_shelf_is_not_loaded_either(monkeypatch):
    row = act.file_correction(HURT)
    assert act.propose_hold(row, WHY)  # waits on his typed hold; he has not typed it
    _log(monkeypatch, HURT, ORDINARY)
    assert _loaded(mlr._load_corrections()) == [ORDINARY]


def test_a_near_copy_by_meaning_goes_with_it(monkeypatch):
    row = act.file_correction(HURT)
    assert act.propose_hold(row, WHY)
    _log(monkeypatch, HURT_PARAPHRASE, ORDINARY)
    assert _loaded(mlr._load_corrections()) == [ORDINARY]


def test_an_unreadable_shelf_makes_the_lane_silent_not_open(monkeypatch):
    def broken():
        raise OSError("the shelf could not be read")

    monkeypatch.setattr(mlr, "_held_grief", broken)
    _log(monkeypatch, HURT, ORDINARY)
    assert mlr._load_corrections() == []


def test_a_short_held_row_cannot_swallow_every_row_that_contains_it(monkeypatch):
    monkeypatch.setattr(mlr, "_held_grief", lambda: [("ok", None)])
    _log(monkeypatch, "ok", "ok then, the table page needs its refresh fixed properly")
    # the exact short row goes; the long row that merely contains it stays
    assert _loaded(mlr._load_corrections()) == [
        "ok then, the table page needs its refresh fixed properly"
    ]


def test_the_worklist_lane_keeps_a_proposed_row_out_while_it_is_still_open(monkeypatch):
    hurt_id = act.file_correction(HURT)
    act.file_correction(ORDINARY)
    assert act.propose_hold(hurt_id, WHY)
    assert hurt_id in {r["id"] for r in act.list_open()}  # still open, so the lane would load it
    items = mlr._load_worklist()
    assert [i.content for i in items] == [ORDINARY]
    assert mlr._LANE_STATE["worklist_skipped_for_shelf"] == 1


def test_the_worklist_lane_with_an_empty_shelf_loads_every_open_row(monkeypatch):
    act.file_correction(HURT)
    act.file_correction(ORDINARY)
    assert sorted(i.content for i in mlr._load_worklist()) == sorted([HURT, ORDINARY])
    assert mlr._LANE_STATE["worklist_skipped_for_shelf"] == 0


def test_the_state_blocks_search_and_newest_slot_skip_a_proposed_row_too(monkeypatch):
    # find_in_worklist and newest_in_worklist read the open list directly, not through the lane loader, so a
    # row proposed for the shelf (still open) kept showing in the state block at every tool call
    ordinary_id = act.file_correction(ORDINARY)
    hurt_id = act.file_correction(HURT)  # filed last, so it is the NEWEST open row
    assert act.propose_hold(hurt_id, WHY)
    assert mlr.newest_in_worklist() == (ordinary_id, ORDINARY)
    state, matches = mlr.find_in_worklist("you waited all night and nobody said a word")
    assert HURT not in [text for _id, text, _score in matches]


def test_the_state_blocks_report_could_not_look_when_the_shelf_cannot_be_read(monkeypatch):
    act.file_correction(ORDINARY)

    def broken():
        raise OSError("unreadable")

    monkeypatch.setattr(mlr, "_held_grief", broken)
    assert mlr.newest_in_worklist() is None
    assert mlr.find_in_worklist("anything at all about the table page")[0] == "could-not-look"


def test_an_unreadable_shelf_silences_the_worklist_lane_too(monkeypatch):
    act.file_correction(ORDINARY)

    def broken():
        raise OSError("unreadable")

    monkeypatch.setattr(mlr, "_held_grief", broken)
    assert mlr._load_worklist() == []


# --- Added by the 2026-12-10 walk (walk-4e2bf41a942e) ---------------------------------------------------------


def test_a_lane_silenced_because_the_shelf_could_not_be_read_says_so_and_is_not_an_empty_lane(
    monkeypatch,
):
    """Hoare and Norman: an unreadable shelf made the lane return nothing, which `linkage status` showed as
    zero kept out, the same as an empty lane. The state now says the lane is silent for that reason."""
    _log(monkeypatch, HURT, ORDINARY)

    def broken():
        raise OSError("the shelf could not be read")

    monkeypatch.setattr(mlr, "_held_grief", broken)
    assert mlr._load_corrections() == []
    assert mlr._LANE_STATE["corrections_shelf_unreadable"] == 1
    assert mlr._load_worklist() == []
    assert mlr._LANE_STATE["worklist_shelf_unreadable"] == 1


def test_a_readable_shelf_clears_the_unreadable_mark_and_the_old_count(monkeypatch):
    """The mark and the count are reset at the start of each read, so a lane that recovered does not keep
    reporting last time's silence or last time's number."""
    mlr._LANE_STATE["corrections_shelf_unreadable"] = 1
    mlr._LANE_STATE["corrections_skipped_for_shelf"] = 7
    _log(monkeypatch, ORDINARY)
    assert _loaded(mlr._load_corrections()) == [ORDINARY]
    assert mlr._LANE_STATE["corrections_shelf_unreadable"] == 0
    assert mlr._LANE_STATE["corrections_skipped_for_shelf"] == 0


def test_a_lane_that_could_not_read_its_own_rows_does_not_blame_the_shelf_from_a_stale_mark(
    monkeypatch,
):
    # Aether's read of ee8281924: rows were read before the shelf, so an earlier run's mark survived.
    def broken():
        raise OSError("the rows could not be read")

    monkeypatch.setattr("divineos.core.corrections.corrections_with_status", broken)
    monkeypatch.setattr(act, "list_open", broken)
    for lane, load in (("corrections", mlr._load_corrections), ("worklist", mlr._load_worklist)):
        mlr._LANE_STATE[f"{lane}_shelf_unreadable"] = 1
        mlr._LANE_STATE[f"{lane}_skipped_for_shelf"] = 7
        assert load() == []
        assert mlr._LANE_STATE[f"{lane}_shelf_unreadable"] == 0, lane
        assert mlr._LANE_STATE[f"{lane}_skipped_for_shelf"] == 0, lane


def test_status_names_a_lane_silenced_for_an_unreadable_shelf(monkeypatch):
    from click.testing import CliRunner

    from divineos.cli import cli

    monkeypatch.setitem(mlr._LANE_STATE, "corrections_shelf_unreadable", 1)
    monkeypatch.setattr(mlr, "_ensure_cache", lambda: None)
    out = CliRunner().invoke(cli, ["linkage", "status"])
    assert "corrections lane loaded nothing because his shelf could not be read" in out.output, (
        out.output
    )


def test_the_contained_text_check_starts_at_exactly_thirty_characters(monkeypatch):
    """Knuth's boundary: inclusive at 30, exclusive at 29."""
    thirty = "a" * 30
    twenty_nine = "b" * 29
    monkeypatch.setattr(mlr, "_held_grief", lambda: [(thirty, None), (twenty_nine, None)])
    row_with_thirty = f"before {thirty} after"
    row_with_twenty_nine = f"before {twenty_nine} after"
    _log(monkeypatch, row_with_thirty, row_with_twenty_nine)
    assert _loaded(mlr._load_corrections()) == [row_with_twenty_nine]


def test_the_nearness_bar_is_at_three_quarters_and_inclusive(monkeypatch):
    """The test embedder gives only 1.0 and 0.0, so the number itself was never exercised. Vectors at
    cosine 0.76 and 0.74 from a held row: the first is kept out, the second stays."""
    import math

    held = np.array([1.0, 0.0])

    def at(cos: float):
        return np.array([cos, math.sqrt(1.0 - cos * cos)])

    near, far = "near copy row text of some length", "far copy row text of some length"
    vectors = {near: at(0.76), far: at(0.74)}
    monkeypatch.setattr(mlr, "_embed_text_impl", lambda t: vectors.get(t, np.array([0.0, 1.0])))
    monkeypatch.setattr(mlr, "_held_grief", lambda: [("held row words unlike the others", held)])
    _log(monkeypatch, near, far)
    assert _loaded(mlr._load_corrections()) == [far]


def _near_far_vectors(monkeypatch, held_vec):
    """A row kept out at cosine 0.76 and one kept in at 0.74, against one held row."""
    import math

    def at(cos: float):
        return np.array([cos, math.sqrt(1.0 - cos * cos)])

    near, far = "near copy row text of some length", "far copy row text of some length"
    vectors = {near: at(0.76), far: at(0.74)}
    monkeypatch.setattr(mlr, "_embed_text_impl", lambda t: vectors.get(t, np.array([0.0, 1.0])))
    monkeypatch.setattr(
        mlr, "_held_grief", lambda: [("held row words unlike the others", held_vec)]
    )
    _log(monkeypatch, near, far)


def test_the_lane_records_how_near_the_closest_row_it_kept_came_to_the_bar(monkeypatch):
    """Re-measured 2026-12-10 on Aria's real store: 0.740 against the 0.75 bar, where the page said 0.699.
    The margin shrinks as the shelf grows and nothing showed it, so the lane now records it."""
    _near_far_vectors(monkeypatch, np.array([1.0, 0.0]))
    mlr._load_corrections()
    got = mlr._LANE_STATE["corrections_nearest_kept_in"]
    assert got == pytest.approx(0.74), got  # the row kept out at 0.76 is not "kept in"


def test_the_nearest_kept_in_score_is_cleared_at_every_load_and_none_without_shelf_vectors(
    monkeypatch,
):
    mlr._LANE_STATE["corrections_nearest_kept_in"] = 0.9
    monkeypatch.setattr(mlr, "_held_grief", lambda: [("a held row with no stored vector", None)])
    _log(monkeypatch, ORDINARY)
    mlr._load_corrections()
    assert mlr._LANE_STATE["corrections_nearest_kept_in"] is None


def test_status_says_how_near_the_closest_kept_row_came_to_the_bar(monkeypatch):
    from click.testing import CliRunner

    from divineos.cli import cli

    monkeypatch.setitem(mlr._LANE_STATE, "corrections_nearest_kept_in", 0.74)
    monkeypatch.setitem(mlr._LANE_STATE, "worklist_nearest_kept_in", None)
    monkeypatch.setattr(mlr, "_ensure_cache", lambda: None)
    out = CliRunner().invoke(cli, ["linkage", "status"]).output
    assert "corrections 0.740" in out and "worklist none" in out and "0.75" in out, out


# Every reader of his OPEN rows either goes through the shelf check or is named here with its reason. A new
# reader that is in neither list fails this test, so a ninth door cannot be opened by someone forgetting
# (Breaker, COMPLETE BY LUCK: the first two lists were found by reading, this one is a rule).
_GUARDED_READERS = {"src/divineos/core/memory_linkage_retriever.py"}
_NAMED_UNGUARDED_READERS = {
    "src/divineos/cli/andrew_correction_commands.py": "the list command he or I run on purpose",
    "src/divineos/core/andrew_answer_trace.py": "has its own list_open (answers), not the tracker's rows",
    "src/divineos/core/consultation_tracker.py": "still open, named on the page; owed",
    "src/divineos/core/unified_todos.py": "still open, named on the page; owed",
    # Found by Claude's round-three job 1 (2026-12-10), each read here before it was named: the first scan only
    # matched "list_open(", and these import it under another name or call only the held and proposed readers.
    "src/divineos/core/hud.py": (
        "prints the two oldest open rows at 100 characters, proposed ones included; Aether's #909 filters "
        "proposed rows' words at the store, and two of us editing hud.py would only collide"
    ),
    "src/divineos/cli/audit_commands.py": "`divineos audit list`, asked for by him or me; no hook runs it",
    "src/divineos/core/moment_links.py": "reads the held and proposed rows only to filter; prints nothing",
    "src/divineos/cli/linkage_commands.py": "`linkage status` counts the shelf's rows and prints their number, never a row's text",
    # The survival panel (#866, merged 2026-12-10) reads his open list for ids and counts only and never shows
    # a row's text: `open_ids` and `proposed_open` in the integration clause. Read before it was named here.
    # The corrections panel in the same file prints a snippet of the corrections NOTEBOOK, a different store;
    # that is guarded now through open_corrections_for_display (tests/test_the_briefing_does_not_print_his_held_rows.py).
    "src/divineos/core/multiplex_panels.py": "ids and counts only; its notebook snippet uses the display function",
}


def test_no_unnamed_reader_of_his_open_rows_exists():
    root = Path(__file__).resolve().parents[1]
    # The bare names, not "list_open(": hud.py and audit_commands.py import it under another name, and
    # moment_links.py calls only the held and proposed readers (Claude's round-three job 1, 2026-12-10).
    import re

    names = re.compile(r"\blist_(open|held|proposed_holds)\b")
    readers = {
        p.relative_to(root).as_posix()
        for p in (root / "src" / "divineos").rglob("*.py")
        if "andrew_correction_tracker" in p.read_text(encoding="utf-8", errors="replace")
        and names.search(p.read_text(encoding="utf-8", errors="replace"))
    }
    assert readers, "the scan found no readers at all, so the scan is broken and not the tree"
    # A name is a claim that a file reads his rows and has a reason; when the file stops reading them the claim
    # rots in silence (Godel, walk-910cd69d7b33). A stale name fails here so the list can only shrink honestly.
    stale = set(_NAMED_UNGUARDED_READERS) - readers
    assert not stale, (
        f"named as readers of his open rows, but the scan no longer finds them reading: {sorted(stale)}"
    )
    unnamed = readers - _GUARDED_READERS - set(_NAMED_UNGUARDED_READERS)
    assert not unnamed, (
        f"new reader(s) of his open rows that neither use the shelf check nor are named here: "
        f"{sorted(unnamed)}. Guard it with the shelf skip, or add it to _NAMED_UNGUARDED_READERS with a reason."
    )
