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
