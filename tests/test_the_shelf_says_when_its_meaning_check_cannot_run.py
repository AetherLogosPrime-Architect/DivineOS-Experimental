"""The shelf says out loud when its meaning check could not run.

Aletheia, 2026-11-30 and again 2026-12-10, before #889 runs live: the shelf skip has two checks, same words and
near by meaning. When the meaning check cannot run (a row with no embedding, or a shelf row with no stored vector)
the skip quietly passes the row on, so a lane that looks careful is only half checking and nothing says so. This
file pins the mark, who it is not for, and the two places it is said: `linkage status` and the note that
`compose_block` puts in front of me every prompt (Aether's #495: the only reader of the lane marks was a command
that has to be run).

Every sentence below is INVENTED.
"""

from __future__ import annotations

import numpy as np
import pytest
from click.testing import CliRunner

from divineos.cli import cli
from divineos.core import memory_linkage as ml
from divineos.core import memory_linkage_retriever as mlr

ORDINARY = "the table page needs its refresh to stop resetting the cards"
KEY = "corrections_meaning_check_could_not_run"
VEC = np.array([0.0, 1.0])


@pytest.fixture(autouse=True)
def _clean_marks():
    for lane in ("corrections", "worklist", "newest", "search"):
        mlr._clear_shelf_marks(lane)
        mlr._LANE_STATE.pop(f"{lane}_meaning_check_could_not_run", None)
    yield


def _shelf(monkeypatch, *vectors):
    monkeypatch.setattr(
        mlr, "_held_grief", lambda: [(f"held row number {i}", v) for i, v in enumerate(vectors)]
    )


def test_a_row_with_no_embedding_is_counted_as_not_checked_by_meaning(monkeypatch):
    _shelf(monkeypatch, VEC)
    skip = mlr._shelf_skipper("corrections")
    assert skip(ORDINARY, ORDINARY, None) is False
    assert mlr._LANE_STATE[KEY] == 1


def test_a_shelf_row_with_no_stored_vector_counts_too(monkeypatch):
    _shelf(monkeypatch, None)
    skip = mlr._shelf_skipper("corrections")
    assert skip(ORDINARY, ORDINARY, VEC) is False
    assert mlr._LANE_STATE[KEY] == 1


def test_a_row_is_counted_once_however_many_shelf_rows_could_not_be_compared(monkeypatch):
    _shelf(monkeypatch, None, None, None)
    skip = mlr._shelf_skipper("corrections")
    skip(ORDINARY, ORDINARY, VEC)
    assert mlr._LANE_STATE[KEY] == 1


def test_when_both_sides_have_vectors_nothing_is_counted(monkeypatch):
    _shelf(monkeypatch, np.array([1.0, 0.0]))
    skip = mlr._shelf_skipper("corrections")
    assert skip(ORDINARY, ORDINARY, VEC) is False
    assert mlr._LANE_STATE[KEY] == 0


def test_an_empty_shelf_owes_no_meaning_check(monkeypatch):
    _shelf(monkeypatch)
    skip = mlr._shelf_skipper("corrections")
    skip(ORDINARY, ORDINARY, None)
    assert mlr._LANE_STATE[KEY] == 0


def test_a_row_skipped_for_the_same_words_is_not_also_counted_as_unchecked(monkeypatch):
    monkeypatch.setattr(mlr, "_held_grief", lambda: [(ORDINARY, None)])
    skip = mlr._shelf_skipper("corrections")
    assert skip(ORDINARY, ORDINARY, None) is True
    assert mlr._LANE_STATE[KEY] == 0


def test_the_readers_built_to_match_by_words_only_do_not_cry_wolf(monkeypatch):
    # _without_his_shelf serves the newest-row slot and the search: those rows ARE the tracker's rows and are
    # compared by same text on purpose, so no vector is expected and "could not run" would be false.
    _shelf(monkeypatch, VEC)
    rows = [{"text": ORDINARY}]
    assert mlr._without_his_shelf(rows, "newest") == rows
    assert mlr._LANE_STATE.get("newest_meaning_check_could_not_run", 0) == 0


def test_the_next_load_does_not_keep_last_times_count(monkeypatch):
    _shelf(monkeypatch, VEC)
    mlr._shelf_skipper("corrections")(ORDINARY, ORDINARY, None)
    assert mlr._LANE_STATE[KEY] == 1
    mlr._shelf_skipper("corrections")  # a fresh load clears before it reads
    assert mlr._LANE_STATE[KEY] == 0


def test_linkage_status_says_so(monkeypatch):
    monkeypatch.setitem(mlr._LANE_STATE, KEY, 4)
    monkeypatch.setitem(mlr._LANE_STATE, "worklist_meaning_check_could_not_run", 0)
    monkeypatch.setattr(mlr, "_ensure_cache", lambda: None)
    out = CliRunner().invoke(cli, ["linkage", "status"]).output
    assert "MEANING CHECK COULD NOT RUN" in out and "corrections lane" in out and "4" in out


def _compose(monkeypatch, state):
    monkeypatch.setattr(ml, "retrieve_for_context", lambda prompt, context=None: [])
    monkeypatch.setattr(mlr, "lane_state", lambda: state)
    monkeypatch.setattr("divineos.core.memory_linkage_retriever_v2.install", lambda: None)
    return ml.compose_block("anything at all here", None).text


def test_the_block_i_see_every_prompt_says_the_meaning_check_could_not_run(monkeypatch):
    text = _compose(monkeypatch, {KEY: 3})
    assert "meaning check could not run" in text and "3" in text and "corrections" in text


def test_the_block_says_when_the_shelf_could_not_be_read_so_the_lane_loaded_nothing(monkeypatch):
    text = _compose(monkeypatch, {"worklist_shelf_unreadable": 1})
    assert "worklist" in text and "shelf could not be read" in text


def test_the_block_names_the_remedy_when_shelf_rows_have_no_stored_vector(monkeypatch):
    # An alarm with nothing to do about it becomes noise I stop reading (Watts, walk-910cd69d7b33).
    text = _compose(monkeypatch, {KEY: 3, "held_unvectored": 2})
    assert "divineos linkage warm" in text


def test_the_block_does_not_invent_a_remedy_when_every_shelf_row_has_its_vector(monkeypatch):
    text = _compose(monkeypatch, {KEY: 3, "held_unvectored": 0})
    assert "meaning check could not run" in text and "linkage warm" not in text


def test_linkage_status_shows_the_shelf_it_read_and_how_many_notebook_rows_it_kept_off(
    monkeypatch, tmp_path
):
    # Schneier and Pearl, walk-910cd69d7b33: a lane that read an EMPTY twin store would print "0 kept out" and
    # look careful. The size and the place of the shelf are printed so 0 where 11 are expected is visible.
    import json

    from divineos.core import andrew_correction_tracker as act
    from divineos.core import corrections as corr

    monkeypatch.setattr(act, "divineos_home", lambda: tmp_path)
    transcript = tmp_path / "s.jsonl"
    row = act.file_correction("an invented hurt row about waiting all night for no one")
    transcript.write_text(
        json.dumps({"type": "user", "message": {"role": "user", "content": f"hold {row}"}}) + "\n",
        encoding="utf-8",
    )
    assert act.propose_hold(row, "a hurt night, not a task") and act.confirm_hold(row, [transcript])
    notebook = [
        {"text": "an invented hurt row about waiting all night for no one", "timestamp": 1.0},
        {"text": "an ordinary invented line about the table page", "timestamp": 2.0},
    ]
    monkeypatch.setattr(
        corr,
        "corrections_with_status",
        lambda: [{**c, "status": "OPEN", "age_days": 1} for c in notebook],
    )
    monkeypatch.setattr(mlr, "_ensure_cache", lambda: None)
    out = CliRunner().invoke(cli, ["linkage", "status"]).output
    assert "his shelf: 1 held, 0 proposed" in out
    assert str(tmp_path) in out
    assert "notebook rows kept off for it: 1 of 2 open" in out


def test_the_block_stays_quiet_when_nothing_is_wrong(monkeypatch):
    text = _compose(monkeypatch, {KEY: 0, "worklist_meaning_check_could_not_run": 0})
    assert "meaning check" not in text and "shelf could not be read" not in text
