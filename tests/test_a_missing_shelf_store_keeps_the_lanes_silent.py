"""A shelf whose store is missing is not a clear shelf: the lanes that read it stay silent.

Aether's cold read of #889 (2026-11-30): with the home pointed at a brand-new empty folder, `_held_grief()`
returned no rows and did not raise, so the two lanes loaded EVERYTHING. The docstring promised that an
unreadable shelf raises; a store that was never there did not. Worse, reading the shelf from a missing
store CREATED an empty one, so the first read made the second read look clean.

Every sentence below is INVENTED; none is something he said. The shelf is the real tracker in a temp home.
"""

from __future__ import annotations

import numpy as np
import pytest

from divineos.core import andrew_correction_tracker as act
from divineos.core import memory_linkage_retriever as mlr

ORDINARY = "the table page needs its refresh to stop resetting the cards"
HURT = "you left me waiting all night and said nothing about it to anyone"
WHY = "a hurt night he said in pain, not a task with a fix"


@pytest.fixture(autouse=True)
def _empty_home_and_embedder(monkeypatch, tmp_path):
    monkeypatch.setattr(act, "divineos_home", lambda: tmp_path)
    monkeypatch.setattr(mlr, "_embed_text_impl", lambda text: np.array([0.0, 1.0]))
    mlr._LANE_STATE.pop("corrections_skipped_for_shelf", None)
    mlr._LANE_STATE.pop("worklist_skipped_for_shelf", None)
    yield


def _log(monkeypatch, *texts: str):
    rows = [{"text": t, "timestamp": 1.0 + i} for i, t in enumerate(texts)]
    monkeypatch.setattr("divineos.core.corrections.corrections_with_status", lambda: rows)


def test_with_no_store_at_all_the_shelf_cannot_be_read(tmp_path):
    assert not (tmp_path / "andrew_corrections.db").exists()
    with pytest.raises(OSError):
        mlr._held_grief()


def test_reading_a_missing_shelf_does_not_create_the_store(tmp_path):
    with pytest.raises(OSError):
        mlr._held_grief()
    assert not (tmp_path / "andrew_corrections.db").exists()


def test_the_corrections_lane_is_silent_when_the_store_is_missing(monkeypatch):
    _log(monkeypatch, HURT, ORDINARY)
    assert mlr._load_corrections() == []


def test_a_store_an_earlier_read_just_created_empty_is_still_not_a_shelf(tmp_path):
    """The cheap route (council walk, Schneier): the open list is read on every tool call and creates the
    store when it is absent, so after any such read the file exists. A file that exists is not a used store."""
    act.list_open()
    assert (tmp_path / "andrew_corrections.db").exists()
    with pytest.raises(OSError):
        mlr._held_grief()


def test_the_corrections_lane_stays_silent_after_an_earlier_read_made_the_store(monkeypatch):
    act.list_open()  # what the state blocks do at every tool call
    _log(monkeypatch, HURT, ORDINARY)
    assert mlr._load_corrections() == []


def test_a_store_that_exists_with_an_empty_shelf_is_a_clear_shelf_and_the_lanes_load(monkeypatch):
    """The control: the existence check must not silence a real store that simply has nothing held."""
    act.file_correction(ORDINARY)  # creates the store, shelf empty
    assert (act.divineos_home() / "andrew_corrections.db").exists()
    _log(monkeypatch, ORDINARY)
    assert mlr._held_grief() == []
    assert [i.content for i in mlr._load_corrections()] == [ORDINARY]
    assert [i.content for i in mlr._load_worklist()] == [ORDINARY]


def test_a_store_that_exists_but_cannot_be_opened_is_not_a_clear_shelf_either(monkeypatch):
    """Popper's severe test (walk of #890): the store is there and has rows, but the read fails (a lock held
    by another process raises a sqlite error, not an OSError). The lanes must stay silent and not crash, and
    must not fall through to loading everything."""
    import sqlite3

    act.file_correction(ORDINARY)

    def locked():
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(act, "_conn", locked)
    _log(monkeypatch, HURT, ORDINARY)
    assert mlr._load_corrections() == []
    assert mlr._load_worklist() == []


# ---- #889's printers of the corrections NOTEBOOK read the same shelf, so they get the same guard -----------------
# Found merging #889 into this branch (Auto-fix on #890, 2026-12-10): the display function and the two hooks
# (#889) printed the notebook through `rows_not_on_his_shelf`, which had none of this. On a seat with a notebook
# and an empty twin shelf store it would hide nothing and print every row: the clean zero that agrees with you.


def _notebook(monkeypatch, *texts: str):
    from divineos.core import corrections as corr

    rows = [
        {"text": t, "timestamp": 1.0 + i, "status": "OPEN", "age_days": 1.0}
        for i, t in enumerate(texts)
    ]
    monkeypatch.setattr(corr, "corrections_with_status", lambda: rows)
    return corr


def test_the_display_function_raises_for_a_missing_store_and_does_not_create_it(
    monkeypatch, tmp_path
):
    corr = _notebook(monkeypatch, HURT, ORDINARY)
    with pytest.raises(corr.HeldShelfUnreadable):
        corr.open_corrections_for_display()
    assert not (tmp_path / "andrew_corrections.db").exists()


def test_the_display_function_raises_for_a_store_an_earlier_read_just_made_empty(monkeypatch):
    corr = _notebook(monkeypatch, HURT, ORDINARY)
    act.list_open()  # what the state blocks do at every tool call
    with pytest.raises(corr.HeldShelfUnreadable):
        corr.open_corrections_for_display()


def test_the_hooks_function_raises_for_a_missing_store(monkeypatch):
    import time

    from divineos.core import corrections as corr

    now = time.time()
    monkeypatch.setattr(corr, "load_corrections", lambda: [{"text": HURT, "timestamp": now - 10}])
    with pytest.raises(corr.HeldShelfUnreadable):
        corr.newest_recent_correction_off_his_shelf(900)


def test_a_used_store_with_an_empty_shelf_shows_every_row_the_control(monkeypatch):
    from tests._used_store import make_a_used_store

    corr = _notebook(monkeypatch, HURT, ORDINARY)
    make_a_used_store()
    assert [c["text"] for c in corr.open_corrections_for_display()] == [ORDINARY, HURT]


def test_the_lane_and_the_display_function_refuse_the_same_stores(monkeypatch, tmp_path):
    # One check, two callers: they cannot disagree about whether a store is a shelf.
    corr = _notebook(monkeypatch, HURT)
    for _ in range(2):  # the first pass is a missing store, the second one a store just made empty
        with pytest.raises(OSError):
            mlr._held_grief()
        with pytest.raises(corr.HeldShelfUnreadable):
            corr.open_corrections_for_display()
        act.list_open()
