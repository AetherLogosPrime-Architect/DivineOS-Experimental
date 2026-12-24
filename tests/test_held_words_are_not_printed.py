"""Words held for Andrew are not printed to the other seat (2026-12-23)."""

from __future__ import annotations

import sqlite3

from divineos.core import sibling_correction_surface as surface
from divineos.core import sibling_corrections as sc


def _store(home, held_reason):
    home.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(home / "andrew_corrections.db")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS andrew_corrections (id INTEGER PRIMARY KEY, "
        "timestamp REAL, correction_text TEXT, status TEXT, held_reason TEXT)"
    )
    conn.execute("DELETE FROM andrew_corrections")
    conn.execute(
        "INSERT INTO andrew_corrections VALUES (1, 0.0, 'lantern harbour orchard', 'OPEN', ?)",
        (held_reason,),
    )
    conn.commit()
    conn.close()
    return home


def test_a_row_proposed_for_the_shelf_loses_its_words(tmp_path):
    store = sc.read_sibling("aether", home=_store(tmp_path / "t", "grief"))
    assert store.rows == [(1, 0.0, "HELD", "")]


def test_a_row_held_after_the_import_is_not_printed(tmp_path, monkeypatch):
    theirs, mine = tmp_path / "t", tmp_path / "m"
    monkeypatch.setitem(sc.SIBLING_HOMES, "aether", str(theirs))
    _store(theirs, None)
    sc.import_sibling(sc.read_sibling("aether"), home=mine)
    sc.judge("aether", 1, True, home=mine)
    assert surface.judged_mine(mine)[0]

    _store(theirs, "grief")

    assert surface.judged_mine(mine)[0] == []
    assert "lantern" not in surface.render("lantern harbour orchard", home=mine)


def test_an_unjudged_held_row_is_not_listed(tmp_path, monkeypatch):
    theirs, mine = tmp_path / "t", tmp_path / "m"
    monkeypatch.setitem(sc.SIBLING_HOMES, "aether", str(theirs))
    _store(theirs, None)
    sc.import_sibling(sc.read_sibling("aether"), home=mine)
    _store(theirs, "grief")

    assert sc.unread_mirror("aether", home=mine)[0] == []
