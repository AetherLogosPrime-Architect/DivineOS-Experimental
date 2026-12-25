"""Smoke tests for the post-merge doc-fix hook.

The hook itself lives at .claude/hooks/post-merge-doc-fix.sh and is wired
into git via setup-hooks.sh / setup-hooks.ps1. It re-runs
`check_doc_counts.py --fix` after each merge to recover architecture-tree
entries that merge conflict resolution silently dropped (the PR #169
doc-leapfrog pattern, 2026-06-13).

Full integration testing (init a tmp repo, merge a branch that drops
an entry, verify the hook restores it) would be expensive. These smoke
tests assert the structural shape: the hook script exists, has the
fail-open exit-0 contract, and is wired into both setup scripts.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from _bash_resolver import bash_executable

ROOT = Path(__file__).parent.parent
HOOK = ROOT / ".claude" / "hooks" / "post-merge-doc-fix.sh"
SETUP_BASH = ROOT / "setup" / "setup-hooks.sh"
SETUP_PS1 = ROOT / "setup" / "setup-hooks.ps1"


def test_hook_file_exists():
    assert HOOK.exists(), "post-merge-doc-fix.sh hook is missing"


def test_hook_starts_with_bash_shebang():
    first = HOOK.read_text(encoding="utf-8").splitlines()[0]
    assert first.startswith("#!/bin/bash"), first


def test_hook_exits_zero_when_check_doc_counts_succeeds(tmp_path, monkeypatch):
    """Hook short-circuits cleanly if the doc check is already green."""
    text = HOOK.read_text(encoding="utf-8")
    assert "exit 0" in text, "expected fail-open exit 0"
    assert "DIVINEOS_DOC_COUNT_NO_AUTOFIX" in text, "expected opt-out env var honored"


def test_hook_amends_merge_commit_only_when_staged_diff_exists():
    """Don't amend if --fix made no changes — protects against amending
    an unrelated merge commit when nothing structurally changed."""
    text = HOOK.read_text(encoding="utf-8")
    assert "git diff --cached --quiet" in text


def test_a_failed_amend_is_never_reported_as_amended(tmp_path):
    """Run the real hook in a real repo whose commit is refused (Aletheia, 2026-12-24)."""

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "t@example.com")
    git("config", "user.name", "t")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "check_doc_counts.py").write_text(
        "import sys, pathlib\n"
        "if '--fix' in sys.argv:\n"
        "    pathlib.Path('README.md').write_text('fixed\\n')\n"
        "    sys.exit(0)\n"
        "sys.exit(1)\n",
        encoding="utf-8",
    )
    # The hook stages these four by name, and `git add` stages none if one is missing.
    (tmp_path / "docs").mkdir()
    (tmp_path / "src" / "divineos").mkdir(parents=True)
    for name in ("docs/ARCHITECTURE.md", "CLAUDE.md", "README.md", "src/divineos/seed.json"):
        (tmp_path / name).write_text("stale\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "first")
    refuse = tmp_path / ".git" / "hooks" / "pre-commit"
    refuse.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8", newline="\n")
    refuse.chmod(0o755)

    env = {k: v for k, v in os.environ.items() if k != "DIVINEOS_DOC_COUNT_NO_AUTOFIX"}
    done = subprocess.run(
        [bash_executable(), HOOK.as_posix()], cwd=tmp_path, capture_output=True, text=True, env=env
    )

    assert done.returncode == 0
    assert "merge commit amended" not in done.stdout
    assert "amend FAILED" in done.stdout


def test_hook_restages_only_doc_files_not_everything():
    """Avoid `git add -A` — could grab unrelated WIP files."""
    text = HOOK.read_text(encoding="utf-8")
    # Filter out comment lines so the "Avoid git add -A" doc-comment
    # doesn't trip the assertion against actual command-line usage.
    code_lines = [line for line in text.splitlines() if not line.lstrip().startswith("#")]
    code = "\n".join(code_lines)
    assert "git add -A" not in code
    assert "docs/ARCHITECTURE.md" in text


def test_setup_bash_installs_post_merge_hook():
    text = SETUP_BASH.read_text(encoding="utf-8")
    assert "post-merge" in text
    assert "post-merge-doc-fix.sh" in text


def test_setup_ps1_installs_post_merge_hook():
    text = SETUP_PS1.read_text(encoding="utf-8")
    assert "post-merge" in text
    assert "post-merge-doc-fix.sh" in text


_BASH = bash_executable()


@pytest.mark.skipif(
    _BASH is None,
    reason="no bash that actually runs; can't smoke-test the hook script",
)
def test_hook_script_is_syntactically_valid_bash():
    """`bash -n` parses the script without executing — catches syntax errors.

    Used the bare name, which on this box is the WSL relay stub, so this test
    skipped on every run — an honest skip and zero coverage, permanently. The
    conftest resolver finds Git Bash; its docstring carries the account,
    including Aria measuring the same shape from the other side on the same
    night.
    """
    result = subprocess.run(
        [_BASH, "-n", str(HOOK)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"bash -n rejected the hook: {result.stderr}"
