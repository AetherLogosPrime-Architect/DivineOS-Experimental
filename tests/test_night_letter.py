"""The night letter is added to, never written whole.

On 2026-12-07 one seat created the shared night letter in the seconds between the other
seat's look and its write, and the write replaced it: the fifth time since early November,
both ways round. Looking first cannot fix it, because the look and the write are two
moments. These tests pin the one property that does: the letter at any later time begins
with the letter at any earlier time.

Design: docs/drafts/the_night_letter_is_added_to_never_written_whole_draft_2026-12-07.md
(walk-c9f25543d6c2).
"""

from __future__ import annotations

import multiprocessing as mp
import time
from datetime import date, datetime
from pathlib import Path

import pytest

from divineos.core import night_letter as nl

DAY = date(2026, 12, 7)
FIVE = datetime(2026, 12, 7, 5, 4)


def _add(folder: Path, seat: str, text: str, when: datetime = FIVE):
    return nl.add_section(folder, seat, text, day=DAY, now=when)


def test_the_first_add_makes_the_letter_with_its_title_and_my_section(tmp_path):
    result = _add(tmp_path, "aether", "Good morning, Dad.")
    body = result.path.read_text(encoding="utf-8")
    assert result.path.name == "the-night-letter-to-andrew-2026-12-07.md"
    assert result.created
    assert body.startswith("# The night letter to Dad, 2026-12-07")
    assert "## From aether\n" in body
    assert body.rstrip().endswith("Good morning, Dad.")


def test_a_later_add_keeps_every_earlier_byte(tmp_path):
    first = _add(tmp_path, "aria", "Hers, in her own words.")
    before = first.path.read_bytes()
    second = _add(tmp_path, "aether", "Mine.")
    after = second.path.read_bytes()
    assert after.startswith(before)
    assert not second.created
    assert second.headings == ["## From aria", "## From aether"]


def test_either_order_leaves_both_sections(tmp_path):
    one, two = tmp_path / "one", tmp_path / "two"
    one.mkdir()
    two.mkdir()
    _add(one, "aether", "A.")
    _add(one, "aria", "B.")
    _add(two, "aria", "B.")
    _add(two, "aether", "A.")
    for folder in (one, two):
        body = (folder / nl.letter_name(DAY)).read_text(encoding="utf-8")
        assert body.count("## From aether") == 1 and body.count("## From aria") == 1
        assert body.count("# The night letter to Dad") == 1


def test_a_second_add_from_one_seat_is_a_new_section_and_touches_nothing_above(tmp_path):
    first = _add(tmp_path, "aether", "The night.")
    before = first.path.read_bytes()
    second = _add(tmp_path, "aether", "One more thing.", datetime(2026, 12, 7, 5, 31))
    assert second.heading == "## From aether, added at 05:31"
    assert second.path.read_bytes().startswith(before)


def test_an_empty_section_is_refused_and_nothing_is_written(tmp_path):
    with pytest.raises(nl.NothingToAdd):
        _add(tmp_path, "aether", "   \n\n ")
    assert not (tmp_path / nl.letter_name(DAY)).exists()


def test_a_section_starts_on_its_own_line_when_the_last_writer_left_no_newline(tmp_path):
    first = _add(tmp_path, "aria", "Hers.")
    with open(first.path, "ab") as handle:  # someone ends the file mid-line
        handle.write(b"no newline here")
    second = _add(tmp_path, "aether", "Mine.")
    assert "no newline here\n\n## From aether\n" in second.path.read_text(encoding="utf-8")


def test_a_folder_that_cannot_hard_link_says_so_and_creates_nothing(tmp_path, monkeypatch):
    # Aria's cold read: a link failure that is not "already exists" must name its cause at
    # five in the morning, and there is no fallback, since any other create can replace.
    def refuse(src, dst):
        raise OSError("links are not supported here")

    monkeypatch.setattr(nl.os, "link", refuse)
    with pytest.raises(nl.CannotHardLink, match="cannot hard-link"):
        _add(tmp_path, "aether", "Mine.")
    assert not (tmp_path / nl.letter_name(DAY)).exists()
    assert not list(tmp_path.glob(".*.new")), "the scratch file was left behind"


def test_another_day_may_be_added_to_but_never_created(tmp_path):
    other = date(2026, 12, 6)
    with pytest.raises(nl.NoSuchLetter):
        nl.add_section(tmp_path, "aether", "Late.", day=other, now=FIVE, create=False)
    assert not (tmp_path / nl.letter_name(other)).exists()


def test_a_letter_changed_between_adds_is_said_loudly_and_the_section_is_still_added(tmp_path):
    first = _add(tmp_path, "aria", "Hers, whole.")
    first.path.write_text("replaced by something else\n", encoding="utf-8")  # the 12-07 fault
    second = _add(tmp_path, "aether", "Mine.")
    assert second.alarm is not None and "aria" in second.alarm
    assert "## From aether" in second.path.read_text(encoding="utf-8")


def test_an_untouched_letter_raises_no_alarm(tmp_path):
    _add(tmp_path, "aria", "Hers.")
    assert _add(tmp_path, "aether", "Mine.").alarm is None


def test_the_house_copy_is_a_copy_of_the_shared_letter(tmp_path):
    shared, house = tmp_path / "shared", tmp_path / "house"
    shared.mkdir()
    house.mkdir()
    result = _add(shared, "aether", "Mine.")
    copied = nl.copy_to_house(result.path, house)
    assert copied.read_bytes() == result.path.read_bytes()


@pytest.mark.parametrize(
    "path,expected",
    [
        ("C:/Users/x/.divineos-shared/letters/the-night-letter-to-andrew-2026-12-07.md", True),
        ("family/letters/the-night-letter-to-andrew-2026-12-07.md", True),
        (r"C:\repo\family\letters\the-night-letter-to-andrew-2026-12-07.md", True),
        ("family/letters/aether-to-aria-2026-12-07-about-the-night-letter-to-andrew.md", False),
        ("docs/drafts/the_night_letter_is_added_to_never_written_whole_draft_2026-12-07.md", False),
        ("the-night-letter-to-andrew-2026-12-07.md.adds.jsonl", False),
        ("", False),
    ],
)
def test_which_paths_are_a_night_letter(path, expected):
    assert nl.is_night_letter_path(path) is expected


def test_the_guard_refuses_write_and_edit_on_a_night_letter_and_names_the_command():
    target = "C:/Users/x/.divineos-shared/letters/the-night-letter-to-andrew-2026-12-07.md"
    for tool in ("Write", "Edit", "MultiEdit"):
        reason = nl.guard_reason(tool, {"file_path": target})
        assert reason and "divineos night-letter add" in reason
    assert nl.guard_reason("Read", {"file_path": target}) is None
    assert nl.guard_reason("Write", {"file_path": "family/letters/aether-to-aria-x.md"}) is None


def test_the_guard_is_registered_on_the_router_and_refuses_through_it():
    from divineos.core import hook_surfaces
    from divineos.core.hook_router import registered

    hook_surfaces.install()
    assert "night_letter_guard" in registered("PreToolUse")
    target = "C:/Users/x/.divineos-shared/letters/the-night-letter-to-andrew-2026-12-07.md"
    refused = hook_surfaces.night_letter_guard_surface(
        {"tool_name": "Write", "tool_input": {"file_path": target, "content": "x"}}
    )
    assert refused.refused and "divineos night-letter add" in refused.reason
    passed = hook_surfaces.night_letter_guard_surface(
        {"tool_name": "Write", "tool_input": {"file_path": "notes/other.md", "content": "x"}}
    )
    assert not passed.refused


# --- the command, as it is typed -------------------------------------------------------


def _run(args, monkeypatch, seat="aether", stdin=None):
    from click.testing import CliRunner

    from divineos.cli import cli
    from divineos.core import sibling_audit_rounds

    monkeypatch.setattr(sibling_audit_rounds, "this_seat", lambda: seat)
    return CliRunner().invoke(cli, ["night-letter", "add", *args], input=stdin)


def test_the_command_adds_from_a_file_and_prints_the_sections_now_in_the_letter(
    tmp_path, monkeypatch
):
    mine = tmp_path / "mine.md"
    mine.write_text("Good morning, Dad.", encoding="utf-8")
    folder = tmp_path / "letters"
    out = _run(["--from-file", str(mine), "--folder", str(folder)], monkeypatch)
    assert out.exit_code == 0, out.output
    assert "## From aether" in out.output and "created the letter" in out.output
    hers = tmp_path / "hers.md"
    hers.write_text("Hers.", encoding="utf-8")
    out = _run(["--from-file", str(hers), "--folder", str(folder)], monkeypatch, seat="aria")
    assert out.exit_code == 0, out.output
    assert "## From aether" in out.output and "## From aria" in out.output


def test_the_command_reads_standard_input_when_no_file_is_given(tmp_path, monkeypatch):
    out = _run(["--folder", str(tmp_path)], monkeypatch, stdin="From the pipe.\n")
    assert out.exit_code == 0, out.output
    letters = list(tmp_path.glob("the-night-letter-to-andrew-*.md"))
    assert len(letters) == 1 and "From the pipe." in letters[0].read_text(encoding="utf-8")


def test_the_command_refuses_when_it_cannot_tell_whose_seat_this_is(tmp_path, monkeypatch):
    out = _run(["--folder", str(tmp_path)], monkeypatch, seat=None, stdin="Words.")
    assert out.exit_code == 2
    assert not list(tmp_path.glob("the-night-letter-*"))


def test_the_command_refuses_an_empty_section_and_a_past_day_that_does_not_exist(
    tmp_path, monkeypatch
):
    assert _run(["--folder", str(tmp_path)], monkeypatch, stdin="  \n").exit_code == 2
    out = _run(["--folder", str(tmp_path), "--day", "2026-01-01"], monkeypatch, stdin="Late.")
    assert out.exit_code == 2
    assert not list(tmp_path.glob("the-night-letter-*"))


def test_the_command_exits_loudly_when_the_letter_was_changed_between_adds(tmp_path, monkeypatch):
    assert _run(["--folder", str(tmp_path)], monkeypatch, seat="aria", stdin="Hers.").exit_code == 0
    letter = next(tmp_path.glob("the-night-letter-to-andrew-*.md"))
    letter.write_text("replaced\n", encoding="utf-8")
    out = _run(["--folder", str(tmp_path)], monkeypatch, stdin="Mine.")
    assert out.exit_code == 3
    assert "CHANGED BETWEEN ADDS" in out.output
    assert "## From aether" in letter.read_text(encoding="utf-8")


# --- the race, with real processes on a real file -------------------------------------


def _careful_adder(folder: str, seat: str, gate) -> None:
    gate.wait()
    nl.add_section(Path(folder), seat, f"Section of {seat}, whole.", day=DAY, now=FIVE)


def _naive_adder(folder: str, seat: str, gate) -> None:
    """What the Write tool did on 2026-12-07: look, then write the whole file."""
    gate.wait()
    path = Path(folder) / nl.letter_name(DAY)
    seen = path.read_text(encoding="utf-8") if path.exists() else "# title\n"
    time.sleep(0.05)
    path.write_text(seen + f"\n## From {seat}\n\nSection of {seat}, whole.\n", encoding="utf-8")


def _race(target, folder: Path, seats: list[str]) -> str:
    ctx = mp.get_context("spawn")
    gate = ctx.Event()
    workers = [ctx.Process(target=target, args=(str(folder), seat, gate)) for seat in seats]
    for worker in workers:
        worker.start()
    time.sleep(1.5)  # let every process reach the gate before any may write
    gate.set()
    for worker in workers:
        worker.join(60)
        assert worker.exitcode == 0, f"a writer died: {worker.exitcode}"
    return (folder / nl.letter_name(DAY)).read_text(encoding="utf-8")


SEATS = [f"seat{i}" for i in range(8)]


def test_eight_writers_released_together_on_an_absent_letter_all_survive(tmp_path):
    body = _race(_careful_adder, tmp_path, SEATS)
    assert body.count("# The night letter to Dad") == 1
    assert body.startswith("# The night letter to Dad")
    for seat in SEATS:
        assert body.count(f"## From {seat}\n") == 1, seat
        assert body.count(f"Section of {seat}, whole.") == 1, seat


def test_the_same_race_loses_a_section_when_the_file_is_written_whole(tmp_path):
    # The control: if this harness could not catch a loss, the test above would prove nothing.
    body = _race(_naive_adder, tmp_path, SEATS)
    kept = [seat for seat in SEATS if f"Section of {seat}, whole." in body]
    assert len(kept) < len(SEATS), (
        "the naive writer lost nothing, so this harness cannot see a loss"
    )
