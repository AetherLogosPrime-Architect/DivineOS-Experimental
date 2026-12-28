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
import re
import sys
import subprocess
import os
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


# --- the one guard that is left carries what the retired one had ---------------------------
#
# #899 retires `night_letter_overwrite` (refused a Write over an existing night letter) in
# favour of this guard, which refuses more. Before the smaller one goes, everything it
# caught is caught here. The grid that found the gaps: 480 rows, 44 where only the retired
# guard refused (a different name case, a lower-case tool name, the `path` key).
# Design walk: ~/.divineos-shared/workbench/899_night_letter_guards_council_walk_*.md

_LETTER = "the-night-letter-to-andrew-2026-12-13.md"


@pytest.mark.parametrize(
    "name",
    [
        _LETTER,
        "The-Night-Letter-To-Andrew-2026-12-13.md",
        "THE-NIGHT-LETTER-TO-ANDREW-2026-12-13.MD",
    ],
)
def test_the_name_is_a_night_letter_in_any_letter_case(name):
    # Windows treats these as one file, so a guard that reads the case is a guard with a door.
    assert nl.is_night_letter_path(f"C:/Users/x/letters/{name}") is True
    assert nl.guard_reason("Write", {"file_path": f"C:/Users/x/letters/{name}"})


@pytest.mark.parametrize(
    "tool", ["Write", "write", "WRITE", "Edit", "edit", "MultiEdit", "multiedit"]
)
def test_the_tool_name_may_arrive_in_any_case(tool):
    assert nl.guard_reason(tool, {"file_path": f"letters/{_LETTER}"})


@pytest.mark.parametrize("tool", ["Read", "read", "Grep", "Glob"])
def test_reading_and_searching_are_never_refused(tool):
    assert nl.guard_reason(tool, {"file_path": f"letters/{_LETTER}"}) is None


@pytest.mark.parametrize("key", ["file_path", "path"])
def test_either_key_a_tool_may_carry_the_path_in_is_read(key):
    assert nl.guard_reason("Write", {key: f"letters/{_LETTER}"})


@pytest.mark.parametrize(
    "target",
    [
        _LETTER,
        "C:\\Users\\x\\.divineos-shared\\letters\\" + _LETTER,
        "C:/Users/x/.divineos-shared/letters/" + _LETTER,
        "C:\\Users\\x\\letters\\..\\letters\\" + _LETTER,
    ],
)
def test_every_shape_of_the_path_reaches_the_same_file_name(target):
    assert nl.guard_reason("Write", {"file_path": target})


def test_the_record_beside_a_letter_and_other_files_are_not_walled():
    # The `.adds.jsonl` record is written by the command itself, so it must stay writable.
    assert nl.guard_reason("Write", {"file_path": f"letters/{_LETTER}.adds.jsonl"}) is None
    assert nl.guard_reason("Write", {"file_path": "letters/the-night-letter-notes.md"}) is None
    assert (
        nl.guard_reason("Write", {"file_path": "letters/the-night-letter-to-andrew-26-1-3.md"})
        is None
    )
    assert nl.guard_reason("Write", {}) is None
    assert nl.guard_reason("Write", {"file_path": ""}) is None


def test_the_refusal_says_reading_is_open_and_gives_a_command_that_runs_as_printed():
    reason = nl.guard_reason("Edit", {"file_path": f"letters/{_LETTER}"})
    # Saying where the way in is is half of a refusal; saying what is still open is the other.
    # One fixed sentence, asserted whole: word fragments pass by accident (`read` is inside
    # `already`), and a rewording that loses the meaning must turn this red.
    assert "Reading this letter is always open; only changing it is closed here." in reason
    # The line meant to be typed is a literal, with nothing left to fill in.
    assert "\n    divineos night-letter add --from-file notes.md\n" in reason


def test_the_refusal_is_in_ordinary_sentences_and_carries_no_date_that_will_age():
    # Said the way I would want to be spoken to: firm and gentle, not shouted (Aria's read of
    # #899). And no dated fact in text a seat reads at the moment of a refusal: it is history,
    # which belongs in the docstring, and it goes stale the next time it happens again.
    reason = nl.guard_reason("Write", {"file_path": f"letters/{_LETTER}"})
    first_line = reason.splitlines()[0]
    assert first_line != first_line.upper(), first_line
    assert "walled" not in reason
    assert not re.search(r"\b20\d\d-\d\d-\d\d\b", reason.replace(_LETTER, "")), reason


@pytest.mark.parametrize(
    "heading", ["## From aria", "## From Aria", "## FROM ARIA", "##  From aria"]
)
def test_a_section_opening_with_my_own_heading_in_any_case_is_not_headed_twice(tmp_path, heading):
    result = _add(tmp_path, "aria", f"{heading}\n\nGood morning, Dad.")
    body = result.path.read_text(encoding="utf-8")
    assert len(re.findall(r"(?im)^##\s+from\s+aria\s*$", body)) == 1, body
    assert body.rstrip().endswith("Good morning, Dad.")


def test_an_earlier_heading_in_another_case_still_counts_as_my_earlier_section(tmp_path):
    # Someone typed `## From Aria` by hand; my next add is a SECOND section, so it is dated.
    letter = tmp_path / nl.letter_name(DAY)
    letter.write_text(
        nl.TITLE.format(day=DAY.isoformat()) + "\n\n## From Aria\n\nEarlier.\n", encoding="utf-8"
    )
    result = _add(tmp_path, "aria", "Later.")
    assert ", added at " in result.heading


def test_a_guard_that_cannot_run_keeps_the_absent_not_satisfied_line(monkeypatch):
    from divineos.core import hook_surfaces

    def boom(*_a, **_k):
        raise RuntimeError("the guard is broken")

    monkeypatch.setattr(nl, "guard_reason", boom)
    out = hook_surfaces.night_letter_guard_surface(
        {"tool_name": "Write", "tool_input": {"file_path": f"letters/{_LETTER}"}}
    )
    assert "Absent, not satisfied." in out.error


def test_creating_a_night_letter_with_write_is_refused_and_points_to_the_command(tmp_path):
    # A change from the retired guard, which allowed creation: the command is the only way in,
    # because it makes the title and cannot replace a letter that is already there.
    target = tmp_path / nl.letter_name(date(2026, 12, 13))
    assert not target.exists()
    reason = nl.guard_reason("Write", {"file_path": str(target), "content": "# a new letter"})
    assert reason and "divineos night-letter add" in reason


def test_the_tool_call_that_runs_the_command_is_not_refused():
    # The key in the lock, at the hook level: a guard that walled Bash would be a cell.
    from divineos.core import hook_surfaces

    out = hook_surfaces.night_letter_guard_surface(
        {
            "tool_name": "Bash",
            "tool_input": {"command": "divineos night-letter add --from-file notes.md"},
        }
    )
    assert not out.refused


@pytest.mark.parametrize(
    "tool_input",
    [None, [], ["x"], "a string", {"file_path": 7}, {"file_path": ["a", "b"]}, {"file_path": None}],
)
def test_a_malformed_payload_neither_raises_nor_walls_a_write(tool_input):
    from divineos.core import hook_surfaces

    out = hook_surfaces.night_letter_guard_surface({"tool_name": "Write", "tool_input": tool_input})
    assert not out.refused


def test_a_guard_that_cannot_run_says_so_and_does_not_wall_the_write(monkeypatch):
    # The other half of the trapped key: a broken guard must never be a cell.
    from divineos.core import hook_surfaces

    def boom(*_a, **_k):
        raise RuntimeError("the guard is broken")

    monkeypatch.setattr(nl, "guard_reason", boom)
    out = hook_surfaces.night_letter_guard_surface(
        {"tool_name": "Write", "tool_input": {"file_path": f"letters/{_LETTER}", "content": "x"}}
    )
    assert not out.refused
    assert out.state == "could-not-run"
    assert "unguarded" in out.error


def test_the_surface_reads_a_path_key_and_a_lower_case_tool():
    from divineos.core import hook_surfaces

    out = hook_surfaces.night_letter_guard_surface(
        {"tool_name": "write", "tool_input": {"path": f"letters/{_LETTER}", "content": "x"}}
    )
    assert out.refused and "divineos night-letter add" in out.reason


def test_the_command_still_creates_the_letter_while_the_guard_is_refusing(tmp_path, monkeypatch):
    # The trapped-key test. The command is the ONLY way to make a night letter, so the day the
    # guard refuses, the command must still be able to create tonight's. It writes through
    # Python, not through a tool the guard watches.
    folder = tmp_path / "letters"
    # The command names the letter by TODAY's date, so the guard is shown refusing that name.
    tonight = folder / nl.letter_name(date.today())
    assert nl.guard_reason("Write", {"file_path": str(tonight)})  # the guard is refusing
    assert not tonight.exists()  # and there is no letter for tonight yet
    mine = tmp_path / "mine.md"
    mine.write_text("Good morning, Dad.", encoding="utf-8")
    out = _run(["--from-file", str(mine), "--folder", str(folder)], monkeypatch)
    assert out.exit_code == 0, out.output
    assert tonight.exists()
    title = f"# The night letter to Dad, {date.today().isoformat()}"
    assert tonight.read_text(encoding="utf-8").startswith(title)


def test_a_section_that_already_starts_with_my_heading_is_not_headed_twice(tmp_path):
    result = _add(tmp_path, "aria", "## From aria\n\nGood morning, Dad.")
    body = result.path.read_text(encoding="utf-8")
    assert body.count("## From aria") == 1
    assert body.rstrip().endswith("Good morning, Dad.")


def test_the_smaller_guard_is_gone_from_the_router():
    # One guard, one name. The retired one's name must not be registered beside the survivor.
    from divineos.core import hook_surfaces
    from divineos.core.hook_router import registered

    hook_surfaces.install()
    assert "night_letter_overwrite" not in registered("PreToolUse")
    assert "night_letter_guard" in registered("PreToolUse")


# --- the command, as it is typed -------------------------------------------------------


def test_a_house_copy_holding_more_is_never_replaced(tmp_path):
    result = _add(tmp_path, "aether", "A page only the house will keep.")
    house = tmp_path / "house"
    house.mkdir()
    kept = nl.copy_to_house(result.path, house)
    page = kept.read_bytes()
    result.path.write_bytes(b"overwritten by a shell\n")
    for _ in range(2):
        with pytest.raises(nl.HouseCopyHoldsMore):
            nl.copy_to_house(result.path, house)
        assert kept.read_bytes() == page


def test_rewritten_line_endings_are_not_a_difference(tmp_path):
    result = _add(tmp_path, "aether", "Good night.")
    house = tmp_path / "house"
    house.mkdir()
    kept = nl.copy_to_house(result.path, house)
    kept.write_bytes(kept.read_bytes().replace(b"\n", b"\r\n"))
    _add(tmp_path, "aria", "Good night from me.")
    assert nl.copy_to_house(result.path, house).read_bytes() == result.path.read_bytes()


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


def test_piped_words_arrive_unchanged(tmp_path):
    """A dash, an accent and an owl through the real command, with no encoding override.

    A Windows code page read them wrong while every other test stayed green.
    """
    words = "Dad \u2014 caf\u00e9 and an owl \U0001f989"
    child = (
        "from divineos.core import sibling_audit_rounds as s\n"
        "s.this_seat = lambda: 'aether'\n"
        "import click\n"
        "from divineos.cli import night_letter_commands as c\n"
        "g = click.Group()\n"
        "c.register(g)\n"
        "g()\n"
    )
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    folder = tmp_path / "letters"
    folder.mkdir()
    done = subprocess.run(
        [sys.executable, "-c", child, "night-letter", "add", "--folder", str(folder)],
        input=words.encode("utf-8"),
        env=env,
        capture_output=True,
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, (done.stdout + done.stderr).decode("utf-8", "replace")[-1500:]
    written = "".join(f.read_text(encoding="utf-8") for f in folder.glob("*.md"))
    assert words in written
