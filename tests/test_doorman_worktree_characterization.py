"""The build-flow doorman and the folders that are not this house.

History, kept so the flip is not lost. Found building his asks' store
(2026-09-24): a whole module written in a worktree of this repository, and no
work item ever opened. The doorman resolved every path against REPO_ROOT, the
install's own tree, so a file in any other checkout -- a worktree of this very
repository included -- was "not code in this tree, not this gate's business."
Aether confirmed it through two doors. This file pinned that as a debt that
"flips in part 2 of dad_kept_and_known", and it stayed pinned for three months.

FLIPPED 2026-12-31, in the same commit that added the behaviour (never deleted
quietly): a worktree of this repository now counts as the house, and the real
worktree cases are in test_the_doorman_counts_the_houses_own_copies.py. What this
file still pins is the other side: a path in no git tree at all stays outside.

WHY NO FILES ARE CREATED. The first version built a fake worktree under
tmp_path and failed: this repo's conftest puts tmp_path INSIDE the repo, so
the "outside" tree was inside REPO_ROOT and the doorman rightly counted it.
The instrument was wrong, not the finding. The doorman only resolves path
strings, so a sibling path that never exists on disk is the honest probe --
and nothing is written outside the sandbox.
"""

from __future__ import annotations

from divineos.core import work_item_doorman as wid


def _sibling_checkout_file() -> str:
    """A code path in a checkout beside this one, as a worktree would be."""
    return str(
        wid.REPO_ROOT.parent / "wsomething-sibling-checkout" / "src" / "divineos" / "core" / "x.py"
    )


def test_a_code_file_in_no_git_tree_at_all_is_outside_the_house():
    path = _sibling_checkout_file()
    assert wid._repo_relative(path) is None
    assert wid.needs_an_item([path]) == ()


def test_the_same_file_in_the_install_tree_does_open_work():
    """The contrast that makes the pin mean something: same file, other tree."""
    code = wid.REPO_ROOT / "src" / "divineos" / "core" / "x.py"
    assert wid.needs_an_item([str(code)]) == ("src/divineos/core/x.py",)
