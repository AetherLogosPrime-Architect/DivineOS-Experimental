"""A skip flag belongs to the command it sits in, however that command is ended.

2026-12-23: ``git commit --no-edit > log 2>&1; echo; tail -n 15 log`` was refused as a skipped commit. The
semicolon was glued to ``2>&1``, so the line was never split and ``tail -n`` was read as ``git commit -n``.
"""

from __future__ import annotations

import pytest

from divineos.core.no_verify_cost import decide


def _denied(command: str) -> bool:
    return decide({"command": command}) is not None


@pytest.mark.parametrize(
    "command",
    [
        "git commit --no-edit > out.log 2>&1; tail -n 15 out.log",
        'git commit -m x; echo "done"; tail -n 5 out.log',
        "git commit -m x\ntail -n 5 out.log",
        "git commit -m x|tail -n 5",
        "git commit -m x&&sort -n numbers.txt",
        'git commit -m "fix (the -n case)"',
        "(git commit -m x); tail -n 5 out.log",
        "echo '$(git commit -n -m x)'",
        "git commit -m $(tail -n 1 msg.txt)",
    ],
)
def test_a_later_commands_dash_n_is_not_the_commits(command: str) -> None:
    assert not _denied(command)


@pytest.mark.parametrize(
    "command",
    [
        "echo ok; git commit -n -m x",
        "echo ok;git commit --no-verify -m x",
        "echo ok 2>&1;git commit -n -m x",
        "echo ok\ngit commit --no-verify -m x",
        "git commit -m x > out.log 2>&1 --no-verify",
        "git commit \\\n  --no-verify -m x",
        'git commit -m "one; two" -n',
        'git commit -m "line\nline" --no-verify',
        "git push origin main|cat;git commit -nm x",
        "(git commit -n -m x)",
        "out=$(git commit -n -m x)",
        "out=`git commit -n -m x`",
        "(git commit --no-verify -m x)",
        "out=$(git push --no-verify origin main)",
        "(cd a&&git commit -n -m x)",
        "cat <(git commit -n -m x)",
        "git commit -m $(date +%F) --no-verify",
        "git commit -m $(git log -1 --format=%s) -n",
        "git commit $(echo) --no-verify",
        "git commit -F <(echo hi) --no-verify",
        "git commit -m `date` --no-verify",
        "git push origin $(git branch --show-current) --no-verify",
        "git commit -m x `\n --no-verify",
        "git commit -m (Get-Content msg.txt) --no-verify",
        'echo "$(git commit -n -m x)"',
        'echo "`git commit -n -m x`"',
    ],
)
def test_a_real_skip_is_still_caught(command: str) -> None:
    assert _denied(command)
