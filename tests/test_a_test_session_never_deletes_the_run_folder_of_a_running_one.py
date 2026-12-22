"""A pytest session's tidy-up never deletes the run folder of a session that is still running.

Found 2026-12-22 after the same test (`test_the_fire_door_opens_in_the_new_words_and_rings_under_the_new_name`)
failed inside the merge test's full run three times across two seats and passed alone each time. The cause: each
session creates `tmp/pytest/run-<its pid>` and, at start, removes every older `run-*` folder except the three
newest by modified time. A long run's top folder keeps its OLD modified time (nothing is added directly inside
it while the tests work in subfolders), so when three more sessions start in the same work copy (the merge test
starts some of its own) the long run's folder is the fourth-newest and is deleted under it. The next test to
write there found no folder; the writer swallowed the error, so all that showed was a missing file.

The folder name carries the process number, so the tidy-up can ask whether that process is still alive.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

from divineos.core import body_awareness as ba
from divineos.core.subprocess_jobs import _pid_alive


def _a_pid_nothing_runs_under() -> int:
    candidate = 4_000_000
    while _pid_alive(candidate):
        candidate += 1
    return candidate


def _make_run(base: Path, pid: int, age_seconds: float) -> Path:
    run = base / f"run-{pid}"
    run.mkdir(parents=True)
    stamp = time.time() - age_seconds
    os.utime(run, (stamp, stamp))
    return run


def test_a_folder_whose_process_is_still_running_is_never_listed_for_removal(tmp_path):
    live = _make_run(tmp_path, os.getpid(), age_seconds=3600)  # the oldest of all
    dead = [
        _make_run(tmp_path, _a_pid_nothing_runs_under() + i, age_seconds=60 * i) for i in range(4)
    ]
    stale = ba.stale_pytest_run_dirs(tmp_path, keep_recent=3)
    assert live not in stale
    assert live.exists()
    assert set(stale) <= set(dead)


def test_old_folders_of_finished_sessions_are_still_listed_so_the_disk_does_not_fill(tmp_path):
    base = _a_pid_nothing_runs_under()
    runs = [_make_run(tmp_path, base + i, age_seconds=100 * (i + 1)) for i in range(6)]
    stale = ba.stale_pytest_run_dirs(tmp_path, keep_recent=3)
    assert sorted(stale) == sorted(runs[3:])  # the three newest are kept, the three oldest go


def test_a_folder_with_no_process_number_in_its_name_is_judged_by_age_alone(tmp_path):
    odd = tmp_path / "run-latest"
    odd.mkdir()
    old = time.time() - 9999
    os.utime(odd, (old, old))
    base = _a_pid_nothing_runs_under()
    for i in range(3):
        _make_run(tmp_path, base + i, age_seconds=10 + i)
    assert odd in ba.stale_pytest_run_dirs(tmp_path, keep_recent=3)


def _the_conftest_with_its_other_start_up_work_switched_off(monkeypatch):
    """Load tests/conftest.py as a module and silence the two checks that need a real session, so the tidy-up
    block of ``pytest_configure`` can be driven with a stand-in config."""
    import importlib.util
    from types import SimpleNamespace

    spec = importlib.util.spec_from_file_location(
        "_the_conftest_under_test", Path(__file__).with_name("conftest.py")
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "_verify_divineos_import_path", lambda config: None)
    monkeypatch.setattr(module, "_warm_the_embedding_library", lambda config: None)
    config = SimpleNamespace(
        option=SimpleNamespace(basetemp=None, maxprocesses=None),
        pluginmanager=SimpleNamespace(hasplugin=lambda name: False),
    )
    return module, config


def test_the_session_start_up_calls_the_shared_tidy_up_with_the_run_folder_of_this_work_copy(
    monkeypatch,
):
    """Pins the call itself (Aletheia removed it in #933 and every test still passed)."""
    module, config = _the_conftest_with_its_other_start_up_work_switched_off(monkeypatch)
    seen = []
    monkeypatch.setattr(
        ba,
        "remove_stale_pytest_runs",
        lambda folder, keep_recent=3: seen.append((folder, keep_recent)),
    )
    module.pytest_configure(config)
    assert len(seen) == 1
    folder, keep_recent = seen[0]
    assert folder.parts[-2:] == ("tmp", "pytest") and keep_recent == 3
    assert Path(config.option.basetemp).name == f"run-{os.getpid()}"


def test_a_broken_tidy_up_is_said_aloud_and_never_stops_the_session(monkeypatch, capsys):
    """An older or broken helper must cost a warning, not every session in the work copy (Aletheia, #933)."""
    module, config = _the_conftest_with_its_other_start_up_work_switched_off(monkeypatch)

    def broken(folder, keep_recent=3):
        raise RuntimeError("the helper is broken")

    monkeypatch.setattr(ba, "remove_stale_pytest_runs", broken)
    module.pytest_configure(config)  # must not raise
    said = capsys.readouterr().err
    assert "could not tidy old pytest run folders" in said and "RuntimeError" in said
    assert config.option.basetemp is not None  # start-up finished its real work


def test_the_real_deleter_spares_a_live_process_and_removes_a_finished_one(tmp_path):
    """With a real process: a sleeper owns the oldest run folder, four newer folders belong to finished sessions,
    and the start-up deleter keeps the sleeper's folder. It also removes the finished ones past the newest three, so
    the disk still gets tidied. (The first draft of this test started four real pytest sessions in the work copy;
    they each warm the embedder and the test timed out, so the same situation is built with folders instead.)"""
    sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
    try:
        mine = tmp_path / f"run-{sleeper.pid}"
        mine.mkdir()
        (mine / "marker.txt").write_text("still running", encoding="utf-8")
        old = time.time() - 3600
        os.utime(mine, (old, old))
        base = _a_pid_nothing_runs_under()
        finished = [_make_run(tmp_path, base + i, age_seconds=10 * (i + 1)) for i in range(4)]
        removed = ba.remove_stale_pytest_runs(tmp_path, keep_recent=3)
        assert sleeper.poll() is None, (
            "the sleeper must still be running for this to prove anything"
        )
        assert mine.exists() and (mine / "marker.txt").exists()
        assert removed == 1 and not finished[3].exists()  # the oldest finished one went
        assert all(f.exists() for f in finished[:3])
    finally:
        sleeper.kill()
        sleeper.wait()
