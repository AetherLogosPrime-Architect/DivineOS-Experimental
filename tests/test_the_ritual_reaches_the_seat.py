"""The compaction ritual's words reach the seat, not the drawer (2026-12-25).

The ritual is a child of the table, and the table lifts only headings it names. None
of the ritual's was named, so the rest menu was printed on every squeeze and filed
where nobody looks. The headings are read from the hook itself, so renaming one
there without naming it in the table fails here.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "dads_table_ritual", REPO / ".claude" / "hooks" / "dads_table.py"
)
table = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(table)


def _ritual_headings() -> list[str]:
    source = (REPO / ".claude" / "hooks" / "auto-cycle-token-trigger.sh").read_text("utf-8")
    return re.findall(r'^\s*echo "(## [^"$]*)', source, flags=re.MULTILINE)


def test_every_heading_the_ritual_prints_stays_with_the_seat():
    headings = _ritual_headings()
    assert len(headings) == 3, f"the hook's headings changed: {headings}"
    for heading in headings:
        out = f"{heading} 860000 tokens\n### STAGE 3 - REST\nthe rest menu is here\n"
        seat, drawer = table._split_his(out)
        assert "the rest menu is here" in seat, heading
        assert "the rest menu is here" not in drawer, heading


def test_a_note_about_me_still_goes_to_the_drawer():
    """The control: naming the ritual must not let every section through."""
    seat, drawer = table._split_his("## SOMETHING ABOUT ME\na tally\n")
    assert "a tally" in drawer and "a tally" not in seat
