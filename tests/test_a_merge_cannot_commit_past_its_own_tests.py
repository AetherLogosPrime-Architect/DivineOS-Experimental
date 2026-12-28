"""A merge presents one comparison and it is not the one that decides.

Resolving a conflict puts two sides in front of me and invites a choice between
them. That can be done thoroughly while being the wrong question: what decides
correctness is each side against the BEHAVIOUR of the module it lands in, and
nothing in a merge ever presents that comparison.

2026-09-20: I spliced two versions of a message together having checked they
said the same thing as text. My branch removes the limitation the longer one
explains, so the result would have told a reader that a real miss was an
inapplicable question. An inherited test caught it. My reading did not.

THE GUARD IS UNPROVEN UNTIL A LIVE MERGE IS ACTUALLY REFUSED BY IT, which is
what these cases are for. A script that exists, parses and is wired into the
commit path is still only a claim; the claim is that it stops a commit, and the
only evidence for that is a commit it stopped.

Four cases against real repositories rather than a stand-in for git: the
refusal, the control that must pass through the same machinery, the silence
outside a merge, and an absence of coverage reported as an absence rather than
as a clean result.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
GUARD = REPO_ROOT / "scripts" / "check_merge_resolution_tested.sh"


def _working_bash() -> str | None:
    """A bash proven able to run a script, not merely resolved by name.

    Asking for bash by name on this box can return the WSL relay, which exists,
    runs, and cannot execute a Windows-path script.
    """
    candidates = []
    git = shutil.which("git")
    if git:
        candidates.append(str(Path(git).with_name("bash.exe")))
        candidates.append(str(Path(git).parents[1] / "bin" / "bash.exe"))
    found = shutil.which("bash")
    if found:
        candidates.append(found)
    for candidate in candidates:
        if not os.path.exists(candidate):
            continue
        try:
            probe = subprocess.run(
                [candidate, "-c", "echo ok"], capture_output=True, text=True, timeout=20
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if probe.returncode == 0 and probe.stdout.strip() == "ok":
            return candidate
    return None


BASH = _working_bash()

pytestmark = [
    pytest.mark.skipif(not GUARD.exists(), reason="guard absent from this checkout"),
    pytest.mark.skipif(BASH is None, reason="no working bash on this platform"),
    pytest.mark.skipif(shutil.which("git") is None, reason="no git on this platform"),
]


def _git(*args: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=120)


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    subprocess.run(
        ["git", "init", "--initial-branch=main", str(repo)],
        check=True,
        capture_output=True,
        timeout=120,
    )
    _git("config", "user.email", "test@test", cwd=repo)
    _git("config", "user.name", "test", cwd=repo)
    return repo


def _commit(repo: Path, message: str) -> None:
    _git("add", "-A", cwd=repo)
    result = _git("commit", "--no-verify", "-m", message, cwd=repo)
    assert result.returncode == 0, result.stdout + result.stderr


def _conflicting_merge(repo: Path) -> None:
    """Leave `repo` in a live merge with the module still unresolved."""
    (repo / "mod.py").write_text("VALUE = 1\n", encoding="utf-8")
    (repo / "tests" / "test_mod.py").write_text(
        "from mod import VALUE\n\n\ndef test_value():\n    assert VALUE == 1\n",
        encoding="utf-8",
    )
    _commit(repo, "base")
    _git("checkout", "-b", "side", cwd=repo)
    (repo / "mod.py").write_text("VALUE = 2\n", encoding="utf-8")
    _commit(repo, "side")
    _git("checkout", "main", cwd=repo)
    (repo / "mod.py").write_text("VALUE = 3\n", encoding="utf-8")
    _commit(repo, "main")
    merge = _git("merge", "--no-commit", "side", cwd=repo)
    assert merge.returncode != 0, "expected a conflict, got a clean merge"
    assert (repo / ".git" / "MERGE_HEAD").exists(), "no live merge to check"


def _resolve(repo: Path, value: str) -> None:
    (repo / "mod.py").write_text(f"VALUE = {value}\n", encoding="utf-8")
    _git("add", "mod.py", cwd=repo)


def _run_guard(repo: Path) -> subprocess.CompletedProcess:
    assert BASH is not None
    return subprocess.run(
        [BASH, str(GUARD)], capture_output=True, text=True, cwd=str(repo), timeout=300
    )


def test_a_resolution_its_own_test_rejects_is_refused(tmp_path: Path):
    """The whole point: the resolution parses, reads fine, and is wrong."""
    repo = _repo(tmp_path)
    _conflicting_merge(repo)
    _resolve(repo, "3")

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "REFUSED" in result.stderr, result.stderr


def test_a_resolution_its_own_test_accepts_passes(tmp_path: Path):
    """The control. Same machinery, same merge, a resolution that holds.

    Without this the case above only proves the guard can say no, which a
    guard that always says no would also satisfy.
    """
    repo = _repo(tmp_path)
    _conflicting_merge(repo)
    _resolve(repo, "1")

    result = _run_guard(repo)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "REFUSED" not in result.stderr


def _archived_failing_test(repo: Path) -> None:
    """A retired test that names the module and fails, as 25 of them did on 2026-10-08."""
    (repo / "tests" / "_archive").mkdir(parents=True)
    (repo / "tests" / "_archive" / "test_mod_retired.py").write_text(
        "from mod import VALUE\n\n\ndef test_retired():\n    assert False, 'retired against a rewrite'\n",
        encoding="utf-8",
    )


def test_a_retired_test_that_fails_does_not_refuse_a_good_resolution(tmp_path: Path):
    """The merge of main into a branch was refused on 25 failures in tests/_archive, none of
    them about the resolved file: main's guard ran every test whose text named a touched path,
    archived ones included. The archive is retired, not covering."""
    repo = _repo(tmp_path)
    _archived_failing_test(repo)
    _conflicting_merge(repo)
    _resolve(repo, "1")

    result = _run_guard(repo)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "REFUSED" not in result.stderr
    assert "test_mod_retired" not in result.stdout + result.stderr


def test_the_same_archive_does_not_hide_a_wrong_resolution(tmp_path: Path):
    """The control for the case above: skipping the archive must not make the guard stop
    refusing. A live test still catches the wrong resolution with the retired one beside it."""
    repo = _repo(tmp_path)
    _archived_failing_test(repo)
    _conflicting_merge(repo)
    _resolve(repo, "3")

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "REFUSED" in result.stderr
    assert "test_mod_retired" not in result.stdout + result.stderr


def test_outside_a_merge_it_says_nothing_at_all(tmp_path: Path):
    """No conflicted set to reason about, so silence is the correct answer."""
    repo = _repo(tmp_path)
    (repo / "mod.py").write_text("VALUE = 1\n", encoding="utf-8")
    _commit(repo, "base")

    result = _run_guard(repo)
    assert result.returncode == 0
    assert result.stderr.strip() == "", result.stderr


def test_no_covering_test_is_reported_as_absence_not_as_a_pass(tmp_path: Path):
    """A check that goes quiet reads as approval, and this one must not."""
    repo = _repo(tmp_path)
    (repo / "notes.md").write_text("one\n", encoding="utf-8")
    _commit(repo, "base")
    _git("checkout", "-b", "side", cwd=repo)
    (repo / "notes.md").write_text("two\n", encoding="utf-8")
    _commit(repo, "side")
    _git("checkout", "main", cwd=repo)
    (repo / "notes.md").write_text("three\n", encoding="utf-8")
    _commit(repo, "main")
    _git("merge", "--no-commit", "side", cwd=repo)
    (repo / "notes.md").write_text("three\n", encoding="utf-8")
    _git("add", "notes.md", cwd=repo)

    result = _run_guard(repo)
    assert result.returncode == 0
    assert "NOT a pass" in result.stderr, (
        "the guard went quiet on an uncovered merge, which reads as approval"
    )


# --- 2026-12-20: the scope is what MY side could have changed the meaning of, not everything main did.
# Tonight a catch-up merge of main into a four-file branch picked 732 test files (about four hours, longer than
# the harness lets a background commit run), so a stale branch could not be merged at all. These cases run real
# repositories on both sides of the change: the narrowing must be proved harmless where it matters and proved
# to drop the unrelated work, and each of Aether's four holes is a case of its own.

_A_TEST_THAT_NAMES_ONLY_MAINS_FILE = (
    "from other import X\n\n\ndef test_x():\n"
    "    assert False, 'a failing test that names only a file main changed'\n"
)


def _write(repo: Path, rel: str, text: str) -> None:
    target = repo / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def _two_sided(tmp_path: Path, base: dict, mine: dict, theirs: dict, deleted_by_me=()) -> Path:
    """A real repo: `base` on main; branch `work` (HEAD, my side) gets `mine`; main gets `theirs`; then main is
    merged into work with --no-commit, so the guard sees a live, clean merge whose HEAD is my side."""
    repo = _repo(tmp_path)
    for rel, text in base.items():
        _write(repo, rel, text)
    _commit(repo, "base")
    _git("checkout", "-b", "work", cwd=repo)
    for rel in deleted_by_me:
        (repo / rel).unlink()
    for rel, text in mine.items():
        _write(repo, rel, text)
    _commit(repo, "mine")
    _git("checkout", "main", cwd=repo)
    for rel, text in theirs.items():
        _write(repo, rel, text)
    _commit(repo, "theirs")
    _git("checkout", "work", cwd=repo)
    merge = _git("merge", "--no-commit", "--no-ff", "main", cwd=repo)
    assert merge.returncode == 0, "expected a clean merge: " + merge.stdout + merge.stderr
    assert (repo / ".git" / "MERGE_HEAD").exists(), "no live merge to check"
    return repo


_MINE_MOD = {
    "mine_mod.py": "V = 1\n",
    "tests/test_mine_mod.py": "from mine_mod import V\n\n\ndef test_v():\n    assert V == 1\n",
}
_MAINS_ONLY = {
    "other.py": "X = 1\n",
    "tests/test_other_only.py": _A_TEST_THAT_NAMES_ONLY_MAINS_FILE,
}


def test_a_data_file_under_tests_is_not_handed_to_pytest_as_a_test(tmp_path: Path):
    """2026-12-27: golden .json files under tests/ went to pytest as test paths, it answered "not found"
    with exit 4, and a merge was refused with nothing tested."""
    repo = _two_sided(
        tmp_path,
        base={**_MINE_MOD, **_MAINS_ONLY},
        mine={
            "mine_mod.py": "V = 2\n",
            "tests/test_mine_mod.py": "from mine_mod import V\n\n\ndef test_v():\n    assert V == 2\n",
            "tests/golden/plain.json": "{}\n",
        },
        theirs={"other.py": "X = 2\n"},
    )

    result = _run_guard(repo)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "running 1 test file" in result.stderr, result.stderr


@pytest.mark.parametrize(
    "reader",
    [
        # named whole (Aletheia's case, 2026-12-27)
        'PATH = Path(__file__).parent / "golden" / "cases" / "plain.json"',
        # built from the folder and a name, as the letter golden tests do
        'PATH = Path(__file__).parent / "golden" / "cases" / f"{\'plain\'}.json"',
    ],
)
def test_a_changed_data_file_runs_the_test_that_reads_it(tmp_path: Path, reader: str):
    """A change to nothing but a golden file under tests/ fell out of the search and passed untested."""
    body = (
        "from pathlib import Path\n\n"
        + reader
        + "\n\n\ndef test_v():\n    assert PATH.read_text() == '1'\n"
    )
    repo = _two_sided(
        tmp_path,
        base={"tests/golden/cases/plain.json": "1", "tests/test_reads.py": body, **_MAINS_ONLY},
        mine={"tests/golden/cases/plain.json": "2"},
        theirs={"other.py": "X = 2\n"},
    )

    result = _run_guard(repo)
    assert result.returncode != 0, result.stdout + result.stderr
    assert "running 1 test file" in result.stderr, result.stderr


def test_a_catch_up_does_not_run_tests_that_name_only_files_main_changed(tmp_path: Path):
    """The point of the change. Main changed other.py; my side changed only mine_mod.py. The test that names
    only other.py fails, and the old rule ran it and refused a merge that had nothing to do with it."""
    repo = _two_sided(
        tmp_path,
        base={**_MINE_MOD, **_MAINS_ONLY},
        mine={
            "mine_mod.py": "V = 2\n",
            "tests/test_mine_mod.py": "from mine_mod import V\n\n\ndef test_v():\n    assert V == 2\n",
        },
        theirs={"other.py": "X = 2\n"},
    )

    result = _run_guard(repo)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "test_other_only" not in result.stdout + result.stderr
    assert "widened: no" in result.stderr, result.stderr
    assert "running 1 test file" in result.stderr, result.stderr


def test_the_control_my_own_broken_change_is_still_refused_beside_the_dropped_ones(tmp_path: Path):
    """Without this the case above only proves the guard can go quiet. Same layout, but my change breaks my own
    test: it must still be refused, and the unrelated failing test must still not be the reason."""
    repo = _two_sided(
        tmp_path,
        base={**_MINE_MOD, **_MAINS_ONLY},
        mine={"mine_mod.py": "V = 2\n"},  # the test still expects 1
        theirs={"other.py": "X = 2\n"},
    )

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "REFUSED" in result.stderr
    assert "test_other_only" not in result.stdout + result.stderr


def test_a_hand_edit_inside_the_merge_to_a_file_neither_side_touched_is_tested(tmp_path: Path):
    """The old rule compared the two commits, so an edit made while resolving, to a file neither side had
    changed, was invisible to it. The staged result differs from BOTH parents there."""
    repo = _two_sided(
        tmp_path,
        base={
            **_MINE_MOD,
            "other.py": "X = 1\n",
            "tests/test_other.py": "from other import X\n\n\ndef test_x():\n    assert X == 1\n",
        },
        mine={
            "mine_mod.py": "V = 2\n",
            "tests/test_mine_mod.py": "from mine_mod import V\n\n\ndef test_v():\n    assert V == 2\n",
        },
        theirs={"third.py": "Y = 1\n"},
    )
    _write(repo, "other.py", "X = 5\n")
    _git("add", "other.py", cwd=repo)

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "REFUSED" in result.stderr


def test_a_caller_main_changed_is_tested_when_i_changed_what_it_calls(tmp_path: Path):
    """Aether's first hole. Main changed user.py (a caller of lib.py); I changed lib.py. The only test names
    user.py, never lib.py. Without the importer step it is invisible and the break shows up fifteen minutes
    later in the push gate, which is the treadmill again."""
    repo = _two_sided(
        tmp_path,
        base={
            "lib.py": "def f():\n    return 1\n",
            "user.py": "from lib import f\n\n\ndef g():\n    return f()\n",
            "tests/test_user.py": "from user import g\n\n\ndef test_g():\n    assert g() == 1\n",
        },
        mine={"lib.py": "def f():\n    return 2\n"},
        theirs={
            "user.py": "from lib import f\n\n\ndef g():\n    # main touched this file\n    return f()\n"
        },
    )

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "REFUSED" in result.stderr
    assert "import one of those" in result.stderr


def test_a_module_i_deleted_that_main_now_imports_is_caught(tmp_path: Path):
    """Aether's second hole. I deleted gone.py; main added newuser.py importing it, with a passing test on
    main. Neither a path I changed nor a path that differs from both parents has a test naming it; only the
    old name, searched for importers, finds the break where it is."""
    repo = _two_sided(
        tmp_path,
        base={
            "gone.py": "def helper():\n    return 1\n",
            "keep.py": "K = 1\n",
            "tests/test_keep.py": "from keep import K\n\n\ndef test_k():\n    assert K == 1\n",
        },
        mine={},
        theirs={
            "newuser.py": "from gone import helper\n\n\ndef run():\n    return helper()\n",
            "tests/test_newuser.py": "from newuser import run\n\n\ndef test_run():\n    assert run() == 1\n",
        },
        deleted_by_me=("gone.py",),
    )

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "REFUSED" in result.stderr


def test_a_changed_shared_test_setup_file_widens_the_scope_and_says_which(tmp_path: Path):
    """Aether's third hole. Main changed pyproject.toml, which changes the meaning of every test and which no
    test names. The scope falls back to everything the merge touched, so the failing test that names only
    other.py runs again, and the message names the file that forced it."""
    repo = _two_sided(
        tmp_path,
        base={
            **_MINE_MOD,
            **_MAINS_ONLY,
            "pyproject.toml": '[tool.pytest.ini_options]\naddopts = "-q"\n',
        },
        mine={
            "mine_mod.py": "V = 2\n",
            "tests/test_mine_mod.py": "from mine_mod import V\n\n\ndef test_v():\n    assert V == 2\n",
        },
        theirs={
            "other.py": "X = 2\n",
            "pyproject.toml": '[tool.pytest.ini_options]\naddopts = "-x"\n',
        },
    )

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "WIDENED" in result.stderr and "pyproject.toml" in result.stderr, result.stderr


def test_a_version_bump_in_pyproject_does_not_widen_the_scope(tmp_path: Path):
    """Aether's read of the guard (2026-12-20): pyproject.toml is the likeliest file to have changed on a branch a
    month behind, and a version or dependency line changes no test, so widening on it would send the stale
    branches this check was narrowed for straight back to the old scope. Only the pytest tables widen it."""
    repo = _two_sided(
        tmp_path,
        base={
            **_MINE_MOD,
            **_MAINS_ONLY,
            "pyproject.toml": '[project]\nversion = "1.0.0"\n\n[tool.pytest.ini_options]\naddopts = "-q"\n',
        },
        mine={
            "mine_mod.py": "V = 2\n",
            "tests/test_mine_mod.py": "from mine_mod import V\n\n\ndef test_v():\n    assert V == 2\n",
        },
        theirs={
            "other.py": "X = 2\n",
            "pyproject.toml": '[project]\nversion = "1.0.1"\n\n[tool.pytest.ini_options]\naddopts = "-q"\n',
        },
    )

    result = _run_guard(repo)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "widened: no" in result.stderr, result.stderr
    assert "test_other_only" not in result.stdout + result.stderr


def test_a_conflict_resolved_by_taking_the_other_side_whole_is_still_tested(tmp_path: Path):
    """The cheapest bad path past the narrowing: take main's version of a conflicted file wholesale, which
    drops my side's work. The result then equals one parent, so it is not 'different from both'; the term for
    paths my side changed is what keeps it in the set."""
    repo = _repo(tmp_path)
    _conflicting_merge(repo)
    _resolve(repo, "2")  # the side that was merged in, wholesale; the test expects 1

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "REFUSED" in result.stderr


# --- 2026-12-20, Aletheia's hold on the first draft of this change (#929 at f7d6fa195). Three of the four holes she
# attacked were real. The invariant these cases pin: every way of NOT KNOWING (a failed command, a missing tool, a file
# the parser cannot read) may only widen what runs or refuse outright, never narrow it. Her synthetic repositories
# were the template; each case below fails on the first draft and passes on the fix, and the control inside each one
# proves the scenario really is a break before the guard is asked to find it.


def _run_guard_with(repo: Path, prelude: str) -> subprocess.CompletedProcess:
    """The guard run from a shell where `prelude` has first been defined: a function that shadows a tool, so the
    tool 'fails' or 'is missing' without anything on the machine being touched."""
    assert BASH is not None
    script = f'{prelude}\n"{Path(BASH).as_posix()}" "{GUARD.as_posix()}"'
    return subprocess.run(
        [BASH, "-c", script], capture_output=True, text=True, cwd=str(repo), timeout=300
    )


def _hand_edit_breaks_other(tmp_path: Path) -> Path:
    """A clean merge, then an edit made INSIDE it to a file neither side touched, which breaks that file's test."""
    repo = _two_sided(
        tmp_path,
        base={
            **_MINE_MOD,
            "other.py": "X = 1\n",
            "tests/test_other.py": "from other import X\n\n\ndef test_x():\n    assert X == 1\n",
        },
        mine={
            "mine_mod.py": "V = 2\n",
            "tests/test_mine_mod.py": "from mine_mod import V\n\n\ndef test_v():\n    assert V == 2\n",
        },
        theirs={"third.py": "Y = 1\n"},
    )
    _write(repo, "other.py", "X = 5\n")
    _git("add", "other.py", cwd=repo)
    return repo


def test_a_failing_comm_is_could_not_look_never_an_empty_set(tmp_path: Path):
    """Aletheia's finding 1. The intersection of the two staged diffs comes from comm, and an unchecked failure of
    it read as 'nothing differs from both parents': the scope line said 0 and a hand edit that breaks a test went
    through with exit 0. The control comes first: with comm working, the same merge is refused."""
    repo = _hand_edit_breaks_other(tmp_path)

    control = _run_guard(repo)
    assert control.returncode == 1, (
        "control: with comm present the break must be found\n" + control.stderr
    )
    assert "REFUSED" in control.stderr

    broken = _run_guard_with(
        repo, 'comm() { echo "bash: comm: command not found" >&2; return 127; }; export -f comm'
    )
    assert broken.returncode == 1, broken.stdout + broken.stderr
    assert "could not read" in broken.stderr and "NOT a clean pass" in broken.stderr, broken.stderr


def test_a_tool_the_guard_depends_on_that_is_missing_refuses_before_anything_is_read(
    tmp_path: Path,
):
    """The same finding at the door: a tool absent from the path inside a process substitution reads as empty input
    and no exit status ever says so, so the tools are looked for first. `command` is shadowed so that every lookup
    answers 'not found', which is what a machine without them would say."""
    repo = _two_sided(
        tmp_path,
        base=_MINE_MOD,
        mine={"mine_mod.py": "V = 1\n# mine\n"},
        theirs={"third.py": "Y = 1\n"},
    )

    result = _run_guard_with(repo, "command() { return 1; }; export -f command")
    assert result.returncode == 1, result.stdout + result.stderr
    assert "is not on this shell's path" in result.stderr, result.stderr
    assert "NOT a clean pass" in result.stderr


def _two_modules(extra_base=None) -> dict:
    files = {"tests/conftest.py": "# shared setup\n"}
    for name in ("alpha_widget", "bravo_gadget"):
        files[f"{name}.py"] = "def v():\n    return 1\n"
        files[f"tests/test_{name}.py"] = (
            f"import {name}\n\n\ndef test_it():\n    assert {name}.v() == 1\n"
        )
    files.update(extra_base or {})
    return files


def test_a_shared_setup_file_edited_inside_the_merge_widens_the_scope(tmp_path: Path):
    """Aletheia's finding 2. The widening scan read only the two sides, so a conftest.py edited WHILE resolving,
    which neither side touched, was listed as 'differs from both parents' and never widened: with an edit that breaks
    only bravo's test, the first draft passed and the old rule refused. The other side changing it already widened."""
    repo = _two_sided(
        tmp_path,
        base=_two_modules(),
        mine={"alpha_widget.py": "def v():\n    return 1\n# mine\n"},
        theirs={"bravo_gadget.py": "def v():\n    return 1\n# main touched this\n"},
    )
    _write(
        repo,
        "tests/conftest.py",
        "import pytest\n\n\n@pytest.fixture(autouse=True)\ndef _boom(request):\n"
        "    assert 'bravo_gadget' not in request.node.nodeid, 'shared setup now breaks bravo'\n",
    )
    _git("add", "tests/conftest.py", cwd=repo)

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "WIDENED" in result.stderr and "conftest.py" in result.stderr, result.stderr


def test_the_test_runner_tables_edited_inside_the_merge_widen_the_scope(tmp_path: Path):
    """Aletheia's finding 2, the other half: the runner's own settings in pyproject.toml edited inside the merge only.
    The control beside it: the same file edited inside the merge in a line that changes no test (the version) does
    not widen, so the narrowing is kept for the likeliest edit."""
    pyproject = '[project]\nversion = "1.0.0"\n\n[tool.pytest.ini_options]\naddopts = "{}"\n'
    base = {**_MINE_MOD, **_MAINS_ONLY, "pyproject.toml": pyproject.format("-q")}
    mine = {
        "mine_mod.py": "V = 2\n",
        "tests/test_mine_mod.py": "from mine_mod import V\n\n\ndef test_v():\n    assert V == 2\n",
    }

    repo = _two_sided(tmp_path / "tables", base=base, mine=mine, theirs={"other.py": "X = 2\n"})
    _write(repo, "pyproject.toml", pyproject.format("-x"))
    _git("add", "pyproject.toml", cwd=repo)
    widened = _run_guard(repo)
    assert "WIDENED" in widened.stderr and "pyproject.toml" in widened.stderr, widened.stderr

    repo = _two_sided(tmp_path / "version", base=base, mine=mine, theirs={"other.py": "X = 2\n"})
    _write(repo, "pyproject.toml", pyproject.format("-q").replace("1.0.0", "1.0.1"))
    _git("add", "pyproject.toml", cwd=repo)
    kept = _run_guard(repo)
    assert "widened: no" in kept.stderr, kept.stderr
    assert kept.returncode == 0, kept.stdout + kept.stderr


_IMPORT_SPELLINGS = [
    pytest.param("import pkg.lib as lib", id="control-the-form-the-first-draft-read"),
    pytest.param("from pkg import lib", id="from-package-import-module"),
    pytest.param("from pkg import lib as lib", id="from-package-import-module-aliased"),
    pytest.param("from pkg import (\n    lib,\n)", id="parenthesised-over-several-lines"),
    pytest.param(
        "import importlib\nlib = importlib.import_module('pkg.lib')", id="loaded-by-a-string"
    ),
]


@pytest.mark.parametrize("spelling", _IMPORT_SPELLINGS)
def test_a_caller_main_touched_is_found_however_it_imports_my_module(tmp_path: Path, spelling: str):
    """Aletheia's finding 3, the largest: the importer search read only the first dotted name after the keyword, so
    the commonest idiom (from package import module) was invisible, 222 of 2,059 real importer relationships in
    this repository. My side breaks pkg/lib.py; main only touched app.py, whose only test names app and never lib.
    A text match may help the guard run MORE tests, never decide it runs fewer, so the parser reads the file."""
    app = f"{spelling}\n\n\ndef run():\n    return lib.f()\n"
    repo = _two_sided(
        tmp_path,
        base={
            "pkg/__init__.py": "",
            "pkg/lib.py": "def f():\n    return 1\n",
            "app.py": app,
            "tests/test_app.py": "import app\n\n\ndef test_run():\n    assert app.run() == 1\n",
        },
        mine={"pkg/lib.py": "def f():\n    return 2\n"},
        theirs={"app.py": app + "# main touched this\n"},
    )

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "REFUSED" in result.stderr


def test_a_file_the_parser_cannot_read_is_counted_as_an_importer_not_as_nothing(tmp_path: Path):
    """The widening half of the same finding: where the parser cannot read a file that mentions my module, the
    guard cannot say it is not an importer, so it counts as one and says so on the scope line."""
    repo = _two_sided(
        tmp_path,
        base={"pkg/__init__.py": "", "pkg/lib.py": "def f():\n    return 1\n"},
        mine={"pkg/lib.py": "def f():\n    return 2\n"},
        theirs={
            "oddfile.py": "from pkg import lib\ndef (:\n",
            "tests/test_oddfile.py": "import oddfile\n\n\ndef test_it():\n    assert True\n",
        },
    )

    result = _run_guard(repo)
    assert "unreadable" in result.stderr, result.stderr
    assert result.returncode == 1, result.stdout + result.stderr


def test_a_file_that_only_mentions_the_module_name_is_not_an_importer(tmp_path: Path):
    """The control against the opposite error: a comment, a variable and a string that spell the module's name are
    not an import, and counting them would give back the narrowing the whole change exists for."""
    repo = _two_sided(
        tmp_path,
        base={
            "pkg/__init__.py": "",
            "pkg/lib.py": "def f():\n    return 1\n",
            "app.py": "# the lib module lives in pkg\nlibrary = 1\nname = 'lib'\n",
            "tests/test_app_only.py": "import app\n\n\ndef test_it():\n    assert False, 'must not run'\n",
            "tests/test_lib_own.py": "from pkg import lib\n\n\ndef test_f():\n    assert lib.f() == 2\n",
        },
        mine={"pkg/lib.py": "def f():\n    return 2\n"},
        theirs={"app.py": "# the lib module lives in pkg\nlibrary = 1\nname = 'lib'\n# main\n"},
    )

    result = _run_guard(repo)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "must not run" not in result.stdout + result.stderr, "app.py only mentions the name"
    # exactly one importer, and it is the test that really does `from pkg import lib`; app.py is not counted
    assert "1 import one of those" in result.stderr, result.stderr


def _init_change_breaks_app(tmp_path: Path) -> Path:
    """My side changes a package's __init__.py in a way that breaks app.py's test. Main only touched app.py, whose
    only test names app and never pkg."""
    return _two_sided(
        tmp_path,
        base={
            "pkg/__init__.py": "X = 1\n",
            "app.py": "import pkg\n\n\ndef run():\n    return pkg.X\n",
            "tests/test_app.py": "import app\n\n\ndef test_run():\n    assert app.run() == 1\n",
        },
        mine={"pkg/__init__.py": "X = 2\n"},
        theirs={
            "app.py": "import pkg\n\n\ndef run():\n    # main touched this\n    return pkg.X\n"
        },
    )


def test_a_change_to_a_packages_init_is_searched_under_the_packages_name(tmp_path: Path):
    """A hole I found while answering Aletheia's findings, in the rule the first draft inherited: __init__.py was
    skipped when looking for importers, but a package's __init__.py is what `import pkg` runs, so a change to it
    reaches every importer of the package. The search uses the directory's name for it."""
    repo = _init_change_breaks_app(tmp_path)

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "REFUSED" in result.stderr


def test_a_missing_dirname_still_refuses_a_broken_package_init(tmp_path: Path):
    """Aletheia's second hold: the package name was taken with dirname, a tool the door check did not list, so with
    it failing the guard passed with no tests run. The name is taken by parameter expansion now, with no
    subprocess. The control is the same merge with nothing hidden."""
    repo = _init_change_breaks_app(tmp_path)

    control = _run_guard(repo)
    assert control.returncode == 1, (
        "control: nothing hidden, the break is refused\n" + control.stderr
    )

    hidden = _run_guard_with(
        repo, 'dirname() { echo "dirname: command not found" >&2; return 127; }; export -f dirname'
    )
    assert hidden.returncode == 1, hidden.stdout + hidden.stderr
    assert "REFUSED" in hidden.stderr, hidden.stderr


def test_a_failing_git_grep_is_could_not_look_never_no_candidates(tmp_path: Path):
    """Aletheia's second hold: the step that nominates candidate importers was not pinned. With `git grep` failing
    the guard must say it could not read the files that name a changed module, never read the failure as nobody
    imports it."""
    repo = _init_change_breaks_app(tmp_path)

    hidden = _run_guard_with(
        repo,
        'git() { for a in "$@"; do [ "$a" = grep ] && { echo "fatal: simulated failure" >&2; return 128; }; '
        'done; command git "$@"; }; export -f git',
    )
    assert hidden.returncode == 1, hidden.stdout + hidden.stderr
    assert "could not read the files that name a changed module" in hidden.stderr, hidden.stderr


def test_the_reexport_round_fires_whatever_order_the_importers_come_in(tmp_path: Path):
    """Aletheia's third hold: native Python writes CRLF, and the loop that reads the scan's answer kept the carriage
    return on every line but the last, so an `__init__.py` that was not the last importer read as `__init__.py` plus
    a hidden character and the re-export round silently did nothing. The first case below passed only because the
    package's __init__ happened to be the one and only (so, last) importer. Here other importers sort before and
    after it, so the case cannot pass by order."""
    repo = _two_sided(
        tmp_path,
        base={
            "pkg/__init__.py": "from .lib import f\n",
            "pkg/lib.py": "def f():\n    return 1\n",
            "aa_first.py": "from pkg import lib\n",
            "zz_last.py": "from pkg import lib\n",
            "app.py": "from pkg import f\n\n\ndef run():\n    return f()\n",
            "tests/test_app.py": "import app\n\n\ndef test_run():\n    assert app.run() == 1\n",
        },
        mine={"pkg/lib.py": "def f():\n    return 2\n"},
        theirs={
            "app.py": "from pkg import f\n\n\ndef run():\n    # main touched this\n    return f()\n"
        },
    )

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "REFUSED" in result.stderr


def test_a_caller_that_reaches_my_module_only_through_a_packages_reexport_is_found(tmp_path: Path):
    """Aletheia measured the gap on this repository's own source: 471 of 7,960 `from X import name` lines in the
    tests (6 percent) reach a module only through a package's re-export, and 238 of them go to one module. The
    package's __init__.py imports my module; the caller imports the package and never names my module. When an
    importer found is a package's __init__.py, the package's name is searched too."""
    repo = _two_sided(
        tmp_path,
        base={
            "pkg/__init__.py": "from .lib import f\n",
            "pkg/lib.py": "def f():\n    return 1\n",
            "app.py": "from pkg import f\n\n\ndef run():\n    return f()\n",
            "tests/test_app.py": "import app\n\n\ndef test_run():\n    assert app.run() == 1\n",
        },
        mine={"pkg/lib.py": "def f():\n    return 2\n"},
        theirs={
            "app.py": "from pkg import f\n\n\ndef run():\n    # main touched this\n    return f()\n"
        },
    )

    result = _run_guard(repo)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "REFUSED" in result.stderr
