"""The cold-read starter page is checked against git's own answers, on real small repositories.

The first tests of this page passed with seven of its twelve planted faults left in (Aletheia, #886 review,
2026-12-21): the file list compared tip to tip, the symbols compared tip to tip, added files kept in the "without
the change" run, an error counted as a failure of the test, a skipped test counted as a pass, the temporary work
copy never removed, and a judgement slot pre-filled with a guess. Each case below is one of her real-repository
checks, written as a test, so each of those faults fails here.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from divineos.core import cold_read_starter as crs

CHANGED_LINE = "the changed tests"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    ).stdout


def _commit(repo: Path, files: dict[str, str], message: str) -> None:
    for name, text in files.items():
        target = repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(
        repo,
        "-c",
        "user.name=t",
        "-c",
        "user.email=t@e.invalid",
        "commit",
        "-q",
        "-m",
        message,
    )


def _fresh(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _commit(
        repo,
        {
            "mod.py": "def f():\n    return 1\n",
            "tests/test_old.py": "import mod\n\n\ndef test_old():\n    assert mod.f() == 1\n",
        },
        "c0",
    )
    return repo


def _state(repo: Path) -> tuple:
    return (
        _git(repo, "rev-parse", "HEAD").strip(),
        _git(repo, "status", "--porcelain"),
        _git(repo, "worktree", "list").count("\n"),
        _git(repo, "for-each-ref").strip(),
    )


def _line(page: str, marker: str) -> str:
    return next(ln for ln in page.splitlines() if marker in ln)


def _feature(repo: Path, files: dict[str, str]) -> None:
    _git(repo, "checkout", "-q", "-b", "feat")
    _commit(repo, files, "feat")


CHANGE_AND_ITS_TEST = {
    "mod.py": "def f():\n    return 2\n",
    "tests/test_f.py": "import mod\n\n\ndef test_f():\n    assert mod.f() == 2\n",
}


@pytest.fixture
def moved_on(tmp_path):
    """A branch with a real change and its test, then main moves on with unrelated files."""
    repo = _fresh(tmp_path)
    _feature(repo, CHANGE_AND_ITS_TEST)
    _git(repo, "checkout", "-q", "main")
    _commit(repo, {"other.py": "x = 1\n", "docs/README.md": "moved on\n"}, "main moves on")
    before = _state(repo)
    page = crs.build_starter(repo, "feat", base="main")
    return repo, page, before, _state(repo)


def test_the_files_listed_are_gits_own_three_dot_answer_not_mains_later_changes(moved_on):
    repo, page, _, _ = moved_on
    truth = sorted(_git(repo, "diff", "--name-only", "main...feat").split())
    assert f"files changed: {len(truth)} ({', '.join(truth)})" in page
    assert "other.py" not in page


def test_the_function_the_change_edited_is_named(moved_on):
    assert "mod.py: f" in moved_on[1]


def test_the_test_passes_with_the_change_and_fails_with_it_removed(moved_on):
    line = _line(moved_on[1], CHANGED_LINE)
    assert (
        "with the change: 1 passed, 0 failed; with the change removed: 0 passed, 1 failed" in line
    )


def test_every_judgement_slot_stays_unfilled(moved_on):
    page = moved_on[1]
    assert page.count("unfilled") == 5
    assert "Finding: unfilled" in page
    assert "What this part got right: unfilled" in page


def test_the_repository_is_left_exactly_as_found(moved_on):
    _, _, before, after = moved_on
    assert before == after


def test_a_test_that_passes_without_the_change_is_called_out_as_unable_to_catch_it(tmp_path):
    repo = _fresh(tmp_path)
    _feature(
        repo,
        {
            "mod.py": "def f():\n    return 2\n",
            "tests/test_trivial.py": "def test_trivial():\n    assert True\n",
        },
    )
    assert "cannot catch the change" in crs.build_starter(repo, "feat", base="main")


def test_a_test_that_cannot_load_without_the_change_counts_as_failed_there(tmp_path):
    repo = _fresh(tmp_path)
    _feature(
        repo,
        {
            "newmod.py": "def g():\n    return 7\n",
            "tests/test_g.py": "import newmod\n\n\ndef test_g():\n    assert newmod.g() == 7\n",
        },
    )
    line = _line(crs.build_starter(repo, "feat", base="main"), CHANGED_LINE)
    assert (
        "with the change: 1 passed, 0 failed; with the change removed: 0 passed, 1 failed" in line
    )


def test_a_change_that_touches_no_tests_says_not_run_and_why(tmp_path):
    repo = _fresh(tmp_path)
    _feature(repo, {"mod.py": "def f():\n    return 2\n"})
    line = _line(crs.build_starter(repo, "feat", base="main"), CHANGED_LINE)
    assert "not run: the change touches no tests" in line


def test_skipping_the_with_and_without_run_needs_a_reason(tmp_path):
    repo = _fresh(tmp_path)
    _feature(repo, {"mod.py": "def f():\n    return 2\n"})
    with pytest.raises(ValueError, match="needs a reason"):
        crs.build_starter(repo, "feat", base="main", ablate=False)
    page = crs.build_starter(repo, "feat", base="main", ablate=False, skip_reason="machine busy")
    assert "not run: machine busy" in _line(page, CHANGED_LINE)


def test_a_test_that_fails_even_with_the_change_is_reported_as_failing_with_it(tmp_path):
    repo = _fresh(tmp_path)
    _feature(
        repo,
        {
            "mod.py": "def f():\n    return 2\n",
            "tests/test_bad.py": "import mod\n\n\ndef test_bad():\n    assert mod.f() == 99\n",
        },
    )
    line = _line(crs.build_starter(repo, "feat", base="main"), CHANGED_LINE)
    assert "with the change: 0 passed, 1 failed" in line


def test_an_unknown_branch_is_an_error_not_an_empty_page(tmp_path):
    repo = _fresh(tmp_path)
    with pytest.raises(ValueError):
        crs.build_starter(repo, "no-such-branch", base="main")


def test_a_skipped_test_is_not_counted_as_a_pass(tmp_path):
    repo = _fresh(tmp_path)
    _feature(
        repo,
        {
            "mod.py": "def f():\n    return 2\n",
            "tests/test_skip.py": (
                "import pytest\n\n\n@pytest.mark.skip(reason='x')\n"
                "def test_skipped():\n    assert False\n"
            ),
        },
    )
    line = _line(crs.build_starter(repo, "feat", base="main"), CHANGED_LINE)
    assert "with the change: 0 passed, 0 failed" in line


def test_a_branch_that_only_deletes_a_test_says_not_run(tmp_path):
    """Aletheia 2026-12-24: it read "0 passed, 0 failed ... these tests pass without the
    change" when nothing had run."""
    repo = _fresh(tmp_path)
    _git(repo, "checkout", "-q", "-b", "feat")
    _git(repo, "rm", "-q", "tests/test_old.py")
    _commit(repo, {"mod.py": "def f():\n    return 3\n"}, "change code, drop its test")
    line = _line(crs.build_starter(repo, "feat", base="main"), CHANGED_LINE)
    assert "not run: the only tests it touches were deleted" in line
    assert "only removes tests" not in line
    assert "cannot catch the change" not in line


def test_the_without_run_takes_the_branch_point_not_mains_later_tip(tmp_path):
    """Aletheia 2026-12-24: main moved a touched file, so a test of old code failed in the
    "without" run and read as though it had caught the change."""
    repo = _fresh(tmp_path)
    _feature(
        repo,
        {
            "mod.py": "def f():\n    return 1\n\n\ndef added():\n    return 3\n",
            "tests/test_old_again.py": "import mod\n\n\ndef test_old():\n    assert mod.f() == 1\n",
        },
    )
    _git(repo, "checkout", "-q", "main")
    _commit(repo, {"mod.py": "def f():\n    return 50\n"}, "main changes f")
    line = _line(crs.build_starter(repo, "feat", base="main"), CHANGED_LINE)
    assert "with the change removed: 1 passed, 0 failed" in line


def test_the_symbols_named_are_the_branchs_own_not_a_change_main_made_later(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _commit(
        repo,
        {
            "mod.py": "def f():\n    return 1\n\n\ndef g():\n    return 10\n",
            "tests/test_old.py": "import mod\n\n\ndef test_old():\n    assert mod.f() == 1\n",
        },
        "c0",
    )
    _feature(
        repo,
        {
            "mod.py": "def f():\n    return 2\n\n\ndef g():\n    return 10\n",
            "tests/test_f.py": "import mod\n\n\ndef test_f():\n    assert mod.f() == 2\n",
        },
    )
    _git(repo, "checkout", "-q", "main")
    _commit(repo, {"mod.py": "def f():\n    return 1\n\n\ndef g():\n    return 99\n"}, "main g")
    page = crs.build_starter(repo, "feat", base="main", ablate=False, skip_reason="not needed here")
    symbols = [ln for ln in page.splitlines() if ln.strip().startswith("- mod.py:")]
    assert symbols == ["  - mod.py: f"]
