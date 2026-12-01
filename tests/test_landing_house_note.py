"""The landing board's "in my tree" note (src/divineos/cli/landing_commands.py).

Piece two of the push door: beside each open request, say whether its changes are already in my own live tree.
Draft: docs/drafts/the_landing_board_shows_what_is_carried_in_my_tree_draft_2026-12-01.md (walked as walk-4c838201f719).

Pinned, in a real temporary git repository so the real git commands run:
  * the note is read at the request's own pushed head (its sha), never at a branch name that may be stale;
  * a head git cannot find on this machine reads "could not look", never carried;
  * a request with no head at all also reads "could not look";
  * the printed line keeps the auditor state and adds the note after it, so nothing already shown is lost.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from divineos.cli.landing_commands import house_note_for_pr, house_notes_for_prs, landing_line
from divineos.core.landing_status import CONFIRMED, Status


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def _commit(repo: Path, rel: str, text: str, msg: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    _git(repo, "add", rel)
    _git(repo, "commit", "-q", "-m", msg)


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.email", "t@example.com")
    _git(r, "config", "user.name", "t")
    _git(r, "config", "commit.gpgsign", "false")
    _commit(r, "README.md", "hello\n", "base")
    return r


def test_the_note_is_read_at_the_requests_own_pushed_head(repo):
    _git(repo, "switch", "-q", "-c", "feature", "main")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    head = _git(repo, "rev-parse", "HEAD")
    _git(repo, "switch", "-q", "main")
    pr = {"number": 7, "headRefName": "feature", "headRefOid": head}
    assert house_note_for_pr(pr, repo, live="main", base="main") == "1 of 1 change not in my tree"


def test_a_head_that_is_not_on_this_machine_reads_could_not_look(repo):
    pr = {
        "number": 8,
        "headRefName": "far-away",
        "headRefOid": "0123456789abcdef0123456789abcdef01234567",
    }
    assert house_note_for_pr(pr, repo, live="main", base="main") == "could not look"


def test_a_request_with_no_head_reads_could_not_look_not_carried(repo):
    pr = {"number": 9, "headRefName": "headless"}
    assert house_note_for_pr(pr, repo, live="main", base="main") == "could not look"


def test_the_notes_for_a_whole_pile_come_back_keyed_by_request_whatever_the_order(repo):
    """The pile is read several at a time to keep the board fast (eighty requests took about a minute one
    after another); each request still gets its own note, keyed by number."""
    _git(repo, "switch", "-q", "-c", "one", "main")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    head_one = _git(repo, "rev-parse", "HEAD")
    _git(repo, "switch", "-q", "-c", "two", "main")
    _commit(repo, "docs/a.md", "words\n", "a doc")
    head_two = _git(repo, "rev-parse", "HEAD")
    _git(repo, "switch", "-q", "main")
    prs = [
        {"number": 1, "headRefName": "one", "headRefOid": head_one},
        {"number": 2, "headRefName": "two", "headRefOid": head_two},
        {"number": 3, "headRefName": "headless"},
    ]
    notes = house_notes_for_prs(prs, repo, live="main", base="main")
    assert notes == {
        1: "1 of 1 change not in my tree",
        2: "docs only, nothing to run",
        3: "could not look",
    }


def test_the_line_keeps_the_auditor_state_and_adds_the_note_after_it():
    pr = {"number": 890, "headRefName": "aria/a-missing-shelf"}
    status = Status(
        CONFIRMED, "she confirmed this head; still held by 5-test", "clear what is held"
    )
    line = landing_line(pr, status, "3 of 5 changes not in my tree")
    assert "#890" in line
    assert "she confirmed this head; still held by 5-test" in line
    assert line.endswith("| 3 of 5 changes not in my tree")
