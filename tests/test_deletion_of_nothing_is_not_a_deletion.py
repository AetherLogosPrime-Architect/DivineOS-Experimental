"""Deleting nothing is not a deletion.

``rm -rf <folder>`` on a folder that is already gone used to be held by the
delete door, which then asked for a justification (what, why, what was
investigated, what was extracted) for removing nothing. The rule under test: when
EVERY target of an ``rm`` is absent on disk, there is nothing to lose and the
door lets it through. The controls matter as much as the frees: an existing
target is still held, and one existing target beside a missing one is still held.
"""

from __future__ import annotations

import ntpath
import os
from pathlib import Path

import pytest

from divineos.core import deletion_discipline as dd


@pytest.fixture(autouse=True)
def _isolate_justifications(tmp_path, monkeypatch):
    """No stored justification may clear a block here; every verdict is the door's own."""
    monkeypatch.setattr(dd, "marker_path", lambda name: tmp_path / name)


@pytest.fixture
def house_folder(tmp_path, monkeypatch):
    """A real folder that the door does NOT read as ephemeral.

    The ephemeral list frees anything under a temp, build or dist folder, so the
    folder is named RELATIVELY from inside its parent. An absolute path inside the
    checkout is not enough: the upload checks run from a copy of the repository
    under the system temp folder, where every absolute path reads as throwaway.
    """
    monkeypatch.chdir(tmp_path)
    folder = Path("keep_me_folder")
    folder.mkdir()
    return folder


def _block(command: str):
    """The gate, told where the shell stands, as the hook payload tells it."""
    return dd.block_reason(command, cwd=os.getcwd())


def _judge(command: str):
    return dd.is_destructive_deletion(command, os.getcwd())


def _missing(folder: Path) -> str:
    return (folder / "already_gone_folder").as_posix()


def test_rm_rf_of_a_missing_folder_passes(house_folder):
    command = f"rm -rf {_missing(house_folder)}"
    assert _judge(command) == (False, None)
    assert _block(command) is None


def test_every_target_missing_passes(house_folder):
    command = f"rm -rf {_missing(house_folder)} {(house_folder / 'also_gone').as_posix()}"
    assert _block(command) is None


def test_quoted_missing_target_passes(house_folder):
    command = f'rm -rf "{_missing(house_folder)}"'
    assert _block(command) is None


def test_every_clause_of_a_compound_missing_passes(house_folder):
    command = f"rm -rf {_missing(house_folder)} && rm -rf {(house_folder / 'also_gone').as_posix()}"
    assert _block(command) is None


def test_rm_rf_of_an_existing_folder_is_still_held(house_folder):
    """CONTROL: the folder is there, so removing it loses something."""
    command = f"rm -rf {house_folder.as_posix()}"
    destructive, hint = _judge(command)
    assert destructive and hint == "rm recursive/force"
    assert _block(command) is not None


def test_one_existing_one_missing_is_still_held(house_folder):
    """CONTROL: a missing target must not launder the existing one beside it."""
    assert _block(f"rm -rf {_missing(house_folder)} {house_folder.as_posix()}") is not None
    assert _block(f"rm -rf {house_folder.as_posix()} {_missing(house_folder)}") is not None


def test_a_second_rm_clause_that_exists_is_still_held(house_folder):
    """CONTROL: only the first rm used to be read; a later one must count too."""
    assert (
        _block(f"rm -rf {_missing(house_folder)} && rm -rf {house_folder.as_posix()}") is not None
    )
    assert _block(f"rm -rf {_missing(house_folder)}; rm -rf {house_folder.as_posix()}") is not None


def test_a_broken_symlink_counts_as_existing(house_folder):
    """CONTROL: a dangling link is still something on disk that rm would remove."""
    link = house_folder / "dangling"
    # link-target-outside-tmp: not outside; the target is a missing name inside this test's own temp folder, so cleanup walks nothing
    try:
        link.symlink_to(house_folder / "nowhere")
    except OSError:
        pytest.skip("this account may not make links on this machine")
    assert _block(f"rm -rf {link.as_posix()}") is not None


@pytest.mark.parametrize(
    "tail",
    ["*", "$SOME_DIR", "$(pwd)/x", "`pwd`/x", "~/no_such_folder_anywhere/*", "{a,b}"],
)
def test_targets_that_cannot_be_read_are_held(house_folder, tail):
    """CONTROL: a glob, variable or substitution is not provably missing."""
    assert _block(f"rm -rf {house_folder.as_posix()}/{tail}") is not None


def test_a_cd_before_a_relative_target_is_held():
    """CONTROL: after a cd the relative target means somewhere this check cannot see."""
    assert _block("cd somewhere && rm -rf no_such_relative_folder_xyz") is not None


def test_no_target_at_all_is_still_held():
    """CONTROL: nothing to check is not the same as everything missing."""
    assert _block("rm -rf") is not None


def test_branch_deletions_are_untouched():
    """The rule is about files on disk; git deletions keep their own door."""
    assert _block("git branch -D some-branch-that-does-not-exist") is not None
    assert _block("git push origin --delete some-branch") is not None


# --- Git Bash spellings on native Windows -------------------------------------------
#
# Second-reader finding: a command typed in Git Bash names a folder as ``/c/Users/x``.
# Native Windows Python cannot see that spelling, so ``lexists`` answered "absent" for a
# folder that was there, and ``rm -rf`` of an existing folder was freed. The rule: turn
# the Git Bash spelling into the native one BEFORE asking, and a path that cannot be
# turned (or cannot be read) is not proven missing, so the door stays shut. Real Windows
# is not available where these run: the spelling rule is a pure function with the
# platform passed in, and the end-to-end cases give the door a Windows-shaped view of the
# disk (the one dependency faked is the answer to "is anything there").


@pytest.mark.parametrize(
    ("typed", "native"),
    [
        ("/c/Users/x/folder", "C:/Users/x/folder"),
        ("/C/Users/x", "C:/Users/x"),
        ("/d/a", "D:/a"),
        ("/cygdrive/c/Users/x", "C:/Users/x"),
        ("/c", "C:/"),
        ("/c/", "C:/"),
        ("C:/already/native", "C:/already/native"),
        ("C:\\already\\native", "C:\\already\\native"),
        ("relative/folder", "relative/folder"),
    ],
)
def test_git_bash_spellings_become_native_on_windows(typed, native):
    assert dd._native_path(typed, windows=True) == native


@pytest.mark.parametrize(
    "typed", ["/tmp/x", "/home/me", "/cd/x", "/cygdrive", "//server/share", "\\\\server\\share"]
)
def test_a_leading_slash_that_is_not_a_drive_cannot_be_read_on_windows(typed):
    assert dd._native_path(typed, windows=True) is None


def test_the_spelling_is_left_alone_off_windows():
    assert dd._native_path("/c/Users/x", windows=False) == "/c/Users/x"
    assert dd._native_path("/tmp/x", windows=False) == "/tmp/x"


@pytest.fixture
def windows_view(monkeypatch):
    """The door running on native Windows, where only ``C:/...`` spellings can be seen."""
    present = {"C:/keep/me"}
    monkeypatch.setattr(dd, "_running_on_windows", lambda: True)
    # Without this the pretence is half: on Linux "C:/..." is not an absolute path, so it
    # was joined to the shell's folder and read as missing (CI, 2026-12-25).
    monkeypatch.setattr(dd.os.path, "isabs", ntpath.isabs)
    monkeypatch.setattr(dd.os.path, "lexists", lambda p: p.replace("\\", "/") in present)
    return present


def test_an_existing_folder_typed_the_git_bash_way_is_held_on_windows(windows_view):
    """THE DEFECT: the bare ``/c/...`` spelling used to read as absent and be freed."""
    assert _block("rm -rf /c/keep/me") is not None
    assert _block("rm -rf '/c/keep/me'") is not None
    assert _block("rm -rf /c/gone /c/keep/me") is not None


def test_a_missing_folder_typed_the_git_bash_way_is_still_free_on_windows(windows_view):
    assert _block("rm -rf /c/keep/gone") is None


def test_a_path_that_cannot_be_converted_is_held_on_windows(windows_view):
    # /tmp would be freed by the separate temporary-folder rule, so use paths it does not cover
    assert _block("rm -rf /home/me/some_folder_xyz") is not None
    assert _block("rm -rf /opt/some_folder_xyz") is not None
    assert _block("rm -rf //server/share/x") is not None


@pytest.mark.parametrize("failure", [OSError("denied"), ValueError("embedded null byte")])
def test_a_path_that_cannot_be_read_keeps_the_door_shut(monkeypatch, failure):
    def _cannot_look(_path):
        raise failure

    monkeypatch.setattr(dd.os.path, "lexists", _cannot_look)
    assert _block("rm -rf some_folder_that_will_not_be_read") is not None


@pytest.mark.parametrize(
    "command",
    [
        'rm -rf gone #"\nrm -rf {folder}\n#"',
        'rm -rf gone\\"; rm -rf {folder}; echo \\"',
        "ln -s {folder} gone && rm -rf gone",
        "git worktree add gone && rm -rf gone",
    ],
)
def test_a_command_not_read_completely_is_held(house_folder, command):
    """Aletheia's hold, 2026-12-24: the splitter knew neither comments nor backslashes."""
    assert _block(command.format(folder=house_folder.as_posix())) is not None
