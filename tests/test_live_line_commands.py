"""`divineos live-line check BRANCH`: the first caller of core/live_line.py (src/divineos/cli/live_line_commands.py).

Walked as walk-67fcf2dfe3fb. What that walk changed in the plan, each pinned here:

  * Breaker: the command is reached through the REAL root group, not a group the test builds for itself;
  * Wayne: only ready and exempt exit 0, so a door can trust the code (missing 1, could-not-check 2);
  * Yudkowsky: the list of tolerated dark surfaces is read from the BASE ref, so a branch that edits that list
    to hide its own unplugged module gains nothing;
  * Wittgenstein: the real command is run in a real temporary git repository and its printed words are read.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from divineos.cli import cli
from divineos.cli import live_line_commands as ll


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
def repo(tmp_path: Path, monkeypatch) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.email", "t@example.com")
    _git(r, "config", "user.name", "t")
    _git(r, "config", "commit.gpgsign", "false")
    _commit(r, "README.md", "hello\n", "base")
    monkeypatch.chdir(r)
    return r


def _check(*args: str):
    return CliRunner().invoke(cli, ["live-line", "check", *args])


def test_the_command_is_reachable_from_the_real_root_group(repo):
    assert "check" in cli.commands["live-line"].commands
    _git(repo, "switch", "-q", "-c", "plan", "main")
    _commit(repo, "docs/a.md", "an idea\n", "a plan")
    result = _check("plan", "--base", "main", "--live", "main")
    assert result.exit_code == 0, result.output
    assert "documents" in result.output.lower()


def test_code_not_in_my_own_tree_exits_1_and_says_what_to_do(repo):
    _git(repo, "switch", "-q", "-c", "feature", "main")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    _git(repo, "switch", "-q", "main")
    result = _check("feature", "--base", "main", "--live", "main")
    assert result.exit_code == 1
    assert "carry it in" in result.output


def test_an_unknown_branch_exits_2_never_0(repo):
    result = _check("no-such-branch", "--base", "main", "--live", "main")
    assert result.exit_code == 2
    assert result.output.startswith("Could not check")


def test_the_words_never_say_live_or_plugged_in(repo):
    _git(repo, "switch", "-q", "-c", "feature", "main")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    _git(repo, "switch", "-q", "main")
    result = _check("feature", "--base", "main", "--live", "main")
    text = result.output.lower()
    assert result.exit_code == 1 and "not ready yet" in text  # real words were printed, then judged
    assert "live" not in text and "plugged in" not in text


def test_the_tolerated_list_is_read_from_the_base_not_the_tree_under_test(repo, monkeypatch):
    from divineos.core import surface_registry

    _commit(repo, "scripts/dark_surfaces_baseline.txt", "# old\nold_one   # a note\n", "baseline")
    _git(repo, "switch", "-q", "-c", "sneaky", "main")
    _commit(repo, "scripts/dark_surfaces_baseline.txt", "old_one\nnew_one\n", "hide my own")
    monkeypatch.setattr(surface_registry, "dark_surfaces", lambda: ["old_one", "new_one"])
    assert ll.baseline_names(repo, "main") == {"old_one"}
    assert ll.new_dark_surfaces(repo, "main") == ["new_one"]


def test_a_missing_baseline_tolerates_nothing(repo):
    assert ll.baseline_names(repo, "main") == set()


def test_the_test_runner_reports_pass_and_fail_for_real_files(tmp_path):
    good = tmp_path / "test_good.py"
    good.write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    bad = tmp_path / "test_bad.py"
    bad.write_text("def test_no():\n    assert False\n", encoding="utf-8")
    assert ll.run_tests_here([str(good)]) is True
    assert ll.run_tests_here([str(bad)]) is False
