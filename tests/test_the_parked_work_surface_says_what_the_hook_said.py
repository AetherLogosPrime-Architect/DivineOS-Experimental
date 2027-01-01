"""The parked-work line moved from a shell hook to a router surface and lost nothing (2026-12-05).

`parked-work-must-not-be-invisible.sh` is pure information: it says, once, when a change-set was parked in a stash in the
last hour, and is silent otherwise. Decided 2026-11-17 to become a router surface. These run the REAL old script and the
new function against the same real repository and compare what each says (the way golden files proved the letter mirror),
and they include the cases where it must speak, since a surface that never speaks would pass every silence test
(Yudkowsky, walk-185917f6c9c8). Nothing here mocks git.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import pytest

from divineos.core import hook_surfaces, parked_work
from divineos.core.hook_router import registered
from tests._bash_resolver import bash_executable

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / ".claude" / "hooks" / "parked-work-must-not-be-invisible.sh"
BASH = bash_executable()


def _git(repo: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=60,
        env={**os.environ, **(env or {})},
    )


def _repo(tmp: str) -> Path:
    repo = Path(tmp) / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@example.invalid")
    _git(repo, "config", "user.name", "Test")
    (repo / "seed.txt").write_text("seed", encoding="utf-8")
    _git(repo, "add", "seed.txt")
    _git(repo, "commit", "-q", "-m", "seed")
    assert _git(repo, "rev-parse", "HEAD").returncode == 0, "the fixture repo is not real"
    return repo


def _park(repo: Path, name: str, days_ago: float = 0.0) -> None:
    (repo / name).write_text("work in progress\n", encoding="utf-8")
    _git(repo, "add", name)
    when = int(time.time() - days_ago * 86400)
    res = _git(
        repo,
        "stash",
        "push",
        "-m",
        name,
        env={"GIT_COMMITTER_DATE": f"{when} +0000", "GIT_AUTHOR_DATE": f"{when} +0000"},
    )
    assert res.returncode == 0, f"the fixture parked nothing: {res.stderr}"


def _hook_says(repo: Path, now: float) -> str:
    if BASH is None:
        pytest.fail("no bash could run the old hook, so the comparison tested nothing")
    proc = subprocess.run(
        [BASH, str(HOOK)],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=repo,
        input="",
        env={**os.environ, "PARKED_WORK_SINCE_EPOCH": str(int(now - parked_work.RECENT_SECONDS))},
    )
    assert proc.returncode == 0
    return proc.stdout


def _lines(text: str | None) -> list[str]:
    return [line.rstrip() for line in (text or "").strip().splitlines()]


def test_nothing_parked_is_silent_in_both() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = _repo(tmp)
        now = time.time()
        assert parked_work.news(repo, now=now) is None
        assert _lines(_hook_says(repo, now)) == []


def test_an_old_pile_alone_is_silent_in_both() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = _repo(tmp)
        _park(repo, "old_a.txt", days_ago=2)
        _park(repo, "old_b.txt", days_ago=2)
        now = time.time()
        assert parked_work.news(repo, now=now) is None
        assert _lines(_hook_says(repo, now)) == []


def test_a_fresh_stash_is_spoken_about_and_matches_the_hook_word_for_word() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = _repo(tmp)
        _park(repo, "old_a.txt", days_ago=2)
        _park(repo, "old_b.txt", days_ago=2)
        _park(repo, "new_one.txt")
        now = time.time()
        said = parked_work.news(repo, now=now)
        assert said is not None, "a fresh stash produced no line, so the surface can never speak"
        assert "That makes 3 parked change-sets here, 1 from this stretch." in said
        assert _lines(said) == _lines(_hook_says(repo, now))


def test_a_single_fresh_stash_says_it_is_the_only_one() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = _repo(tmp)
        _park(repo, "only.txt")
        now = time.time()
        said = parked_work.news(repo, now=now)
        assert said is not None and "This is the only parked change-set in this repository." in said
        assert _lines(said) == _lines(_hook_says(repo, now))


def test_the_oldest_is_named_only_after_thirty_days() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = _repo(tmp)
        _park(repo, "ancient.txt", days_ago=45)
        _park(repo, "new_one.txt")
        now = time.time()
        said = parked_work.news(repo, now=now)
        assert said is not None and "The oldest has waited 45 days" in said
        assert _lines(said) == _lines(_hook_says(repo, now))
        _git(repo, "stash", "drop", "stash@{1}")
        again = parked_work.news(repo, now=now)
        assert again is not None and "has waited" not in again


def test_outside_a_repository_git_cannot_say_so_the_note_says_it_could_not_look() -> None:
    # Changed 2026-12-06 (Aria's "silence is not the same as none"): git failing used to read as "nothing parked".
    # Now `news` raises, and the SURFACE (which never hands it a non-repository: it finds the repo root first) turns
    # that into could-not-run. The surface test below keeps the quiet answer for a path that is no repository.
    with tempfile.TemporaryDirectory() as tmp:
        plain = Path(tmp) / "not_a_repo"
        plain.mkdir()
        with pytest.raises(parked_work.StashUnreadable):
            parked_work.news(plain)


def test_a_git_that_cannot_run_is_could_not_run_never_nothing_parked(monkeypatch) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = _repo(tmp)
        _park(repo, "new_one.txt")
        control = hook_surfaces.parked_work_surface({"cwd": str(repo)})
        assert control.state == "spoke", (
            "the control must speak, or this test could pass for a surface that never does"
        )

        def cannot_run(*args, **kwargs):
            raise FileNotFoundError("git")

        monkeypatch.setattr(parked_work.subprocess, "run", cannot_run)
        out = hook_surfaces.parked_work_surface({"cwd": str(repo)})
        assert out.state == "could-not-run", f"git could not run and the note said {out.state!r}"
        assert out.error and "could not run" in out.error and not out.refused


def test_a_git_that_ran_and_failed_is_could_not_run_too(monkeypatch) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = _repo(tmp)
        real_run = parked_work.subprocess.run

        def fails(cmd, **kwargs):
            done = real_run(cmd, **kwargs)
            done.returncode = 128
            return done

        monkeypatch.setattr(parked_work.subprocess, "run", fails)
        out = hook_surfaces.parked_work_surface({"cwd": str(repo)})
        assert out.state == "could-not-run"


def test_the_surface_speaks_with_a_fresh_stash_and_says_nothing_otherwise() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = _repo(tmp)
        quiet = hook_surfaces.parked_work_surface({"cwd": str(repo)})
        assert quiet.state == "nothing-to-say" and quiet.output == "" and not quiet.refused
        _park(repo, "new_one.txt")
        loud = hook_surfaces.parked_work_surface({"cwd": str(repo)})
        assert loud.state == "spoke" and "PARKED WORK JUST GREW" in loud.output
        assert not loud.refused, "this surface only says things; it never blocks"


def test_the_surface_is_silent_outside_any_repository() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        plain = Path(tmp) / "not_a_repo"
        plain.mkdir()
        out = hook_surfaces.parked_work_surface({"cwd": str(plain)})
        assert out.state == "nothing-to-say" and out.error is None


def test_the_old_hook_is_not_registered_and_the_surface_is() -> None:
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    commands = [h["command"] for g in settings["hooks"]["Stop"] for h in g["hooks"]]
    assert not any("parked-work-must-not-be-invisible" in c for c in commands), (
        "the message would be said twice: once by the old hook and once by the router"
    )
    hook_surfaces.install()
    assert "parked_work" in registered("Stop")
