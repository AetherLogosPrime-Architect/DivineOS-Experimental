"""A page too long for the harness to show loses our part, never his (Aletheia, 2026-12-31)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

TABLE = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "dads_table.py"


def _table():
    spec = importlib.util.spec_from_file_location("dads_table_pack", TABLE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ROOM = "## HE IS IN THE ROOM\nplain words"
SAID = "## HE HAS SAID THIS BEFORE\n- a thing he said"
LINK = "## THE PAST ON THIS (memory link)\n- a found thing"
CATCH = "## CAUGHT ON MY LAST REPLY\n" + "c" * 5_000
RITUAL = "## COMPACTION RITUAL stage REST\n" + "r" * 7_000


def test_a_long_ritual_and_a_long_catch_never_push_his_part_off(capsys):
    table = _table()
    blocks = [(ROOM, "room"), (SAID, "his"), (LINK, "his"), (CATCH, "held"), (RITUAL, "ritual")]
    placed, overflow = table._pack(600, blocks)
    page = capsys.readouterr().out
    assert placed == ["room", "his", "his", "held"]
    for block in (ROOM, SAID, LINK):
        assert block in page
    assert 600 + len(page) + page.count("\n") <= table.SEEN_CAP
    assert "NOT ON THIS PAGE" in page and "COMPACTION RITUAL stage REST" in page
    assert "r" * 7_000 in overflow[0]


def test_a_held_note_that_does_not_fit_is_not_called_shown(capsys):
    table = _table()
    placed, overflow = table._pack(8_000, [(ROOM, "room"), (CATCH, "held")])
    assert placed == ["room"]
    assert overflow and "c" * 5_000 in overflow[0]
    assert "c" * 5_000 not in capsys.readouterr().out


def test_his_own_long_message_leaves_pointers_and_keeps_everything(capsys):
    table = _table()
    placed, overflow = table._pack(12_000, [(ROOM, "room"), (SAID, "his")])
    assert placed == []
    assert len(overflow) == 2
    assert capsys.readouterr().out.count("NOT ON THIS PAGE") == 2


def test_empty_blocks_print_nothing(capsys):
    table = _table()
    assert table._pack(0, [("", "held"), ("  \n", "posts")]) == ([], [])
    assert capsys.readouterr().out == ""


def test_sections_are_cut_at_headings_so_the_ritual_can_rank_last():
    table = _table()
    joined = LINK + "\n## COMPACTION RITUAL stage REST\nsteps"
    assert table._sections(joined) == [LINK, "## COMPACTION RITUAL stage REST\nsteps"]
