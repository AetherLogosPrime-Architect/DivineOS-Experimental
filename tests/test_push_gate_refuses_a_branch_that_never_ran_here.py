"""The push refuses a branch whose changes are not yet carried in my own tree.

Dad, 2026-11-30: nothing should be pushed without us already using it in our own workspace; 2026-12-01 12:11 AM: plain
written plans and docs may be pushed as drafts because they are not code. Pieces one and two (the check and the board
note) exist; this is the door that uses the check, in scripts/check_push_readiness.sh, step 0c, before the long suite.
Draft: docs/drafts/the_push_refuses_a_branch_that_never_ran_in_my_house_draft_2026-12-01.md (walk-7c2f1c87dd91).

SYNTHETIC REPOS with the REAL command line behind an exported shell function named divineos, never this repository and
never the check's code called directly: the first piece shipped a defect that only the real command line showed (its
tests ran inside the test runner, which is the right interpreter by accident), so these run `divineos live-line check`
as a subprocess. The function refuses with exit 2 outside a tree holding a `.sealed` marker, like the real wrapper does
in a second work copy; a file on PATH would not do, because bash puts the real ~/bin/divineos first.

What is pinned:
  * a code branch not in my primary tree is refused, exit 26, with the change named in plain words;
  * a documents-only branch, main's own tip and a deletion are not refused by this door;
  * a sha git cannot read is refused as could-not-check, exit 27, never passed;
  * the live tree is the primary working tree's HEAD, and the refusal says which one it used;
  * the one escape needs a written reason; a bare switch with no reason does nothing, and one with a reason gets through
    and says it did.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

_PROJECT_ROOT = Path(__file__).parent.parent
_SCRIPTS = _PROJECT_ROOT / "scripts"
_NEEDED = (
    "check_push_readiness.sh",
    "check_branch_scope.py",
    "draft_test_selection.py",
    "check_hook_wiring.py",
)
_ZERO = "0" * 40
_REFUSAL = "not yet carried in my own tree"


def _find_bash() -> str | None:
    for candidate in (r"C:\Program Files\Git\bin\bash.exe", "/bin/bash", "/usr/bin/bash"):
        if Path(candidate).exists():
            return candidate
    return shutil.which("bash")


_BASH = _find_bash()

pytestmark = [
    pytest.mark.timeout(600),
    pytest.mark.skipif(_BASH is None, reason="bash not available"),
]

_HARNESS_OWNED = frozenset(
    {"DIVINEOS_DB", "DIVINEOS_HOME", "DIVINEOS_SESSION_ID", "DIVINEOS_DISABLE_AUTO_REMEDIATE"}
)


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True, check=True)
    return done.stdout.strip()


def _commit(repo: Path, rel: str, text: str, message: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", message)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    # A space in the directory name on purpose: the real primary tree is "C:/DIVINE OS/...", so an unquoted path fails.
    root = tmp_path / "my house" / "repo"
    root.mkdir(parents=True)
    (root / ".sealed").write_text("the primary tree holds the sealed venv\n", encoding="utf-8")
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "test@example.invalid")
    _git(root, "config", "user.name", "test")
    # Untracked, so a second work copy made from a commit does NOT have it, like a real second copy has no venv.
    (root / ".git" / "info" / "exclude").write_text(".sealed\n", encoding="utf-8")
    (root / "scripts").mkdir()
    for name in _NEEDED:
        shutil.copy2(_SCRIPTS / name, root / "scripts" / name)
    (root / ".claude" / "hooks").mkdir(parents=True)
    (root / ".claude" / "settings.json").write_text('{"hooks": {}}', encoding="utf-8")
    _commit(root, "src/thing.py", "value = 1\n", "base")
    _git(root, "update-ref", "refs/remotes/origin/main", _git(root, "rev-parse", "HEAD"))
    return root


@pytest.fixture
def stand_in() -> str:
    """An exported shell FUNCTION named divineos that runs the REAL command line from the interpreter running these
    tests. A function, not a file on PATH: bash puts the real ~/bin/divineos first whatever PATH says (found
    2026-12-01: my first version of this stand-in was never called, so the tests ran the real wrapper from inside
    the project tree and could not reproduce a second work copy). A function outranks any file.

    It behaves like the real wrapper: outside a tree that holds the sealed venv it refuses with exit 2, which is
    what the real `divineos` did from a second work copy ("sealed venv not populated")."""
    python = Path(sys.executable).as_posix()
    return (
        '() { echo "[stand-in] GIT_DIR=${GIT_DIR-unset}" >&2; '
        "if [[ ! -f \"$PWD/.sealed\" ]]; then echo 'divineos: sealed venv not populated' >&2; return 2; fi; "
        f'"{python}" -c "from divineos.cli import cli; cli()" "$@"; }}'
    )


def _env(stand_in: str, **extra: str) -> dict[str, str]:
    env = {
        k: v for k, v in os.environ.items() if not k.startswith("DIVINEOS_") or k in _HARNESS_OWNED
    }
    env["BASH_FUNC_divineos%%"] = stand_in
    env.update(extra)
    return env


def _code_branch_not_carried(repo: Path) -> str:
    """A branch with code and a test, committed on `work`, while the primary tree is back on main."""
    _git(repo, "switch", "-q", "-c", "work")
    _commit(repo, "src/new_thing.py", "value = 2\n", "add code")
    _commit(repo, "tests/test_new_thing.py", "def test_ok():\n    assert True\n", "add its test")
    sha = _git(repo, "rev-parse", "HEAD")
    _git(repo, "switch", "-q", "main")
    return sha


def _push(repo: Path, stand_in: str, stdin: str, **extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_BASH, str(repo / "scripts" / "check_push_readiness.sh")],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=420,
        cwd=str(repo),
        env=_env(stand_in, **extra),
    )


def _said(result: subprocess.CompletedProcess[str]) -> str:
    return result.stdout + result.stderr


def test_a_code_branch_not_in_my_primary_tree_is_refused_and_named(repo, stand_in):
    sha = _code_branch_not_carried(repo)
    result = _push(repo, stand_in, f"refs/heads/work {sha} refs/heads/work {_ZERO}\n")
    assert result.returncode == 26, _said(result)[-2500:]
    assert _REFUSAL in _said(result)
    assert "not in your own tree" in _said(result)


def test_a_push_from_a_second_work_copy_runs_the_check_in_the_primary_tree(
    repo, stand_in, tmp_path
):
    """Found pushing for real 2026-12-01: a second work copy has no sealed venv, so the check run from there died
    with exit 2 and every push from a second copy read as could-not-check. The check runs in the primary tree, the
    one that holds the venv and the carried files, whatever directory the push was made from."""
    sha = _code_branch_not_carried(repo)
    second = tmp_path / "second copy"
    _git(repo, "worktree", "add", "-q", "--detach", str(second), "main")
    assert not (second / ".sealed").exists()
    result = subprocess.run(
        [_BASH, str(second / "scripts" / "check_push_readiness.sh")],
        input=f"refs/heads/work {sha} refs/heads/work {_ZERO}\n",
        capture_output=True,
        text=True,
        timeout=420,
        cwd=str(second),
        env=_env(stand_in),
    )
    assert "sealed venv not populated" not in _said(result), _said(result)[-2500:]
    assert result.returncode == 26, _said(result)[-2500:]
    assert _REFUSAL in _said(result)


def test_git_environment_from_the_push_never_reaches_the_check(repo, stand_in):
    """Found pushing for real 2026-12-01: git exports GIT_DIR and friends into a pre-push hook, the check ran the
    diff's tests with them still set, and a test building a throwaway repository aimed its git commands at the REAL
    repository and tripped the config tripwire. The check starts with git's per-invocation variables removed, the
    same ones the suite below already scrubs."""
    sha = _code_branch_not_carried(repo)
    result = _push(
        repo,
        stand_in,
        f"refs/heads/work {sha} refs/heads/work {_ZERO}\n",
        GIT_DIR=str(repo / ".git"),
        GIT_WORK_TREE=str(repo),
        GIT_INDEX_FILE=str(repo / ".git" / "index"),
    )
    said = _said(result)
    assert "[stand-in] GIT_DIR=unset" in said, said[-2500:]
    assert "[stand-in] GIT_DIR=" + str(repo / ".git") not in said


def test_the_refusal_says_which_tree_it_used_as_live(repo, stand_in):
    """A wrong live tree must be visible: if the primary tree sat on a clean main, everything would read missing."""
    sha = _code_branch_not_carried(repo)
    result = _push(repo, stand_in, f"refs/heads/work {sha} refs/heads/work {_ZERO}\n")
    said = _said(result)
    assert "live tree:" in said
    assert "main" in said.split("live tree:", 1)[1].splitlines()[0]


def test_a_refusal_names_the_sixteen_minute_suite_and_the_config_hazard(repo, stand_in):
    sha = _code_branch_not_carried(repo)
    said = _said(_push(repo, stand_in, f"refs/heads/work {sha} refs/heads/work {_ZERO}\n"))
    assert "16 minutes" in said
    assert "git config" in said


def test_a_documents_only_branch_is_not_refused_by_this_door(repo, stand_in):
    _git(repo, "switch", "-q", "-c", "plan")
    _commit(repo, "docs/drafts/a_plan.md", "an idea\n", "a plan")
    sha = _git(repo, "rev-parse", "HEAD")
    _git(repo, "switch", "-q", "main")
    result = _push(repo, stand_in, f"refs/heads/plan {sha} refs/heads/plan {_ZERO}\n")
    assert _REFUSAL not in _said(result), _said(result)[-2500:]
    assert "Only documents changed" in _said(result)


def test_mains_own_tip_is_not_refused_because_nothing_is_new(repo, stand_in):
    """No name-based skip for main: its own tip has nothing after the base, and that is read as a fact."""
    sha = _git(repo, "rev-parse", "HEAD")
    result = _push(repo, stand_in, f"refs/heads/main {sha} refs/heads/main {sha}\n")
    assert _REFUSAL not in _said(result), _said(result)[-2500:]


def test_a_deletion_is_not_checked(repo, stand_in):
    result = _push(repo, stand_in, f"(delete) {_ZERO} refs/heads/old {'1' * 40}\n")
    assert _REFUSAL not in _said(result), _said(result)[-2500:]


def test_a_sha_git_cannot_read_is_refused_as_could_not_check_never_passed(repo, stand_in):
    ghost = "1" * 40
    result = _push(repo, stand_in, f"refs/heads/ghost {ghost} refs/heads/ghost {_ZERO}\n")
    assert result.returncode == 27, _said(result)[-2500:]
    assert "could not check" in _said(result).lower()


def test_the_escape_with_no_reason_does_nothing(repo, stand_in):
    sha = _code_branch_not_carried(repo)
    result = _push(
        repo,
        stand_in,
        f"refs/heads/work {sha} refs/heads/work {_ZERO}\n",
        DIVINEOS_LIVE_LINE_BYPASS="",
    )
    assert result.returncode == 26, _said(result)[-2500:]


def test_the_escape_with_a_written_reason_gets_through_and_says_it_did(repo, stand_in):
    sha = _code_branch_not_carried(repo)
    result = _push(
        repo,
        stand_in,
        f"refs/heads/work {sha} refs/heads/work {_ZERO}\n",
        DIVINEOS_LIVE_LINE_BYPASS="the door's own first push, Dad was told",
    )
    assert _REFUSAL not in _said(result), _said(result)[-2500:]
    assert "BYPASSED" in _said(result)
    assert "the door's own first push" in _said(result)


def test_a_hand_run_with_no_refs_checks_head_and_says_so(repo, stand_in):
    """The same three states as the neighbouring checks: no refs on stdin falls back to HEAD and names it."""
    result = _push(repo, stand_in, "")
    assert "HEAD (no push refs on stdin)" in _said(result)
