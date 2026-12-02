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


def test_the_check_is_exempt_from_the_briefing_wall_so_its_exit_codes_are_its_own(repo, tmp_path):
    """Found 2026-12-01 building the push door: the briefing wall also exits 1, the same number the check uses for
    'changes not carried', so a push in a session with no briefing loaded would have been refused with the wrong
    reason. The check reads git facts only, so it works without a briefing, and its codes mean only what it says.
    Run for real as a subprocess in a fresh data home, where the wall would otherwise fire."""
    import os
    import sys

    from divineos.cli import _BYPASS_COMMANDS

    assert "live-line" in _BYPASS_COMMANDS
    env = {k: v for k, v in os.environ.items() if not k.startswith("DIVINEOS_")}
    env["DIVINEOS_HOME"] = str(tmp_path / "fresh_home")
    env["DIVINEOS_DB"] = str(tmp_path / "fresh_home" / "e.db")
    done = subprocess.run(
        [
            sys.executable,
            "-c",
            "from divineos.cli import cli; cli()",
            "live-line",
            "check",
            "no-such-branch",
            "--base",
            "main",
            "--live",
            "main",
        ],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
    )
    assert "Briefing not loaded" not in done.stdout + done.stderr
    assert done.returncode == 2, done.stdout + done.stderr


def test_the_test_interpreter_is_the_repos_own_venv_when_it_exists(tmp_path):
    """Found 2026-12-01 running the real command: the CLI's own interpreter had no test runner installed, so
    every 'ready' branch read 'the tests did not pass here'. The tests are run by the repo's own venv."""
    for rel in (".venv/Scripts/python.exe", ".venv/bin/python"):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
    chosen = Path(ll.test_python(tmp_path))
    assert tmp_path / ".venv" in chosen.parents


def test_a_second_work_copy_uses_the_primary_trees_venv(tmp_path):
    """The door will push from secondary worktrees, which have no venv of their own: the venv is found through
    git's common directory, not left to fall back to an interpreter without the test runner."""
    import subprocess

    main = tmp_path / "main"
    main.mkdir()
    for args in (
        ["init", "-q", "-b", "main"],
        ["config", "user.email", "t@example.com"],
        ["config", "user.name", "t"],
        ["config", "commit.gpgsign", "false"],
    ):
        subprocess.run(["git", *args], cwd=main, check=True, capture_output=True)
    (main / "a.txt").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "add", "a.txt"], cwd=main, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "base"], cwd=main, check=True, capture_output=True)
    venv_python = main / ".venv" / "Scripts" / "python.exe"
    venv_python.parent.mkdir(parents=True)
    venv_python.write_text("", encoding="utf-8")
    second = tmp_path / "second"
    subprocess.run(
        ["git", "worktree", "add", "-q", "-b", "other", str(second)],
        cwd=main,
        check=True,
        capture_output=True,
    )
    chosen = Path(ll.test_python(second))
    assert chosen.resolve() == venv_python.resolve()


def test_without_a_venv_the_test_interpreter_is_the_running_one(tmp_path):
    import subprocess
    import sys

    # Its own repository, so the primary tree git finds is this folder (no venv) and not whatever repository the
    # temporary folder happens to sit inside: the push gate's suite runs this in a checkout that does have one.
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    assert ll.test_python(tmp_path) == sys.executable


def test_the_interpreter_chosen_for_the_real_tree_can_actually_run_the_tests():
    """The real location, not a copy made agreeable: whatever is chosen for this tree must have the test runner."""
    import subprocess
    import sys

    repo_root = Path(__file__).resolve().parent.parent
    done = subprocess.run([ll.test_python(repo_root), "-c", "import pytest"], capture_output=True)
    assert done.returncode == 0, done.stderr.decode()[-400:]
    assert sys.executable  # the fallback exists too


def test_the_test_runner_reports_pass_and_fail_for_real_files(tmp_path):
    good = tmp_path / "test_good.py"
    good.write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    bad = tmp_path / "test_bad.py"
    bad.write_text("def test_no():\n    assert False\n", encoding="utf-8")
    assert ll.run_tests_here([str(good)]) is True
    assert ll.run_tests_here([str(bad)]) is False
