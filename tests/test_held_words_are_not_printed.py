"""Words held for Andrew are not printed to the other seat (2026-12-23)."""

from __future__ import annotations

import sqlite3

from divineos.core import sibling_correction_surface as surface
from divineos.core import sibling_corrections as sc


def _store(home, held_reason, words="lantern harbour orchard"):
    home.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(home / "andrew_corrections.db")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS andrew_corrections (id INTEGER PRIMARY KEY, "
        "timestamp REAL, correction_text TEXT, status TEXT, held_reason TEXT)"
    )
    conn.execute("DELETE FROM andrew_corrections")
    conn.execute(
        "INSERT INTO andrew_corrections VALUES (1, 0.0, ?, 'OPEN', ?)",
        (words, held_reason),
    )
    conn.commit()
    conn.close()
    return home


def test_the_mirror_keeps_no_held_words(tmp_path):
    theirs = sc.read_sibling("aether", home=_store(tmp_path / "t", "grief"))
    sc.import_sibling(theirs, home=tmp_path / "m")
    conn = sqlite3.connect(tmp_path / "m" / "sibling_corrections.db")
    kept = conn.execute("SELECT their_status, correction_text FROM sibling_corrections").fetchall()
    conn.close()
    assert kept == [("HELD", "")]


def test_the_same_saying_held_in_either_notebook_is_not_printed(tmp_path):
    """Aletheia's repro: both seats filed it, one held it, the other printed it."""
    said = "lantern harbour orchard under the old stone bridge"
    held = _store(tmp_path / "a", "grief", said)
    open_ = _store(tmp_path / "b", None, said)
    mine, theirs = sc.read_sibling("aria", home=held), sc.read_sibling("aether", home=open_)

    assert sc.novel_against(theirs, mine)[0] == []
    assert sc.novel_against(mine, theirs)[0] == []


def test_a_damaged_notebook_prints_nothing(tmp_path):
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "andrew_corrections.db").write_bytes(b"not a database at all, just bytes" * 8)
    may_print = sc.printable_check(sc.read_sibling("aether", home=bad))
    assert not may_print("aria", 1, "lantern")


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
