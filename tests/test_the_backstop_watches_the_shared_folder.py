"""The bare-letter backstop also watches the shared folder, where letters actually land.

Counted 2026-12-05: 39 of 41 of Aether's and 30 of 30 of Aria's letters for 12-04 and 12-05 sat bare in the shared
folder, and every letter since 11-20 (Aether) and 11-25 (Aria) was bare. The backstop only read `git status` under
`family/letters/`, so letters written straight into the shared folder went past both the stamper and the backstop and
nothing said so for eleven days. Dad's account of the cause: the stamping was wired to a habit (write in a tree first),
not to the place letters end up, and the habit faded.

The seat is passed in, never typed (one function names it; the same code runs on both seats). Only this seat's own
letters are stamped. Which letters are recent is decided by the DATE IN THE NAME, never the file's modification time
(Aria ran both arms, 2026-12-05: a copy resets every mtime, and about 1400 old letters would look new). Older bare
ones are counted and left alone. The window grows to cover the gap since the last clean run, so a Stop hook that was
off for days does not leave those days bare.
"""

import os
from datetime import date

import pytest

from divineos.core import letter_stamping

TODAY = date(2026, 12, 5)


@pytest.fixture(autouse=True)
def _hermetic_thread_block(monkeypatch):
    """The real thread block reads the live letter store; these tests are about which letters are reached."""

    def fake(path, letter_id):
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("\n— the thread so far —\n")

    monkeypatch.setattr(letter_stamping, "_stamp", fake)


def _shared(tmp_path):
    folder = tmp_path / "shared"
    (folder / "letters").mkdir(parents=True)
    return folder


def _letter(shared, name, body="# a letter\n\nBody.\n", mtime=None):
    path = shared / "letters" / name
    path.write_text(body, encoding="utf-8")
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return path


def _run(shared, seat="aether", stamp=None, window_days=letter_stamping.RECENT_DAYS):
    return letter_stamping.shared_stop_check(
        shared, seat, today=TODAY, stamp=stamp, window_days=window_days
    )


def test_a_recent_bare_letter_of_mine_is_stamped(tmp_path):
    shared = _shared(tmp_path)
    path = _letter(shared, "aether-to-aria-2026-12-05-a-new-one.md")
    stamped, failed, older = _run(shared)
    assert stamped == [path.name] and failed == [] and older == 0
    assert letter_stamping.is_placed(path.read_text(encoding="utf-8"))


def test_the_other_seats_letter_is_never_touched(tmp_path):
    shared = _shared(tmp_path)
    body = "# hers\n"
    path = _letter(shared, "aria-to-aether-2026-12-05-hers.md", body)
    assert _run(shared, seat="aether") == ([], [], 0)
    assert path.read_text(encoding="utf-8") == body


def test_an_older_bare_letter_is_counted_and_left_alone(tmp_path):
    shared = _shared(tmp_path)
    body = "# old\n"
    path = _letter(shared, "aether-to-aria-2026-11-24-an-old-one.md", body)
    stamped, failed, older = _run(shared)
    assert stamped == [] and failed == [] and older == 1
    assert path.read_text(encoding="utf-8") == body


def test_an_old_letter_that_was_just_copied_is_still_old(tmp_path):
    """Aria's first arm: the name says 11-24, the file was touched just now. It must stay untouched."""
    shared = _shared(tmp_path)
    body = "# old but just copied\n"
    fresh = 1_800_000_000.0
    path = _letter(shared, "aether-to-aria-2026-11-24-old-but-just-copied.md", body, mtime=fresh)
    stamped, failed, older = _run(shared)
    assert stamped == [] and older == 1
    assert path.read_text(encoding="utf-8") == body


def test_a_todays_letter_with_an_old_mtime_is_still_today(tmp_path):
    """Aria's second arm: the name says today, the file looks five days old. It must be stamped."""
    shared = _shared(tmp_path)
    path = _letter(
        shared, "aether-to-aria-2026-12-05-today-but-old-mtime.md", mtime=1_700_000_000.0
    )
    stamped, failed, older = _run(shared)
    assert stamped == [path.name] and older == 0


def test_a_letter_that_already_carries_its_block_is_left_alone(tmp_path):
    shared = _shared(tmp_path)
    body = "# x\n\n— the thread so far —\n\nThis is letter 4.\n"
    path = _letter(shared, "aether-to-aria-2026-12-05-placed.md", body)
    assert _run(shared) == ([], [], 0)
    assert path.read_text(encoding="utf-8") == body


def test_a_second_run_finds_nothing_left(tmp_path):
    shared = _shared(tmp_path)
    _letter(shared, "aether-to-aria-2026-12-05-a-new-one.md")
    assert _run(shared)[0] != []
    assert _run(shared) == ([], [], 0)


def test_a_wider_window_reaches_the_days_a_stopped_hook_missed(tmp_path):
    """Aria's second hole: a Stop hook off for three days must still stamp those days, not only count them."""
    shared = _shared(tmp_path)
    path = _letter(shared, "aether-to-aria-2026-12-02-from-the-gap.md")
    assert _run(shared)[0] == [] and _run(shared)[2] == 1
    stamped, failed, older = _run(shared, window_days=5)
    assert stamped == [path.name] and older == 0


def test_a_letter_that_cannot_be_stamped_is_failed_with_its_reason(tmp_path):
    shared = _shared(tmp_path)
    path = _letter(shared, "aether-to-aria-2026-12-05-a-new-one.md")

    def broken(p):
        return "crashed: stamp: boom"

    stamped, failed, older = _run(shared, stamp=broken)
    assert stamped == [] and failed == [(path.name, "crashed: stamp: boom")]


def test_a_file_that_is_not_a_dated_letter_is_ignored(tmp_path):
    shared = _shared(tmp_path)
    _letter(shared, "aether-to-andrew-volley-board.md")
    assert _run(shared) == ([], [], 0)


def test_no_shared_letters_folder_is_an_empty_answer_not_a_crash(tmp_path):
    assert letter_stamping.shared_stop_check(tmp_path / "nowhere", "aether", today=TODAY) == (
        [],
        [],
        0,
    )


def _pin_state(monkeypatch, tmp_path):
    monkeypatch.setattr(letter_stamping, "_reported_state_path", lambda: tmp_path / "reported.txt")


def test_the_window_grows_with_the_gap_since_the_last_clean_run(tmp_path, monkeypatch):
    _pin_state(monkeypatch, tmp_path)
    assert letter_stamping._window_days(TODAY) == letter_stamping.RECENT_DAYS
    letter_stamping._last_run_path().write_text("2026-12-02", encoding="utf-8")
    assert letter_stamping._window_days(TODAY) == 3 + letter_stamping.RECENT_DAYS
    letter_stamping._last_run_path().write_text("2026-01-01", encoding="utf-8")
    assert letter_stamping._window_days(TODAY) == letter_stamping.MAX_WINDOW_DAYS


def test_a_clean_run_saves_its_date_and_a_failed_one_does_not(tmp_path, monkeypatch):
    _pin_state(monkeypatch, tmp_path)
    shared = _shared(tmp_path)
    assert letter_stamping.report_shared(shared, "aether", today=TODAY) == 0
    assert letter_stamping._last_run_path().read_text(encoding="utf-8") == "2026-12-05"
    letter_stamping._last_run_path().write_text("2026-12-01", encoding="utf-8")
    monkeypatch.setattr(letter_stamping, "_stamp_in_place", lambda p: "crashed: stamp: boom")
    _letter(shared, "aether-to-aria-2026-12-05-will-fail.md")
    assert letter_stamping.report_shared(shared, "aether", today=TODAY) == 2
    assert letter_stamping._last_run_path().read_text(encoding="utf-8") == "2026-12-01"


def test_the_count_line_is_said_once_per_change(tmp_path, monkeypatch, capsys):
    shared = _shared(tmp_path)
    _pin_state(monkeypatch, tmp_path)
    _letter(shared, "aether-to-aria-2026-11-24-old-a.md")
    _letter(shared, "aether-to-aria-2026-11-24-old-b.md")
    assert letter_stamping.report_shared(shared, "aether", today=TODAY) == 0
    out = capsys.readouterr().out
    assert "2" in out and "older" in out
    assert letter_stamping.report_shared(shared, "aether", today=TODAY) == 0
    assert capsys.readouterr().out == ""
    _letter(shared, "aether-to-aria-2026-11-24-old-c.md")
    letter_stamping.report_shared(shared, "aether", today=TODAY)
    assert "3" in capsys.readouterr().out


def test_a_seat_that_cannot_be_told_is_said_out_loud_and_stamps_nothing(tmp_path, capsys):
    shared = _shared(tmp_path)
    path = _letter(shared, "aether-to-aria-2026-12-05-a-new-one.md")
    before = path.read_text(encoding="utf-8")
    assert letter_stamping.report_shared(shared, None, today=TODAY) == 0
    assert "could not tell which seat" in capsys.readouterr().err
    assert path.read_text(encoding="utf-8") == before


def test_main_stop_reaches_the_shared_scan_even_with_no_family_letters_folder(
    tmp_path, monkeypatch, capsys
):
    project = tmp_path / "project"
    project.mkdir()
    home = tmp_path / "home"
    shared = home / ".divineos-shared"
    (shared / "letters").mkdir(parents=True)
    path = shared / "letters" / f"aether-to-aria-{date.today().isoformat()}-a-new-one.md"
    path.write_text("# new\n", encoding="utf-8")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(letter_stamping, "_this_seat", lambda: "aether")
    _pin_state(monkeypatch, tmp_path)
    assert letter_stamping.main_stop() == 0
    assert letter_stamping.is_placed(path.read_text(encoding="utf-8"))
    assert "now stamped" in capsys.readouterr().out
