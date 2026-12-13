"""The board feeds station 5 the dark list at the request's MERGE-BASE, never at today's main.

Found 2026-12-03 (Breaker, walk-6329ff975383): reading the whole board from a clean worktree at main, 65 of 81
requests were held on the same single surface, `memory_journal`. On #772 the three trees read: main 0 dark, its
merge-base 1 (`memory_journal`), its head 1. #772 added nothing dark; the surface was already unwired when it was cut and
main wired it since. `_dark_on_both_trees` compared the head with current main, so every request cut from an older main
was charged for a hole main had already closed, and a door built on that board would have refused four requests in five.

The station's own logic is already pinned (test_station_five_blames_only_new_darkness.py): dark on both is not
blamed, a deleted caller is caught, a new surface is caught, an unreadable list cannot check. This file pins what feeds
it. Aria's conditions (her letter, 2:30 PM): a live positive control asserted to exist before the zeros are trusted,
and an unreadable base that refuses instead of quietly falling back to main.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from divineos.cli import build_flow_commands as bfc
from divineos.core.build_flow import Status, check_test_station

PATHS = ["src/divineos/core/thing.py", "tests/test_thing.py"]


def _git(repo: Path, *args: str) -> str:
    run = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return run.stdout.strip()


@pytest.fixture
def old_base_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """A real repo: a base commit, a feature branch cut from it, and a trunk that has moved on since."""
    _git(tmp_path, "init", "-q", "-b", "trunk")
    (tmp_path / "a.txt").write_text("base")
    _git(tmp_path, "add", "a.txt")
    _git(tmp_path, "commit", "-q", "-m", "base")
    base = _git(tmp_path, "rev-parse", "HEAD")
    _git(tmp_path, "checkout", "-q", "-b", "feature")
    (tmp_path / "f.txt").write_text("feature")
    _git(tmp_path, "add", "f.txt")
    _git(tmp_path, "commit", "-q", "-m", "feature")
    head = _git(tmp_path, "rev-parse", "HEAD")
    _git(tmp_path, "checkout", "-q", "trunk")
    (tmp_path / "m.txt").write_text("main moved")
    _git(tmp_path, "add", "m.txt")
    _git(tmp_path, "commit", "-q", "-m", "main moved on")
    main = _git(tmp_path, "rev-parse", "HEAD")
    _git(tmp_path, "update-ref", "refs/remotes/origin/main", main)
    monkeypatch.chdir(tmp_path)
    return {"base": base, "head": head, "main": main}


def test_the_board_reads_the_merge_base_and_not_todays_main(old_base_repo, monkeypatch):
    """The #772 shape, on a real merge-base: dark at the base and at the head, wired on main since."""
    shas = old_base_repo
    read: list[str] = []
    answers = {shas["head"]: ["memory_journal"], shas["base"]: ["memory_journal"], shas["main"]: []}

    def spy(repo, sha, cache_dir, *, from_this_house=False):
        read.append(sha)
        return answers[sha]

    monkeypatch.setattr(bfc, "dark_at", spy)
    head_dark, base_dark = bfc._dark_on_both_trees(shas["head"], head_from_house=True)

    assert shas["base"] in read, "the merge-base was never read"
    assert shas["main"] not in read, "today's main was read: the question that blamed 65 requests"
    assert head_dark == ["memory_journal"] and base_dark == ["memory_journal"]
    assert check_test_station(PATHS, head_dark, base_dark).status is Status.SATISFIED


def test_a_request_that_really_makes_a_surface_dark_still_reads_held(monkeypatch):
    """The live positive control. A dead control and a blind probe return the same value, so the control is
    asserted to exist in the state the station reads before any zero elsewhere is trusted.

    What this control proves, and what it does not (Aria's cold read): `_git_out` and `dark_at` are stubbed
    here, so it proves the STATION'S LOGIC on what it is fed (a request that makes a surface dark is held), not
    that the probe finds real darkness in a real tree. The merge-base half is proven against a real throwaway
    repository in the first test of this file; the probe's own reading of a tree is pinned elsewhere."""
    answers = {"househead": ["fresh_surface"], "basesha": []}
    monkeypatch.setattr(
        bfc,
        "_git_out",
        lambda args: {"merge-base": "basesha", "rev-parse": "mainsha"}.get(args[0], "ok"),
    )
    monkeypatch.setattr(
        bfc, "dark_at", lambda repo, sha, cache_dir, *, from_this_house=False: answers[sha]
    )

    head_dark, base_dark = bfc._dark_on_both_trees("househead", head_from_house=True)
    assert head_dark == ["fresh_surface"] and base_dark == [], (
        "the control is not in the state the probe reads"
    )

    result = check_test_station(PATHS, head_dark, base_dark)
    assert result.status is Status.MISSING
    assert "fresh_surface" in result.detail


def test_an_unreadable_merge_base_is_could_not_check_and_never_falls_back_to_main(monkeypatch):
    read: list[str] = []

    def git_out(args):
        if args[0] == "merge-base":
            return None
        return "mainsha" if args[0] == "rev-parse" else "ok"

    def spy(repo, sha, cache_dir, *, from_this_house=False):
        read.append(sha)
        return []

    monkeypatch.setattr(bfc, "_git_out", git_out)
    monkeypatch.setattr(bfc, "dark_at", spy)

    head_dark, base_dark = bfc._dark_on_both_trees("househead", head_from_house=True)
    assert base_dark is None
    assert "mainsha" not in read, "it fell back to today's main"
    assert check_test_station(PATHS, head_dark, base_dark).status is Status.CANNOT_CHECK
