"""The body sense reaches me without my asking (2026-12-21).

core/body_memory.py already measured memory and judged a history of it, but only when `divineos body` was
run, which is a chart and not a signal. surface() plus .claude/hooks/body-sense-surface.sh (a child of Dad's
table, listed in dads_table_children.json) is the arrival. Walk: walk-d9024452678b.

Three answers are kept apart and every one is pinned: found-nothing prints NOTHING, a warning prints the
measurement, could-not-look prints a line that begins "BODY SENSE unavailable". A control for each:
the same history, flat, prints nothing.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from divineos.core import body_memory as bm

REPO = Path(__file__).resolve().parents[1]
HOUR = 3600.0
NOW = 1_800_000_000.0
BOOT = NOW - 10 * HOUR  # the machine started ten hours before the reading, so no boot quiet period


def _reading(ts, gap=0.5, avail=20.0, nonpaged=0.8):
    return bm.Reading(
        ts=ts,
        boot_ts=BOOT,
        total_gb=32.0,
        available_gb=avail,
        programs_gb=10.0,
        gap_gb=gap,
        nonpaged_gb=nonpaged,
        paged_gb=0.5,
    )


def _history(tmp_path, readings):
    path = tmp_path / "readings.jsonl"
    path.write_text("", encoding="utf-8")
    for r in readings:
        bm.append_reading(r, path)
    return path


def _rising(now=NOW):
    # three readings 20 minutes apart, the gap above the floor and rising by well over the minimum; the
    # tests add a fourth a minute before `now`, so the last three span 39 minutes (the rule asks for 30)
    return [_reading(now - 3600 + i * 1200, gap=3.4 + i * 0.5) for i in range(3)]


def _flat(now=NOW):
    return [_reading(now - 3600 + i * 1200, gap=0.5) for i in range(3)]


def _never_called(_now):
    raise AssertionError("the sensor was called but a recent reading should have been reused")


def _surface(tmp_path, readings, now=NOW, take=_never_called):
    path = _history(tmp_path, readings)
    return bm.surface(
        now=now,
        path=path,
        standing_path=tmp_path / "standing.json",
        tags_path=tmp_path / "no_tags.json",
        take=take,
    )


# -- the three answers, kept apart -----------------------------------------------------------------


def test_found_nothing_prints_nothing(tmp_path):
    """Control: the same shape of history, flat, says nothing at all. A surface that prints on a healthy
    history becomes wallpaper in a day."""
    assert _surface(tmp_path, _flat() + [_reading(NOW - 60, gap=0.5)]) is None


def test_a_climbing_gap_prints_the_measurement_with_free_memory(tmp_path):
    history = _rising() + [_reading(NOW - 60, gap=4.6, avail=6.0)]
    line = _surface(tmp_path, history)
    assert line is not None and line.startswith("## BODY SENSE (")
    assert "held by no program" in line and "has risen" in line
    assert "Free memory now: 6.0 of 32.0 GB, system-wide." in line


def test_could_not_look_is_a_line_not_silence(tmp_path):
    """No history and a sensor that cannot read this system: the answer is unavailable, never nothing."""
    line = _surface(tmp_path, [], take=lambda _now: None)
    assert line is not None
    assert line.startswith("## BODY SENSE unavailable")
    assert "not an all-clear" in line


def test_the_three_answers_are_three_different_things(tmp_path):
    first = tmp_path / "a"
    first.mkdir()
    nothing = _surface(first, _flat() + [_reading(NOW - 60)])
    sub = tmp_path / "b"
    sub.mkdir()
    warn = _surface(sub, _rising() + [_reading(NOW - 60, gap=4.6)])
    sub2 = tmp_path / "c"
    sub2.mkdir()
    unavailable = _surface(sub2, [], take=lambda _now: None)
    assert nothing is None and warn and unavailable
    assert not warn.startswith("## BODY SENSE unavailable")
    assert unavailable.startswith("## BODY SENSE unavailable")


def test_a_stale_sense_is_could_not_look_and_never_found_nothing(tmp_path):
    """Aletheia, 2026-12-21: replacing this branch with `return None` left every test green, so the promise the
    feature is built on (could-not-look is never found-nothing) was unpinned. A sensor that can only hand back a
    reading stamped two hours ago leaves the history stale after the look; the answer must be the unavailable line."""
    path = tmp_path / "readings.jsonl"
    out = bm.surface(
        now=NOW,
        path=path,
        standing_path=tmp_path / "standing.json",
        tags_path=tmp_path / "t.json",
        take=lambda now: _reading(now - 2 * HOUR),
    )
    assert out is not None, "a stale history was read as an all-clear"
    assert out.startswith("## BODY SENSE unavailable")
    assert "not an all-clear" in out


# -- the reuse rule and its boundaries ---------------------------------------------------------------


def test_a_reading_nine_minutes_old_is_reused(tmp_path):
    assert (
        _surface(tmp_path, _flat() + [_reading(NOW - 9 * 60)]) is None
    )  # _never_called would raise


def test_a_reading_eleven_minutes_old_is_replaced(tmp_path):
    calls = []

    def take(now):
        calls.append(now)
        return _reading(now)

    _surface(tmp_path, _flat() + [_reading(NOW - 11 * 60)], take=take)
    assert calls == [NOW], "an old reading must be replaced, exactly once"


def test_a_reading_stamped_in_the_future_is_not_fresh(tmp_path):
    """A clock that went backwards: age is negative. It must be replaced, not trusted as the newest."""
    calls = []

    def take(now):
        calls.append(now)
        return _reading(now)

    _surface(tmp_path, _flat() + [_reading(NOW + 30 * 60)], take=take)
    assert calls == [NOW]


def test_no_history_takes_one_reading_and_keeps_it(tmp_path):
    path = tmp_path / "readings.jsonl"
    out = bm.surface(
        now=NOW,
        path=path,
        standing_path=tmp_path / "standing.json",
        tags_path=tmp_path / "t.json",
        take=lambda now: _reading(now),
    )
    assert out is None  # a single healthy reading says nothing
    assert len(bm.load_readings(path)) == 1, (
        "the reading must be remembered, or a climb never has a past"
    )


# -- escalation: a signal that never grows is wallpaper ---------------------------------------------


def test_the_same_warning_speaks_louder_the_longer_it_stands(tmp_path):
    path = _history(tmp_path, _rising() + [_reading(NOW - 60, gap=4.6)])
    standing = tmp_path / "standing.json"
    lines = []
    for _ in range(10):
        lines.append(
            bm.surface(
                now=NOW,
                path=path,
                standing_path=standing,
                tags_path=tmp_path / "t.json",
                take=_never_called,
            )
        )
    assert all(lines)
    assert "has stood for" not in lines[0] and "STILL STANDING" not in lines[0]
    assert "has stood for 3 turns" in lines[2] and "STILL STANDING" not in lines[2]
    assert "STILL STANDING after 10 turns" in lines[9]
    assert len({lines[0], lines[2], lines[9]}) == 3, (
        "three different sentences for turns 1, 3 and 10"
    )


def test_a_cleared_warning_starts_again_from_one(tmp_path):
    standing = tmp_path / "standing.json"
    sick = _history(tmp_path, _rising() + [_reading(NOW - 60, gap=4.6)])
    for _ in range(4):
        bm.surface(
            now=NOW,
            path=sick,
            standing_path=standing,
            tags_path=tmp_path / "t.json",
            take=_never_called,
        )
    assert json.loads(standing.read_text(encoding="utf-8"))["count"] == 4
    healthy = tmp_path / "healthy.jsonl"
    healthy.write_text("", encoding="utf-8")
    for r in _flat() + [_reading(NOW - 60)]:
        bm.append_reading(r, healthy)
    assert (
        bm.surface(
            now=NOW,
            path=healthy,
            standing_path=standing,
            tags_path=tmp_path / "t.json",
            take=_never_called,
        )
        is None
    )
    first_again = bm.surface(
        now=NOW,
        path=sick,
        standing_path=standing,
        tags_path=tmp_path / "t.json",
        take=_never_called,
    )
    assert first_again is not None and "has stood for" not in first_again


def test_a_different_kind_of_warning_does_not_inherit_the_count(tmp_path):
    standing = tmp_path / "standing.json"
    gap = _history(tmp_path, _rising() + [_reading(NOW - 60, gap=4.6)])
    for _ in range(4):
        bm.surface(
            now=NOW,
            path=gap,
            standing_path=standing,
            tags_path=tmp_path / "t.json",
            take=_never_called,
        )
    pool = tmp_path / "pool.jsonl"
    pool.write_text("", encoding="utf-8")
    for r in _flat() + [_reading(NOW - 60, nonpaged=2.6)]:
        bm.append_reading(r, pool)
    out = bm.surface(
        now=NOW,
        path=pool,
        standing_path=standing,
        tags_path=tmp_path / "t.json",
        take=_never_called,
    )
    assert out is not None and "keeps for drivers" in out
    assert json.loads(standing.read_text(encoding="utf-8"))["count"] == 1


# -- the hook, run the way the table runs it ---------------------------------------------------------


def _children() -> list[str]:
    return [
        c["command"]
        for c in json.loads((REPO / ".claude/hooks/dads_table_children.json").read_text("utf-8"))
    ]


def test_the_hook_is_one_of_the_tables_children():
    """BUILT-BUT-UNWIRED: name the line that calls this. It is this entry, which the table runs on every message."""
    assert "bash .claude/hooks/body-sense-surface.sh" in _children()
    assert (REPO / ".claude/hooks/body-sense-surface.sh").is_file()


def _bash() -> str | None:
    """The bash the house runs hooks under. On Windows a bare `bash` on the PATH can be WSL's, a different
    machine inside this one with its own Python, so the shell that ships beside git is preferred (found the
    hard way: the first run of these tests reported a missing module from inside WSL)."""
    git = shutil.which("git")
    if git:
        beside_git = Path(git).resolve().parent.parent / "bin" / "bash.exe"
        if beside_git.is_file():
            return str(beside_git)
    return shutil.which("bash")


needs_bash = pytest.mark.skipif(_bash() is None, reason="the hook is a bash script")


def test_the_table_files_the_body_sense_on_the_table_and_not_in_the_drawer():
    """THE DELIVERY HALF. The table files every child's output under a heading it does not know as a note
    about me, in the drawer I open only when working. So the heading this module prints and the name the table
    lists must be the same, or the signal is a shelf with a nice sentence on it."""
    table_source = (REPO / ".claude/hooks/dads_table.py").read_text(encoding="utf-8")
    assert f'"{bm.HEADING}"' in table_source, (
        "the table's RELEVANT_SECTIONS does not name the body sense heading"
    )
    assert bm.HEADING == "## BODY SENSE"


@needs_bash
def test_through_the_real_table_the_warning_reaches_me_and_the_drawer_stays_empty_of_it(tmp_path):
    """Plugged in, proven: run Dad's real table (the same script settings.json runs) with the real hook as its
    only child, over a stored history that holds a climbing gap. The warning must be in what the table PRINTS,
    and must not be in the drawer. A control: the same run over a healthy history prints nothing of it."""
    now = time.time()

    def plant(home: Path, gaps: list[float]) -> None:
        store = home / ".divineos"
        store.mkdir(parents=True)
        spans = [3600, 2400, 1200, 60][-len(gaps) :]
        for ts_back, gap in zip(spans, gaps):
            bm.append_reading(
                bm.Reading(
                    ts=now - ts_back,
                    boot_ts=now - 10 * HOUR,
                    total_gb=32.0,
                    available_gb=6.0,
                    programs_gb=10.0,
                    gap_gb=gap,
                    nonpaged_gb=0.8,
                    paged_gb=0.5,
                ),
                store / "body_memory_readings.jsonl",
            )

    def run_table(home: Path):
        kids = home / "children.json"
        kids.write_text(
            json.dumps([{"command": "bash .claude/hooks/body-sense-surface.sh"}]), encoding="utf-8"
        )
        drawer = home / "drawer.md"
        env = dict(os.environ)
        env.update(
            HOME=str(home),
            USERPROFILE=str(home),
            DADS_TABLE_CHILDREN=str(kids),
            DADS_TABLE_DRAWER=str(drawer),
            DADS_TABLE_ROOT=str(REPO),
            DADS_CORPUS=str(home / "corpus.jsonl"),
        )
        shim = home / "shim"
        shim.mkdir(exist_ok=True)
        for name in ("python3", "python"):
            (shim / name).write_text(
                f'#!/bin/bash\nexec "{Path(sys.executable).as_posix()}" "$@"\n',
                encoding="utf-8",
                newline="\n",
            )
            # Linux skips a PATH file that is not marked runnable and takes the system
            # Python, which lacks our packages (CI, 2026-12-25).
            (shim / name).chmod(0o755)
        # The table starts each child through the system shell, and a bare `bash` there can be WSL's. The live
        # house has Git's bash first on its PATH; give the test the same.
        env["PATH"] = os.pathsep.join([str(shim), str(Path(_bash()).parent), env.get("PATH", "")])
        env["PYTHONPATH"] = os.pathsep.join([str(REPO / "src"), env.get("PYTHONPATH", "")]).rstrip(
            os.pathsep
        )
        done = subprocess.run(
            [sys.executable, str(REPO / ".claude/hooks/dads_table.py")],
            cwd=REPO,
            env=env,
            input=json.dumps({"prompt": "how is the machine doing?"}).encode(),
            capture_output=True,
            timeout=120,
        )
        kept = drawer.read_text(encoding="utf-8") if drawer.exists() else ""
        return done.stdout.decode("utf-8", "replace"), kept

    sick = tmp_path / "sick"
    sick.mkdir()
    plant(sick, [3.9, 4.4, 4.6, 5.0][-4:])
    printed, kept = run_table(sick)
    assert "## BODY SENSE (" in printed, printed
    assert "held by no program" in printed
    assert "## BODY SENSE" not in kept, "the warning was filed as a note about me instead of shown"

    well = tmp_path / "well"
    well.mkdir()
    plant(well, [0.5, 0.5, 0.5, 0.5])
    printed_well, kept_well = run_table(well)
    assert "## BODY SENSE" not in printed_well and "BODY SENSE" not in kept_well, (
        "a healthy body must say nothing"
    )


def _run_hook(tmp_path, home_override=None, extra_env=None):
    env = dict(os.environ)
    env.update(extra_env or {})
    home = str(home_override or tmp_path)
    env["HOME"] = home
    env["USERPROFILE"] = home
    # find_divineos_python walks the repo's .venv and then `python3` / `python` on the PATH. A work copy has no
    # .venv, and the first one on this machine's PATH may be an interpreter without divineos' dependencies, so
    # name the interpreter THIS test runs under, exactly as the live house's .venv would be named.
    shim = tmp_path / "shim"
    shim.mkdir(exist_ok=True)
    for name in ("python3", "python"):
        (shim / name).write_text(
            f'#!/bin/bash\nexec "{Path(sys.executable).as_posix()}" "$@"\n',
            encoding="utf-8",
            newline="\n",
        )
    env["PATH"] = str(shim) + os.pathsep + env.get("PATH", "")
    # Run THIS checkout's module, whatever copy is installed: the hook must be tested against the code under test.
    env["PYTHONPATH"] = os.pathsep.join([str(REPO / "src"), env.get("PYTHONPATH", "")]).rstrip(
        os.pathsep
    )
    started = time.monotonic()
    done = subprocess.run(
        [_bash(), ".claude/hooks/body-sense-surface.sh"],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return done, time.monotonic() - started


@needs_bash
def test_the_hook_prints_the_warning_from_a_stored_history_and_is_fast(tmp_path):
    """The reuse path: a stored history with a reading a minute old needs no new look, so the whole hook is
    quick and prints the same measurement the module returns. A temp home keeps it off my real history."""
    now = time.time()
    store = tmp_path / ".divineos"
    store.mkdir()
    readings = [
        bm.Reading(
            ts=now - 3600 + i * 1200,
            boot_ts=now - 10 * HOUR,
            total_gb=32.0,
            available_gb=6.0,
            programs_gb=10.0,
            gap_gb=3.4 + i * 0.5,
            nonpaged_gb=0.8,
            paged_gb=0.5,
        )
        for i in range(3)
    ]
    readings.append(
        bm.Reading(
            ts=now - 60,
            boot_ts=now - 10 * HOUR,
            total_gb=32.0,
            available_gb=6.0,
            programs_gb=10.0,
            gap_gb=4.6,
            nonpaged_gb=0.8,
            paged_gb=0.5,
        )
    )
    for r in readings:
        bm.append_reading(r, store / "body_memory_readings.jsonl")
    done, secs = _run_hook(tmp_path)
    assert done.returncode == 0, done.stderr
    assert done.stdout.startswith("## BODY SENSE ("), done.stdout + done.stderr
    assert "Free memory now: 6.0 of 32.0 GB" in done.stdout
    assert secs < 30, f"the reuse path took {secs:.1f}s"


@needs_bash
@pytest.mark.skipif(sys.platform != "win32", reason="the real sensor reads Windows kernel memory")
def test_the_hook_on_a_clean_home_takes_a_real_reading_and_says_nothing_or_a_measurement(tmp_path):
    """The real sensor, no injected stand-in. A clean home has no history, so the hook takes a reading and
    remembers it. Whatever it prints must never begin with unavailable on a machine that can be read."""
    done, _ = _run_hook(tmp_path)
    assert done.returncode == 0, done.stderr
    assert not done.stdout.startswith("## BODY SENSE unavailable"), done.stdout
    assert (tmp_path / ".divineos" / "body_memory_readings.jsonl").is_file(), (
        "the reading must be kept"
    )


@needs_bash
def test_a_look_that_times_out_is_remembered_and_the_next_message_does_not_pay_for_it_again(
    tmp_path,
):
    """Aletheia, 2026-12-21: a look killed at the wrapper's limit stores nothing, so every following message would
    start the same look and wait the full limit. The look's length is shortened here so the test can make one time
    out (BODY_SENSE_LOOK_SECONDS); the second call, within the retry window, must answer at once and name the reason,
    and a call after the window must look again. The marker clears when a look finishes."""
    home = tmp_path / "home"
    (home / ".divineos").mkdir(parents=True)
    marker = home / ".divineos" / "body_sense_failed_look"

    first, _ = _run_hook(
        tmp_path, home_override=home, extra_env={"BODY_SENSE_LOOK_SECONDS": "0.001"}
    )
    assert first.stdout.startswith("## BODY SENSE unavailable"), first.stdout + first.stderr
    assert "took longer than 0.001 seconds" in first.stdout
    assert marker.is_file(), "the timed-out look was not remembered"

    second, secs = _run_hook(
        tmp_path, home_override=home, extra_env={"BODY_SENSE_LOOK_SECONDS": "0.001"}
    )
    assert "the last look timed out" in second.stdout, second.stdout
    assert "not an all-clear" in second.stdout
    assert secs < 5, f"the second message paid for a look again ({secs:.1f}s)"

    old = (
        time.time() - 600
    )  # a marker older than the retry window is ignored: the look is tried again
    os.utime(marker, (old, old))
    third, _ = _run_hook(tmp_path, home_override=home)
    assert "the last look timed out" not in third.stdout, third.stdout
    assert not marker.exists(), "a look that finished did not clear the marker"


@needs_bash
def test_a_sense_that_cannot_run_says_unavailable_and_not_nothing(tmp_path):
    """Could-not-look: the store folder is a FILE, so writing a reading fails. The hook must say so, loudly."""
    home = tmp_path / "home"
    home.mkdir()
    (home / ".divineos").write_text("this is a file where a folder should be", encoding="utf-8")
    done, _ = _run_hook(tmp_path, home_override=home)
    assert done.returncode == 0, "a hook must never fail the turn"
    assert done.stdout.startswith("## BODY SENSE unavailable"), done.stdout + done.stderr
    assert "not an all-clear" in done.stdout
