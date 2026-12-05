"""Station 6 reads the request's own head from GitHub, never a local copy of its branch.

On 2026-12-04, staging #862, this station refused until I made a local branch named like the
request's, only so it could read a commit time. A bare branch name resolves only when a local
copy exists, so a seat that never checked the branch out cannot read it, and a stale local copy
would read the wrong time. The board always has the request's exact head id from GitHub, so the
station reads that: fetched by id when the local repo lacks it, and None (could not look) when it
cannot be had, never an empty read taken as "no commits".
Design: docs/drafts/station_six_reads_the_requests_own_branch_on_github_draft_2026-12-04.md
(walk-82bcc6f7b37c). These tests use a real origin and a second checkout, so git is the judge.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from divineos.cli.build_flow_commands import _walk_postdates_build
from divineos.core.council_walk import Coverage

COMMIT_TIME = 1_800_000_000


def _git(repo: Path, *args: str, when: int | None = None) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t"}
    env |= {"GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    if when is not None:
        env["GIT_COMMITTER_DATE"] = f"{when} +0000"
        env["GIT_AUTHOR_DATE"] = f"{when} +0000"
    done = subprocess.run(
        ["git", *args], cwd=repo, env=env, check=True, capture_output=True, text=True
    )
    return done.stdout.strip()


def _covered(closed_at: float) -> Coverage:
    return Coverage("covered", walk_id="w", lenses=8, closed_at=closed_at)


class Setup:
    def __init__(self, author: Path, seat: Path, head: str):
        self.author, self.seat, self.head = author, seat, head

    def push_a_newer_commit(self, when: int) -> str:
        (self.author / "c.txt").write_text(str(when))
        _git(self.author, "add", "c.txt")
        _git(self.author, "commit", "-q", "-m", "newer", when=when)
        _git(self.author, "push", "-q", "origin", "feature")
        return _git(self.author, "rev-parse", "HEAD")


@pytest.fixture
def two_checkouts(tmp_path, monkeypatch):
    origin = tmp_path / "origin.git"
    origin.mkdir()
    _git(origin, "init", "-q", "--bare", "-b", "main")
    author = tmp_path / "author"
    author.mkdir()
    _git(author, "init", "-q", "-b", "main")
    (author / "a.txt").write_text("a")
    _git(author, "add", "a.txt")
    _git(author, "commit", "-q", "-m", "base", when=COMMIT_TIME - 1000)
    _git(author, "remote", "add", "origin", str(origin))
    _git(author, "push", "-q", "origin", "main")
    _git(author, "checkout", "-q", "-b", "feature")
    (author / "b.txt").write_text("b")
    _git(author, "add", "b.txt")
    _git(author, "commit", "-q", "-m", "feature work", when=COMMIT_TIME)
    _git(author, "push", "-q", "origin", "feature")
    head = _git(author, "rev-parse", "HEAD")
    # The seat clones once: it gets origin/main and origin/feature, but makes NO local branch
    # named feature, which is exactly the situation that trapped me on #862.
    _git(tmp_path, "clone", "-q", str(origin), "seat")
    seat = tmp_path / "seat"
    monkeypatch.chdir(seat)
    return Setup(author, seat, head)


def test_the_bare_branch_name_cannot_be_read_without_a_local_copy(two_checkouts):
    # CONTROL: the old way. No local branch named feature, so the name resolves to nothing.
    assert _walk_postdates_build("feature", _covered(COMMIT_TIME + 3600)) is None


def test_the_requests_own_head_is_read_with_no_local_copy(two_checkouts):
    fresh = _walk_postdates_build("feature", _covered(COMMIT_TIME + 3600), head=two_checkouts.head)
    assert fresh is True
    stale = _walk_postdates_build("feature", _covered(COMMIT_TIME - 3600), head=two_checkouts.head)
    assert stale is False


def test_a_head_the_local_repo_lacks_is_fetched_by_id_and_its_own_time_is_read(two_checkouts):
    newer_head = two_checkouts.push_a_newer_commit(COMMIT_TIME + 500)
    # The seat has never seen newer_head. A walk closed between the two commits is stale only
    # if the NEWER commit is the one read; reading the old head would call it fresh.
    verdict = _walk_postdates_build("feature", _covered(COMMIT_TIME + 250), head=newer_head)
    assert verdict is False


def test_a_head_that_cannot_be_had_is_could_not_look_never_fresh(two_checkouts):
    bogus = "0123456789abcdef0123456789abcdef01234567"
    assert _walk_postdates_build("feature", _covered(COMMIT_TIME + 3600), head=bogus) is None
