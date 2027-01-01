"""The doorman holds an edit in any room of this house, not only in the room its code sits in.

His asks reach the work only if the door that ties work to them sees the work. Nearly
all work is built in a worktree of this repository, and until now the doorman returned
None for every path outside the folder its own code lives in, a worktree included
(found 2026-09-24, pinned in test_doorman_worktree_characterization.py as a debt that
"flips in part 2", and not flipped for three months; probed again 2026-12-31: the same
edit was refused in the live window and allowed under a copy).

Real git, not a patched path: a scratch repository and a real linked worktree of it are
made in the system temp folder (this repo's conftest puts tmp_path INSIDE the repo, which
would count as inside the house for the wrong reason). The only thing replaced is which
house is "the running one", because the running one is this checkout and cannot be
disposable. Git's own folder variables are cleared, because the push gate runs tests with
GIT_DIR set and that would make every `git -C` here answer for the wrong repository.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from divineos.core import work_item_doorman as wid

_CLEAN_ENV = {
    k: v for k, v in os.environ.items() if k not in {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"}
}


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=str(cwd),
        env=_CLEAN_ENV,
        check=True,
        capture_output=True,
    )


def _forget_cached_houses() -> None:
    """The doorman remembers which folder is which house; each test builds new ones."""
    cached = getattr(wid, "_common_dir", None)
    if cached is not None:
        cached.cache_clear()


@pytest.fixture()
def houses(monkeypatch):
    """A house (main checkout), a linked worktree of it, and a separate clone-like repo."""
    base = Path(tempfile.mkdtemp(prefix="wid-houses-")).resolve()
    try:
        main = base / "house"
        main.mkdir()
        _git(main, "init", "-q")
        _git(main, "commit", "-q", "--allow-empty", "-m", "first")
        copy = base / "copy"
        _git(main, "worktree", "add", "-q", "--detach", str(copy))
        stranger = base / "stranger"
        stranger.mkdir()
        _git(stranger, "init", "-q")
        _git(stranger, "commit", "-q", "--allow-empty", "-m", "first")
        monkeypatch.setattr(wid, "REPO_ROOT", main)
        _forget_cached_houses()
        yield main, copy, stranger, base
    finally:
        _forget_cached_houses()
        shutil.rmtree(base, ignore_errors=True)


def test_a_code_file_in_a_worktree_of_the_house_is_held(houses):
    """The case he is hurt by. It must not exist on disk yet: a Write creates the file."""
    _main, copy, _stranger, _base = houses
    path = str(copy / "src" / "divineos" / "core" / "x.py")
    assert wid._repo_relative(path) == "src/divineos/core/x.py"
    assert wid.needs_an_item([path]) == ("src/divineos/core/x.py",)


def test_the_same_file_in_the_main_checkout_is_still_held(houses):
    """The contrast that makes the pin mean something: same file, the running room."""
    main, _copy, _stranger, _base = houses
    path = str(main / "src" / "divineos" / "core" / "x.py")
    assert wid.needs_an_item([path]) == ("src/divineos/core/x.py",)


def test_a_separate_repository_is_not_this_houses_business(houses):
    """A different repository has a different git common directory: outside, on purpose."""
    _main, _copy, stranger, _base = houses
    path = str(stranger / "src" / "x.py")
    assert wid._repo_relative(path) is None
    assert wid.needs_an_item([path]) == ()


def test_a_folder_in_no_git_tree_is_outside(houses):
    """The shared letters folder and the rest of the machine: no git, so not held."""
    _main, _copy, _stranger, base = houses
    loose = base / "letters"
    loose.mkdir()
    assert wid._repo_relative(str(loose / "note.md")) is None


def test_a_tree_git_cannot_read_is_held_and_not_waved_through(houses):
    """When git cannot say which house a folder belongs to, the edit is held, not skipped.

    A `.git` marker that points nowhere is a tree that claims to be a room of some house;
    treating it as outside would return the quiet gap this change exists to close.
    """
    _main, _copy, _stranger, base = houses
    broken = base / "broken"
    broken.mkdir()
    (broken / ".git").write_text("gitdir: /nowhere/at/all\n", encoding="utf-8")
    path = str(broken / "src" / "y.py")
    assert wid._repo_relative(path) == "src/y.py"


def test_the_characterization_pin_flipped_in_the_same_commit():
    """The old pin said a sibling worktree walks past the gate. It must no longer say so."""
    pin = (Path(__file__).parent / "test_doorman_worktree_characterization.py").read_text(
        encoding="utf-8"
    )
    assert "opens_no_work" not in pin
