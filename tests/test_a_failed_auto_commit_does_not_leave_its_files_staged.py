"""A failed work-in-progress commit must not leave its own files staged.

The next auto-commit refuses when it sees a staged index ("mid-commit"), so a
failed commit that leaves its own `git add` behind makes every later
checkpoint refuse too: the first failure becomes a permanent stall.

Real git, real throwaway repo, no mocks of the thing under test.
"""

import subprocess
from pathlib import Path

from divineos.core.auto_commit import _commit_work_in_progress, _detect_staged_index


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    ).stdout


def _make_repo(tmp_path: Path, hook_exit: int) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@example.com")
    _git(repo, "config", "user.name", "t")
    (repo / "seed.txt").write_text("seed\n")
    _git(repo, "add", "seed.txt")
    _git(repo, "commit", "-q", "-m", "seed")
    hook = repo / ".git" / "hooks" / "pre-commit"
    hook.write_text(f"#!/bin/sh\necho 'gate says no' >&2\nexit {hook_exit}\n")
    hook.chmod(0o755)
    (repo / "work.txt").write_text("unfinished\n")
    return repo


def test_positive_control_a_passing_commit_leaves_a_clean_index(tmp_path):
    repo = _make_repo(tmp_path, hook_exit=0)
    assert _commit_work_in_progress(repo, ["work.txt"], "test") is True
    assert _git(repo, "diff", "--cached", "--name-only").strip() == ""
    assert _detect_staged_index(repo) is False


def test_a_refused_commit_unstages_exactly_what_it_staged(tmp_path):
    repo = _make_repo(tmp_path, hook_exit=1)
    assert _commit_work_in_progress(repo, ["work.txt"], "test") is False
    assert _git(repo, "diff", "--cached", "--name-only").strip() == ""
    assert _detect_staged_index(repo) is False
    # unstaging never discards work: the file is still on disk
    assert (repo / "work.txt").read_text() == "unfinished\n"


def test_a_refused_commit_leaves_the_occupants_own_staged_file_alone(tmp_path):
    repo = _make_repo(tmp_path, hook_exit=1)
    (repo / "mine.txt").write_text("composing\n")
    _git(repo, "add", "mine.txt")
    _commit_work_in_progress(repo, ["work.txt"], "test")
    assert _git(repo, "diff", "--cached", "--name-only").split() == ["mine.txt"]
