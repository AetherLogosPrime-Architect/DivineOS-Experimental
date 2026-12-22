"""A saved memory is made findable by the house (core/memory_saved_warm.py and its PostToolUse door)."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import pytest

from divineos.core import memory_saved_warm as msw
from divineos.core import os_file_lock

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def world(tmp_path):
    memory = tmp_path / "memory"
    memory.mkdir()
    base = tmp_path / "state"
    base.mkdir()
    return memory, base


def _spawned():
    calls = []
    return calls, (lambda base: calls.append(base))


def _lines(base):
    log = base / "memory_warm_log.jsonl"
    return [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []


def test_a_memory_file_write_starts_one_background_run_and_logs_it(world) -> None:
    memory, base = world
    f = memory / "a-lesson-dad-2026-11-10.md"
    f.write_text("x")
    calls, spawn = _spawned()
    assert msw.on_write(f, directory=memory, base=base, spawn=spawn) == "started"
    assert len(calls) == 1
    assert [e["event"] for e in _lines(base)] == ["started"]


def test_the_cheap_check_rests_on_the_memory_folder_being_named_memory() -> None:
    """The cheap check is only sound while the real folder is named memory. If _memory_files_dir ever changes
    that name, the check would silently rule out every note, so the premise is pinned where it is made."""
    from divineos.core.memory_linkage_retriever import _memory_files_dir

    assert _memory_files_dir().name == "memory"


def test_the_cheap_check_does_not_rule_out_a_note_for_its_folder_name_capitals(
    monkeypatch, tmp_path
) -> None:
    """Knuth's boundary: Windows paths are case-insensitive, so a note written as ...\\Memory\\x.md is the same
    file the old check accepted after resolving. The cheap check may only rule out what the old check would."""
    asked: list[int] = []
    real = tmp_path / "memory"
    real.mkdir()
    monkeypatch.setattr(msw, "memory_dir", lambda: (asked.append(1), real)[1])
    msw.is_memory_file(tmp_path / "Memory" / "a-note.md")
    assert asked == [1]


def test_any_other_file_starts_nothing_and_says_nothing(world, tmp_path) -> None:
    memory, base = world
    other = tmp_path / "notes.md"
    other.write_text("x")
    calls, spawn = _spawned()
    assert msw.on_write(other, directory=memory, base=base, spawn=spawn) == "not-a-memory-file"
    assert (
        msw.on_write(memory / "sub" / "x.md", directory=memory, base=base, spawn=spawn)
        == "not-a-memory-file"
    )
    assert (
        msw.on_write(memory / "notes.txt", directory=memory, base=base, spawn=spawn)
        == "not-a-memory-file"
    )
    assert (
        msw.on_write(memory / "MEMORY.md", directory=memory, base=base, spawn=spawn)
        == "not-a-memory-file"
    )
    assert calls == [] and _lines(base) == []


def test_a_path_that_cannot_be_a_memory_note_is_ruled_out_before_the_folder_lookup(
    monkeypatch,
) -> None:
    """The hook runs on every Edit, Write and MultiEdit, and finding the memory folder imports the whole
    retriever (about 0.24s measured). A path that cannot be a note must not pay that."""

    def boom():
        raise AssertionError("the folder lookup ran for a path that could not be a memory note")

    monkeypatch.setattr(msw, "memory_dir", boom)
    for path in ("C:/x/src/module.py", "C:/x/memory/notes.txt", "C:/x/docs/readme.md"):
        assert msw.is_memory_file(path) is False, path


def test_a_markdown_file_in_a_folder_named_memory_still_asks_the_real_folder(
    monkeypatch, tmp_path
) -> None:
    """The control: the cheap check only rules paths OUT, it never rules a real note out."""
    asked: list[int] = []
    real = tmp_path / "memory"
    real.mkdir()
    note = real / "a-note.md"
    note.write_text("x")
    monkeypatch.setattr(msw, "memory_dir", lambda: (asked.append(1), real)[1])
    assert msw.is_memory_file(note) is True
    assert asked == [1]


def test_a_save_during_a_run_is_queued_not_started_twice(world) -> None:
    memory, base = world
    calls, spawn = _spawned()
    first = memory / "one.md"
    second = memory / "two.md"
    for f in (first, second):
        f.write_text("x")
    assert msw.on_write(first, directory=memory, base=base, spawn=spawn) == "started"
    with os_file_lock.held(base / "memory_warm.lock", wait_seconds=0):  # the run holds its lock
        assert msw.on_write(second, directory=memory, base=base, spawn=spawn) == "queued"
    assert len(calls) == 1
    assert (base / "memory_warm.pending").exists()


def test_a_lock_file_nobody_holds_is_taken_over_whatever_its_age(world) -> None:
    """A run that died leaves its lock file and the system lets go of the lock at once. A fresh leftover (one
    second old) and an ancient one (a day old) are both free, so both are taken over."""
    memory, base = world
    f = memory / "x.md"
    f.write_text("x")
    lock = base / "memory_warm.lock"
    lock.write_text("999")
    for age in (1, 24 * 3600):
        stamp = time.time() - age
        os.utime(lock, (stamp, stamp))
        calls, spawn = _spawned()
        assert msw.on_write(f, directory=memory, base=base, spawn=spawn) == "started"
        assert len(calls) == 1


def test_a_run_that_is_still_holding_its_lock_is_never_taken_over_however_old_the_file(
    world,
) -> None:
    """Aether's read of #869: a lock judged by its file's age is taken over at minute 31 while the run is simply
    slow, and two warms run at once. The system's lock does not look at age at all: an hour-old file held by a
    live run still blocks a new start, and the save is queued instead."""
    memory, base = world
    f = memory / "x.md"
    f.write_text("x")
    lock = base / "memory_warm.lock"
    lock.write_text("999")
    old = time.time() - 3600
    os.utime(lock, (old, old))
    with os_file_lock.held(lock, wait_seconds=0):
        calls, spawn = _spawned()
        assert msw.on_write(f, directory=memory, base=base, spawn=spawn) == "queued"
        assert calls == []
        assert (base / "memory_warm.pending").exists()


def test_a_second_runner_that_finds_the_lock_held_leaves_a_flag_and_does_not_run(world) -> None:
    memory, base = world
    ran: list[int] = []
    with os_file_lock.held(base / "memory_warm.lock", wait_seconds=0):
        msw.run(base=base, warm=lambda: ran.append(1) or {}, have_vectors=lambda: set())
    assert ran == []
    assert (base / "memory_warm.pending").exists()


def test_a_failure_to_start_is_said_not_swallowed(world, capsys) -> None:
    memory, base = world
    f = memory / "x.md"
    f.write_text("x")

    def boom(_base):
        raise OSError("no process")

    assert msw.on_write(f, directory=memory, base=base, spawn=boom) == "could-not-start"
    assert "COULD NOT START" in capsys.readouterr().err
    assert _lines(base)[-1]["event"] == "could-not-start"


def test_the_run_reads_back_each_saved_file_and_logs_a_miss_as_a_miss(world) -> None:
    memory, base = world
    (base / "memory_warm.queue").write_text("has-vector.md\nno-vector.md\n")
    msw.run(base=base, warm=lambda: {"computed": 1}, have_vectors=lambda: {"has-vector.md"})
    done = [e for e in _lines(base) if e["event"] == "done"][0]
    assert done["verified"] == {"has-vector.md": True, "no-vector.md": False}
    assert os_file_lock.is_free(base / "memory_warm.lock")


def test_a_run_that_fails_logs_the_error_and_releases_the_lock(world) -> None:
    memory, base = world
    (base / "memory_warm.queue").write_text("x.md\n")

    def boom():
        raise RuntimeError("embedder missing")

    msw.run(base=base, warm=boom, have_vectors=lambda: set())
    assert [e["event"] for e in _lines(base)] == ["run-error"]
    assert os_file_lock.is_free(base / "memory_warm.lock")


def test_saves_that_arrive_during_a_run_make_it_go_round_again_once(world) -> None:
    memory, base = world
    (base / "memory_warm.queue").write_text("a.md\n")
    rounds = []

    def warm():
        rounds.append(1)
        if len(rounds) == 1:  # a second save lands while the first round is running
            (base / "memory_warm.queue").write_text("b.md\n")
            (base / "memory_warm.pending").write_text("1")
        return {"computed": 1}

    msw.run(base=base, warm=warm, have_vectors=lambda: {"a.md", "b.md"})
    assert len(rounds) == 2
    done = [e for e in _lines(base) if e["event"] == "done"]
    assert [e["files"] for e in done] == [["a.md"], ["b.md"]]


def test_the_run_never_writes_into_the_memory_folder(world) -> None:
    memory, base = world
    (base / "memory_warm.queue").write_text("a.md\n")
    msw.run(base=base, warm=lambda: {"computed": 0}, have_vectors=lambda: set())
    assert list(memory.iterdir()) == []


def test_the_run_uses_this_checkouts_own_python_not_the_global_one(tmp_path) -> None:
    """First live run, 2026-11-10: the global Python's divineos points at another checkout, the child died with
    'No module named divineos.core.memory_saved_warm', and the log still said started.

    Hermetic: it builds a fake checkout with a sealed venv and one without, so it proves the rule on any
    machine, including a clean clone where no ``.venv`` exists.
    """
    with_venv = tmp_path / "with"
    for sub in ("Scripts", "bin"):
        (with_venv / ".venv" / sub).mkdir(parents=True)
    sealed = with_venv / ".venv" / ("Scripts" if os.name == "nt" else "bin")
    sealed_python = sealed / ("python.exe" if os.name == "nt" else "python")
    sealed_python.write_text("")
    assert Path(msw._runner_python(with_venv)).resolve() == sealed_python.resolve()
    without = tmp_path / "without"
    without.mkdir()
    assert msw._runner_python(without) == sys.executable


def test_a_run_that_died_and_left_its_queue_is_said_on_the_next_save(world) -> None:
    memory, base = world
    (base / "memory_warm.queue").write_text("orphan.md\n")  # a previous run never consumed this
    f = memory / "next.md"
    f.write_text("x")
    calls, spawn = _spawned()
    assert msw.on_write(f, directory=memory, base=base, spawn=spawn) == "started"
    events = _lines(base)
    left = [e for e in events if e["event"] == "previous-run-left-the-queue"]
    assert left and left[0]["files"] == ["orphan.md"]


def test_the_background_run_asks_for_no_window() -> None:
    """The house refuses a launch that can put windows on Dad's screen; pin that the flag is the one used."""
    source = (ROOT / "src" / "divineos" / "core" / "memory_saved_warm.py").read_text(
        encoding="utf-8"
    )
    code = source.split('"""', 2)[2]  # the code after the docstring
    assert "CREATE_NO_WINDOW" in code
    assert "DETACHED" + "_PROCESS" not in code
