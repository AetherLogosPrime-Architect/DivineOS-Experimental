"""The push check reads a folder variable the command itself assigns, and says so when it cannot.

2026-12-04, twice, pushing to the Vault: the work copy was written as a shell variable, the check
could not read it, measured the session folder (23 commits behind main) and blocked a branch that
was level. Its stderr told the truth (named but not a git tree) and the verdict went on to judge the
wrong tree anyway. walk-39860664f5ad; draft the_push_check_resolves_a_folder_variable_or_says_it_could_not_look.

Plain assignments typed in the same command are resolved; nothing else is: no command substitution,
no expansion, nothing executed. The literal `git -C <folder> push` form is the control in every group.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from divineos.core.push_detection import push_cwd


@pytest.fixture()
def tree(tmp_path: Path) -> str:
    folder = tmp_path / "work tree"  # a space in the path is the case that bit
    folder.mkdir()
    subprocess.run(["git", "init", "-q", str(folder)], check=True, timeout=60)
    return folder.as_posix()


def test_the_literal_folder_form_is_the_control(tree: str) -> None:
    assert push_cwd(f'git -C "{tree}" push -q vault x', windows=False) == tree


@pytest.mark.parametrize(
    "template",
    [
        'W="{t}"; git -C "$W" push -q vault x',
        'W="{t}" && git -C "$W" push -q vault x',
        'W="{t}"; git -C "${{W}}" push -q vault x',
        'W="{t}"; cd "$W" && git push -q vault x',
        '(W="{t}"; git -C "$W" push -q vault x)',
    ],
)
def test_a_variable_assigned_in_the_same_command_is_resolved(tree: str, template: str) -> None:
    command = template.format(t=tree)
    assert push_cwd(f'git -C "{tree}" push x', windows=False) == tree  # control alive
    assert push_cwd(command, windows=False) == tree, command


@pytest.mark.parametrize(
    "template",
    [
        'git -C "$W" push -q vault x',  # never assigned
        'git -C "$W" push -q vault x; W="{t}"',  # assigned AFTER the push
        'false || W="{t}"; git -C "$W" push -q vault x',  # may not have run
        'W=; git -C "$W" push -q vault x',  # empty
        # More than one mention, or one that may not run, is not followed (Aletheia).
        'W="/does/not/exist"; W="{t}"; git -C "$W" push -q vault x',
        'W="{t}"\nW=/elsewhere\ngit -C "$W" push -q vault x',
        'W="{t}"; export W=/elsewhere; git -C "$W" push -q vault x',
        'W="{t}"; if true; then W=/elsewhere; fi; git -C "$W" push -q vault x',
        'W="{t}"; echo /elsewhere | read W; git -C "$W" push -q vault x',
        'W="{t}" || W=/elsewhere; git -C "$W" push -q vault x',
        'W="{t}"; true && W=/elsewhere; git -C "$W" push -q vault x',
        'if false; then echo; W="{t}"; fi; git -C "$W" push -q vault x',
        'W=$(pwd); git -C "$W" push -q vault x',  # command substitution is never run
        'W="$(echo {t})"; git -C "$W" push -q vault x',
        'W="{t}/*"; git -C "$W" push -q vault x',  # a glob is not a folder
        'for d in a b; do git -C "$d" push -q vault x; done',  # a loop variable
    ],
)
def test_anything_the_command_does_not_plainly_assign_stays_unread(
    tree: str, template: str
) -> None:
    assert push_cwd(f'git -C "{tree}" push x', windows=False) == tree  # control alive
    assert push_cwd(template.format(t=tree), windows=False) is None, template


def test_an_unreadable_variable_says_which_one_and_what_to_do(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert push_cwd('git -C "$W" push -q vault x', windows=False) is None
    err = capsys.readouterr().err
    assert "$W" in err
    assert "assign" in err, err  # names the one-line cure, not just the fact
