"""The pin check lists test files a branch ADDED or CHANGED, never one it deleted.

`changed_test_files` said "added or modified" in its docstring and asked git for every name in the diff, so
a branch that deleted a test file listed it, and `new_or_changed_tests` then tried to read a file that was
no longer there and the whole check ended in a traceback (seen on the #899 push, 2026-12-22, when that
branch retired `tests/test_night_letter_overwrite_check.py`). The check is advisory, so the push went
through, but a check that crashes says nothing about whether the new tests pin.
"""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "check_tests_pin", REPO_ROOT / "scripts" / "check_tests_pin.py"
)
assert _spec and _spec.loader
pin = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pin)


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@e.invalid", *args],
        check=True,
        capture_output=True,
    )


@pytest.fixture
def repo_with_a_deleted_and_a_changed_test(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    _git(repo, "init", "-q", "-b", "main")
    (repo / "tests" / "test_gone.py").write_text("def test_gone():\n    assert 1\n", "utf-8")
    (repo / "tests" / "test_kept.py").write_text("def test_kept():\n    assert 1\n", "utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    _git(repo, "checkout", "-q", "-b", "feat")
    (repo / "tests" / "test_gone.py").unlink()
    (repo / "tests" / "test_kept.py").write_text("def test_kept():\n    assert 2\n", "utf-8")
    (repo / "tests" / "test_new.py").write_text("def test_new():\n    assert 3\n", "utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "feat")
    monkeypatch.setattr(pin, "REPO_ROOT", repo)
    return repo


def test_a_deleted_test_file_is_not_listed_as_changed(repo_with_a_deleted_and_a_changed_test):
    listed = pin.changed_test_files("main")
    assert "tests/test_gone.py" not in listed
    assert sorted(listed) == ["tests/test_kept.py", "tests/test_new.py"]


def test_the_listed_files_can_all_be_read_for_their_new_tests(
    repo_with_a_deleted_and_a_changed_test,
):
    """The crash was reading a listed path that no longer exists: every listed file must read cleanly."""
    for path in pin.changed_test_files("main"):
        assert pin.new_or_changed_tests(path, "main")
