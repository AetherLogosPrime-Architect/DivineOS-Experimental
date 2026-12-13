"""The repo's night-timer script must carry Dad's two late rulings, not only his schedule of 2026-11-23.

Aria's cold read of #872 (2026-12-10) found that the copy the scheduled tasks run was edited on
2026-12-02 and carries two rulings the repo copy lacked, while the repo's tests passed against both
because nothing pinned the wording that differed:

* 2026-11-27: one night letter, composed near six from a scratch file of jottings, not an entry per hour.
* 2026-12-02: the two o'clock hour belongs to the two seats, nobody guides it, and the rest menu is open
  at any hour; the closing note tells each seat to post its own side of the letter in chat when he wakes.

These tests read what the script actually writes for a seat, and each one names the fact it guards.
"""

from __future__ import annotations

import datetime
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "night_timer_letter.py"
DAY = datetime.date(2026, 12, 10)


def _timer():
    spec = importlib.util.spec_from_file_location("night_timer_letter", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _body(slot: str, seat: str, tmp_path: Path) -> str:
    path = _timer().write_note(seat, DAY, tmp_path, slot=slot)
    assert path is not None and path.exists(), f"slot {slot!r} wrote nothing"
    return path.read_text(encoding="utf-8")


def test_the_scratch_file_for_jottings_is_named_for_the_seat_and_the_day(tmp_path):
    # The one contract both seats share: where a seat jots lines as they come to it.
    body = _body("begin", "aether", tmp_path)
    assert "night-notes-aether-" in body
    # Control: the other seat's note names its own scratch file, not this seat's.
    other = _body("begin", "aria", tmp_path / "aria")
    assert "night-notes-aria-" in other
    assert "night-notes-aether-" not in other


def test_one_letter_is_composed_near_six_not_one_entry_per_hour(tmp_path):
    body = _body("begin", "aether", tmp_path)
    assert "ONE" in body
    assert "never before" in body
    assert "2026-11-27" in body


def test_the_two_o_clock_hour_belongs_to_the_two_seats_and_nobody_guides_it(tmp_path):
    body = _body("rest", "aether", tmp_path)
    assert "entire hour for you and aria" in body.lower()
    assert "2026-12-02" in body
    # Control: the old title (the full menu as the slot's only content) is gone.
    assert "Two o'clock: rest, the full menu" not in body


def test_the_rest_menu_is_open_at_any_hour_of_the_night(tmp_path):
    body = _body("rest", "aether", tmp_path)
    assert "ANY time" in body


def test_the_closing_note_tells_each_seat_to_post_only_its_own_side_when_he_wakes(tmp_path):
    body = _body("end", "aether", tmp_path)
    assert "## From aether" in body
    assert "Do not post the other seat's section" in body
