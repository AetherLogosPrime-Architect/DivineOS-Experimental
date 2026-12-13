"""Tests for scripts/check_branch_freshness.sh.

Builds a temp upstream + clone, then exercises the script against
synthesized branch states (fresh, behind, ahead, on-base, detached).
No mocking of subprocess — the whole point of the script is to actually
call git.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from _git_test_helpers import safe_git_init

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "check_branch_freshness.sh"


def _resolve_bash() -> str | None:
    """Find a real bash on the system.

    On Windows, ``shutil.which('bash')`` may return either the WSL
    stub at ``C:\\Windows\\System32\\bash.exe`` (which only works if a
    Linux distro is installed) or Git Bash. The WSL stub emits UTF-16
    error output and exit 1 when no distro exists — we want Git Bash.
    Prefer Git Bash explicitly on Windows; fall back to ``which``.
    """
    if sys.platform == "win32":
        for candidate in (
            r"C:\Program Files\Git\usr\bin\bash.EXE",
            r"C:\Program Files\Git\bin\bash.exe",
            r"C:\Program Files (x86)\Git\usr\bin\bash.EXE",
        ):
            if Path(candidate).is_file():
                return candidate
    return shutil.which("bash")


_BASH = _resolve_bash()
_pytestmark_bash = pytest.mark.skipif(_BASH is None, reason="no usable bash interpreter found")


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=check,
        encoding="utf-8",
        errors="replace",
    )


def _commit(repo: Path, message: str) -> None:
    """Make a commit so each branch has distinct content."""
    name_safe = "".join(c if c.isalnum() else "_" for c in message)[:30] or "f"
    fname = repo / f"f-{name_safe}-{abs(hash(message)) % 10**8}.txt"
    fname.write_text(message, encoding="utf-8")
    _git(repo, "add", str(fname.name))
    _git(repo, "commit", "-m", message)


@pytest.fixture
def repo() -> Path:
    """Build a tmp upstream-bare + clone with main branched off."""
    base_tmp = Path(tempfile.mkdtemp())
    upstream = base_tmp / "upstream.git"
    safe_git_init(upstream, "--bare", "--initial-branch=main")

    work = base_tmp / "work"
    safe_git_init(work, "--initial-branch=main")
    _git(work, "config", "user.email", "test@example.com")
    _git(work, "config", "user.name", "test")
    _git(work, "remote", "add", "origin", str(upstream))
    _commit(work, "initial main")
    _git(work, "push", "-u", "origin", "main")

    yield work

    # Best-effort cleanup. Windows may hold file locks briefly.
    shutil.rmtree(base_tmp, ignore_errors=True)


def _run_script(repo: Path) -> subprocess.CompletedProcess:
    """Invoke the freshness-check script in `repo`. Returns the process.

    Aether 2026-05-19: scrubs DIVINEOS_SKIP_FRESHNESS_CHECK from the
    inherited env so the test is hermetic. The 3 gate-behavior tests
    (test_stale_branch_blocked, test_no_remote_returns_infra_error,
    test_message_mentions_claim_for_traceability) previously failed
    when the caller's shell had the bypass set — the env-var leaked
    through subprocess.run's default env-inheritance and made the
    gate skip when it should have blocked. test_skip_env_var_bypasses_check
    builds its own env explicitly so it isn't affected by this scrub.
    """
    env = os.environ.copy()
    env.pop("DIVINEOS_SKIP_FRESHNESS_CHECK", None)
    cmd = [_BASH, str(SCRIPT), "origin", "main"]
    return subprocess.run(
        cmd,
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )


def test_fresh_branch_passes(repo: Path):
    """Branch off current main, no upstream advance — exit 0."""
    _git(repo, "checkout", "-b", "claude/fresh")
    _commit(repo, "feature work")
    result = _run_script(repo)
    assert result.returncode == 0, result.stderr


def _commit_file(repo: Path, name: str, content: str, message: str) -> None:
    """Commit one NAMED file, so a test can make two sides touch the same file or different ones."""
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    _git(repo, "add", name)
    _git(repo, "commit", "-m", message)


def _main_moves(repo: Path, name: str, content: str, message: str) -> None:
    """Main advances on the upstream side, then we are back on the branch we were on."""
    here = _git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _git(repo, "checkout", "main")
    _commit_file(repo, name, content, message)
    _git(repo, "push", "origin", "main")
    _git(repo, "checkout", here)


def _main_has(repo: Path, name: str, content: str) -> None:
    """A file already on main (and pushed) before any branch is cut."""
    _commit_file(repo, name, content, f"add {name}")
    _git(repo, "push", "origin", "main")


def test_stale_branch_blocked(repo: Path):
    """The silent-revert precondition (claim d3baec5a): main changed a file the branch ALSO changes.

    Changed 2026-12-13 (Aria, with Aether): this test used to move main in a DIFFERENT file and expect a
    block, which pinned the old blunt rule (any number of commits behind). A branch cannot undo main's
    change to a file it never touches, so the precondition is the shared file, and that is what blocks now.
    """
    _main_has(repo, "shared.txt", "one\n")
    _git(repo, "checkout", "-b", "claude/stale-feature")
    _commit_file(repo, "shared.txt", "branch version\n", "branch edits the shared file")
    _main_moves(repo, "shared.txt", "main version\n", "main edits the shared file")
    result = _run_script(repo)
    assert result.returncode == 1, (
        f"expected stale branch to be blocked\nstdout={result.stdout}\nstderr={result.stderr}"
    )
    # Error message must explain the situation.
    assert "stale" in result.stderr.lower() or "behind" in result.stderr.lower()
    assert "rebase" in result.stderr.lower()


def test_branch_at_main_parity_passes(repo: Path):
    """Branch with main as ancestor, zero commits ahead — still fine."""
    _git(repo, "checkout", "-b", "claude/parity")
    # No commits — branch tip == origin/main tip; ancestor relation holds.
    result = _run_script(repo)
    assert result.returncode == 0, result.stderr


def test_main_branch_skipped(repo: Path):
    """Pushing main itself is not a stale-branch case — exit 0."""
    _git(repo, "checkout", "main")
    result = _run_script(repo)
    assert result.returncode == 0, result.stderr


def test_skip_env_var_bypasses_check(repo: Path):
    """DIVINEOS_SKIP_FRESHNESS_CHECK=1 escape hatch."""
    _main_has(repo, "shared.txt", "one\n")
    _git(repo, "checkout", "-b", "claude/stale-feature")
    _commit_file(repo, "shared.txt", "branch version\n", "branch edits the shared file")
    _main_moves(repo, "shared.txt", "main version\n", "main edits the shared file")

    env = os.environ.copy()
    env["DIVINEOS_SKIP_FRESHNESS_CHECK"] = "1"
    cmd = [_BASH, str(SCRIPT), "origin", "main"]
    result = subprocess.run(
        cmd,
        cwd=repo,
        capture_output=True,
        text=True,
        env=env,
        encoding="utf-8",
        errors="replace",
    )
    assert result.returncode == 0, result.stderr
    assert "skipping" in result.stdout.lower()


def test_no_remote_returns_infra_error(repo: Path):
    """Missing remote → exit 2 (infra error, hook fails open)."""
    _git(repo, "checkout", "-b", "claude/feature")
    _git(repo, "remote", "remove", "origin")
    result = _run_script(repo)
    assert result.returncode == 2, result.stderr


def test_message_mentions_claim_for_traceability(repo: Path):
    """The error explains WHY (silent-revert pattern, claim d3baec5a)."""
    _main_has(repo, "shared.txt", "one\n")
    _git(repo, "checkout", "-b", "claude/stale")
    _commit_file(repo, "shared.txt", "branch version\n", "branch edits the shared file")
    _main_moves(repo, "shared.txt", "main version\n", "main edits the shared file")
    result = _run_script(repo)
    assert result.returncode == 1
    # The forensic pointer matters — readers debugging the hook later
    # need a thread to pull on, not just "BLOCKED."
    assert "d3baec5a" in result.stderr or "silent-revert" in result.stderr


# --- 2026-12-13 (Aria, with Aether, Dad's word): behind main is only a problem where main touched a file
# --- the branch also touches. Measured the night before: of five pieces 15 to 26 commits behind, four
# --- shared NO file with what main had changed and one shared a single file; the old rule made each wait
# --- for a join and a ten-minute test run that found nothing.


def test_a_branch_behind_main_that_shares_no_file_with_main_passes_and_says_so(repo: Path):
    _git(repo, "checkout", "-b", "claude/disjoint")
    _commit_file(repo, "mine/a.txt", "branch work\n", "branch adds its own file")
    _main_moves(repo, "theirs/b.txt", "main work\n", "main adds a different file")
    result = _run_script(repo)
    assert result.returncode == 0, result.stderr
    said = (result.stdout + result.stderr).lower()
    assert "behind" in said and "no file" in said, said  # the pass is spoken, never silent


def test_a_branch_behind_main_that_shares_a_file_is_blocked_and_the_file_is_named(repo: Path):
    _main_has(repo, "docs/ARCHITECTURE.md", "one line\n")
    _git(repo, "checkout", "-b", "claude/overlap")
    _commit_file(repo, "docs/ARCHITECTURE.md", "one line\nbranch line\n", "branch edits the page")
    _main_moves(repo, "docs/ARCHITECTURE.md", "one line\nmain line\n", "main edits the page")
    result = _run_script(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "docs/ARCHITECTURE.md" in result.stderr, result.stderr


def test_a_rename_on_the_branch_counts_under_the_old_name(repo: Path):
    """The branch moves a.txt to b.txt; main edits a.txt. The silent revert would be of a.txt."""
    _main_has(repo, "a.txt", "text\n")
    _git(repo, "checkout", "-b", "claude/renamer")
    _git(repo, "mv", "a.txt", "b.txt")
    _git(repo, "commit", "-m", "rename a to b")
    _main_moves(repo, "a.txt", "main changed the old name\n", "main edits a")
    result = _run_script(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "a.txt" in result.stderr, result.stderr


def test_main_deleting_a_file_the_branch_edits_is_an_overlap(repo: Path):
    _main_has(repo, "gone.txt", "text\n")
    _git(repo, "checkout", "-b", "claude/edits-gone")
    _commit_file(repo, "gone.txt", "branch edit\n", "branch edits it")
    here = "claude/edits-gone"
    _git(repo, "checkout", "main")
    _git(repo, "rm", "gone.txt")
    _git(repo, "commit", "-m", "main deletes it")
    _git(repo, "push", "origin", "main")
    _git(repo, "checkout", here)
    result = _run_script(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "gone.txt" in result.stderr, result.stderr


def test_a_branch_with_no_common_history_cannot_be_compared_and_stays_blocked(repo: Path):
    """No merge-base means the two lists cannot be made, and an unreadable question never reads as a pass."""
    _git(repo, "checkout", "--orphan", "claude/unrelated")
    _git(repo, "rm", "-rf", ".", check=False)
    _commit_file(repo, "own.txt", "unrelated history\n", "a root with no ancestor on main")
    _main_moves(repo, "later.txt", "main moved\n", "main moves on")
    result = _run_script(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "could not" in result.stderr.lower() or "compare" in result.stderr.lower(), result.stderr


def test_a_file_name_with_spaces_and_accents_still_matches_on_both_sides(repo: Path):
    """git quotes odd names in its listings; the same quoting on both sides must still compare equal."""
    odd = "my docs/café notes.txt"
    _main_has(repo, odd, "one\n")
    _git(repo, "checkout", "-b", "claude/odd-name")
    _commit_file(repo, odd, "branch version\n", "branch edits the odd name")
    _main_moves(repo, odd, "main version\n", "main edits the odd name")
    result = _run_script(repo)
    assert result.returncode == 1, result.stdout + result.stderr


def test_a_branch_that_already_merged_an_older_main_is_compared_from_that_merge(repo: Path):
    """Main moved twice. The branch joined after the first move; only the SECOND move's files count."""
    _main_has(repo, "first.txt", "one\n")
    _git(repo, "checkout", "-b", "claude/joined-once")
    _commit_file(repo, "first.txt", "branch edit\n", "branch edits first.txt")
    _git(repo, "checkout", "main")
    _commit_file(repo, "first.txt", "main edit\n", "main edits first.txt")
    _commit_file(repo, "later.txt", "x\n", "main adds later.txt")
    _git(repo, "checkout", "claude/joined-once")
    # the branch merges main's first change, resolving first.txt in its own favour
    _git(repo, "merge", "main", "-s", "ours", "-m", "join main, keep branch first.txt")
    _git(repo, "checkout", "main")
    _commit_file(repo, "elsewhere.txt", "y\n", "main moves again, elsewhere")
    _git(repo, "push", "origin", "main")
    _git(repo, "checkout", "claude/joined-once")
    result = _run_script(repo)
    assert result.returncode == 0, result.stdout + result.stderr


def test_two_thousand_changed_files_each_side_are_compared_and_one_shared_is_found(repo: Path):
    """Size must not matter: the lists travel through pipes, never as command-line arguments."""
    _git(repo, "checkout", "-b", "claude/big")
    for i in range(2000):
        p = repo / "mine" / f"f{i}.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(str(i), encoding="utf-8")
    (repo / "meeting.txt").write_text("branch", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "branch adds two thousand files and one shared")
    _git(repo, "checkout", "main")
    for i in range(2000):
        p = repo / "theirs" / f"g{i}.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(str(i), encoding="utf-8")
    (repo / "meeting.txt").write_text("main", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "main adds two thousand files and the same shared one")
    _git(repo, "push", "origin", "main")
    _git(repo, "checkout", "claude/big")
    result = _run_script(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "meeting.txt" in result.stderr, result.stderr[:600]


def _plumb_commit(repo: Path, parent: str, files: dict[str, str], message: str) -> str:
    """Make a commit by git's low-level commands, never touching the work tree.

    The Windows checkout cannot hold two spellings of one name, and a criss-cross history needs commits that
    are not on any branch yet, so these tests build trees and commits directly and set the refs by hand.
    """
    index = repo / ".git" / "plumb-index"
    env = {**os.environ, "GIT_INDEX_FILE": str(index)}

    def run(*args: str, stdin: str | None = None) -> str:
        done = subprocess.run(
            # case-sensitive on purpose: with core.ignorecase on (Windows) the index folds two spellings into one
            ["git", "-c", "core.ignorecase=false", *args],
            cwd=repo,
            env=env,
            input=stdin,
            capture_output=True,
            text=True,
            check=True,
            encoding="utf-8",
        )
        return done.stdout.strip()

    run("read-tree", parent)
    for name, text in files.items():
        blob = run("hash-object", "-w", "--stdin", stdin=text)
        run("update-index", "--add", "--cacheinfo", f"100644,{blob},{name}")
    tree = run("write-tree")
    sha = run("commit-tree", tree, "-p", parent, "-m", message)
    index.unlink(missing_ok=True)
    return sha


def _merge_commit(repo: Path, first: str, second: str, message: str) -> str:
    """A merge of two commits that keeps FIRST's tree (the content does not matter, the shape of history does)."""
    tree = _git(repo, "rev-parse", f"{first}^{{tree}}").stdout.strip()
    return _git(repo, "commit-tree", tree, "-p", first, "-p", second, "-m", message).stdout.strip()


def _stand_on(repo: Path, branch: str, sha: str, main_sha: str) -> None:
    """Put the local branch at SHA, publish MAIN_SHA as the remote main, and stand on the branch."""
    _git(repo, "update-ref", f"refs/heads/{branch}", sha)
    _git(repo, "symbolic-ref", "HEAD", f"refs/heads/{branch}")
    _git(repo, "push", "origin", f"{main_sha}:refs/heads/main", "--force")


def test_two_spellings_that_differ_only_by_case_are_the_same_file(repo: Path):
    """On a case-insensitive checkout `docs/a.md` and `Docs/A.md` are one file; a list compare must not miss it.

    Aether's cold read, 2026-12-13: with both spellings tracked in the base, the branch edits one and main edits
    the other, and `comm` on the raw names finds nothing. Lowercasing both lists can only ADD overlaps.
    """
    tip = _git(repo, "rev-parse", "HEAD").stdout.strip()
    base = _plumb_commit(
        repo, tip, {"docs/a.md": "1\n", "Docs/A.md": "1\n"}, "base tracks both spellings"
    )
    branch = _plumb_commit(repo, base, {"docs/a.md": "branch\n"}, "branch edits one spelling")
    main = _plumb_commit(repo, base, {"Docs/A.md": "main\n"}, "main edits the other spelling")
    _stand_on(repo, "claude/case-only", branch, main)
    # the fixture must really hold two spellings, or this would pass for the wrong reason (it did, once)
    mine = _git(repo, "diff", "--name-only", base, branch).stdout.split()
    theirs = _git(repo, "diff", "--name-only", base, main).stdout.split()
    assert mine == ["docs/a.md"] and theirs == ["Docs/A.md"], (mine, theirs)
    result = _run_script(repo)
    assert result.returncode == 1, result.stdout + result.stderr


def test_a_criss_cross_history_is_blocked_if_any_merge_base_shows_a_shared_file(repo: Path):
    """With crossed merges git has several best common ancestors and `merge-base` names only one of them.

    Branch side b1 changes f.txt; main side m1 changes g.txt; each side then merges the other's tip (two different
    merge commits, so two merge bases). The branch then adds a file; main then edits f.txt. Measured from b1 the
    branch's own changes do not include f.txt; measured from m1 they do. Either way main's edit of f.txt is an
    overlap with a file the branch carries, so passing on one base and blocking on the other must block.
    """
    tip = _git(repo, "rev-parse", "HEAD").stdout.strip()
    b1 = _plumb_commit(repo, tip, {"f.txt": "branch side\n"}, "b1 changes f")
    m1 = _plumb_commit(repo, tip, {"g.txt": "main side\n"}, "m1 changes g")
    x = _merge_commit(repo, b1, m1, "branch merges main side")
    y = _merge_commit(repo, m1, b1, "main merges branch side")
    branch = _plumb_commit(repo, x, {"own.txt": "branch work\n"}, "branch adds own.txt")
    main = _plumb_commit(repo, y, {"f.txt": "main edits f\n"}, "main edits f.txt")
    _stand_on(repo, "claude/criss-cross", branch, main)
    bases = _git(repo, "merge-base", "--all", "HEAD", "origin/main", check=False)
    # the fixture must really be criss-cross, or the test would pass for the wrong reason
    _git(repo, "fetch", "origin", "main")
    bases = _git(repo, "merge-base", "--all", "HEAD", "refs/remotes/origin/main").stdout.split()
    assert len(bases) == 2, bases
    result = _run_script(repo)
    assert result.returncode == 1, result.stdout + result.stderr


def test_a_branch_behind_main_that_changes_no_file_has_nothing_to_revert(repo: Path):
    _git(repo, "checkout", "-b", "claude/empty")
    _main_moves(repo, "x.txt", "main work\n", "main moves on")
    result = _run_script(repo)
    assert result.returncode == 0, result.stdout + result.stderr
