"""The newest confirm decides, and a whitespace-only edit is not "the same change" (Aletheia's hold on #864).

Draft docs/drafts/the_newest_confirm_and_the_exact_patch_id_draft_2026-12-20.md, walk walk-9c86f5106788. Her two
faults, reproduced here on real git and a real store, not patched lists:

1. `anchor_state_for_round` read the LAST confirm of a newest-first list, i.e. the OLDEST, so a fresh confirm filed
   in the same round (the very remedy the refusal prints) never cleared the refusal.
2. `git patch-id --stable` ignores whitespace, so a dedent, a tab turned to spaces, or a YAML key moved up one level
   read as "the same change after a catch-up".
"""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

import pytest

from divineos.cli.audit_commands import (
    _anchor_after,
    _newest_confirm,
    anchor_state_for_round,
    compute_branch_patch_id,
    validate_external_confirm_inputs,
)


def _git(cwd: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.strip()


@dataclass
class _Finding:
    actor: str
    title: str = "CONFIRMS: the change"
    description: str = ""
    created_at: float = 0.0


def _repo(tmp_path: Path, monkeypatch, name: str, base: str, v1: str) -> Path:
    """A bare origin, a clone with `name` = `base` on main, and a pushed `feature` branch where it reads `v1`."""
    origin = tmp_path / "origin.git"
    origin.mkdir()
    _git(origin, "init", "--bare", "-b", "main")
    work = tmp_path / "work"
    _git(tmp_path, "clone", str(origin), str(work))
    (work / name).write_bytes(base.encode("utf-8"))
    _git(work, "add", ".")
    _git(work, "commit", "-m", "base")
    _git(work, "push", "origin", "HEAD:main")
    _git(work, "checkout", "-b", "feature")
    (work / name).write_bytes(v1.encode("utf-8"))
    _git(work, "commit", "-am", "the reviewed change")
    _git(work, "push", "origin", "feature")
    _git(work, "fetch", "origin")
    monkeypatch.chdir(work)
    return work


def _anchors(work: Path, *, with_exact: bool = True) -> str:
    tree = _git(work, "rev-parse", "origin/feature^{tree}")
    stable = compute_branch_patch_id("origin/feature", "origin/main")
    text = f"Tree {tree} patch-id {stable}"
    if with_exact:
        exact = compute_branch_patch_id("origin/feature", "origin/main", verbatim=True)
        text += f" verbatim-patch-id {exact}"
    return text + " git-version 2.45.0"


def _edit_and_push(
    work: Path, name: str, text: str, message: str = "edit after the confirm"
) -> None:
    (work / name).write_bytes(text.encode("utf-8"))
    _git(work, "commit", "-am", message)
    _git(work, "push", "origin", "feature")
    _git(work, "fetch", "origin")


def _state(description: str):
    findings = [_Finding(actor="aletheia", description=description)]
    with patch("divineos.core.watchmen.store.list_findings", return_value=findings):
        return anchor_state_for_round("round-fake12345", "feature")


# --- fault 1: the newest confirm, in a REAL store ------------------------------------------------------


def test_the_newest_confirm_is_picked_by_its_time_not_by_its_place_in_the_list():
    old = _Finding(actor="aletheia", description="old", created_at=100.0)
    new = _Finding(actor="aletheia", description="new", created_at=200.0)
    # position and age disagree in BOTH orders: the answer must not depend on the order given
    assert _newest_confirm([new, old]).description == "new"
    assert _newest_confirm([old, new]).description == "new"


def test_two_confirms_at_one_instant_pick_the_first_listed_deterministically():
    a = _Finding(actor="aletheia", description="a", created_at=5.0)
    b = _Finding(actor="aletheia", description="b", created_at=5.0)
    assert _newest_confirm([a, b]).description == "a"
    assert _newest_confirm([b, a]).description == "b"


def test_a_fresh_confirm_filed_in_the_same_round_clears_the_refusal_on_a_real_store(
    tmp_path, monkeypatch
):
    from divineos.core.knowledge import init_knowledge_table
    from divineos.core.ledger import init_db
    from divineos.core.watchmen._schema import init_watchmen_tables
    from divineos.core.watchmen.store import submit_finding, submit_round

    init_db()
    init_knowledge_table()
    init_watchmen_tables()
    work = _repo(tmp_path, monkeypatch, "change.txt", "base\n", "the reviewed change\n")
    round_id = submit_round(actor="aletheia", focus="PR 864 test round")

    def confirm(description: str) -> None:
        submit_finding(
            round_id=round_id,
            actor="aletheia",
            severity="INFO",
            category="INTEGRITY",
            title="CONFIRMS PR #864 (external-AI review, aletheia)",
            description=description,
            tags=["external-confirm"],
        )

    confirm(_anchors(work))  # her yes at v1
    assert anchor_state_for_round(round_id, "feature")[0] == "holds"
    _edit_and_push(work, "change.txt", "the reviewed change, edited after her yes\n")
    assert anchor_state_for_round(round_id, "feature")[0] == "stale", (
        "the branch moved, so the old confirm is stale"
    )
    time.sleep(0.05)  # the fresh confirm must be strictly newer than the first
    confirm(_anchors(work))  # exactly what the refusal tells the operator to do
    state, detail = anchor_state_for_round(round_id, "feature")
    assert state == "holds", (
        f"a fresh confirm in the same round must clear the refusal, got {state}: {detail}"
    )


# --- fault 2: whitespace the stable id cannot see ------------------------------------------------------

_CASES = {
    "a python line dedented out of its loop": (
        "m.py",
        "for i in range(3):\n    a = i\n",
        "for i in range(3):\n    a = i\n    done = True\n",
        "for i in range(3):\n    a = i\ndone = True\n",
    ),
    "a makefile recipe turned from a tab into spaces": (
        "Makefile",
        "all:\n\ttrue\n",
        "all:\n\techo hi\n",
        "all:\n        echo hi\n",
    ),
    "a yaml key moved up one level": (
        "c.yaml",
        "a:\n  b: 1\n",
        "a:\n  b: 1\n  c: 2\n",
        "a:\n  b: 1\nc: 2\n",
    ),
}


@pytest.mark.parametrize("label", list(_CASES), ids=list(_CASES))
def test_a_whitespace_only_edit_is_stale_not_holds(label, tmp_path, monkeypatch):
    name, base, v1, v2 = _CASES[label]
    work = _repo(tmp_path, monkeypatch, name, base, v1)
    anchors = _anchors(work)
    stable_before = compute_branch_patch_id("origin/feature", "origin/main")
    exact_before = compute_branch_patch_id("origin/feature", "origin/main", verbatim=True)
    _edit_and_push(work, name, v2)
    # the control: the fixture really is a whitespace-only edit (stable cannot see it, exact can), so this
    # test cannot pass by the edit being something else
    assert compute_branch_patch_id("origin/feature", "origin/main") == stable_before
    assert compute_branch_patch_id("origin/feature", "origin/main", verbatim=True) != exact_before
    state, detail = _state(anchors)
    assert state == "stale", (
        f"{label} changes what the file does and must not read as the same change: {detail}"
    )
    assert "whitespace" in detail.lower(), (
        "the refusal says in words that the whitespace is what differs"
    )


def test_a_changed_word_is_still_stale(tmp_path, monkeypatch):
    work = _repo(tmp_path, monkeypatch, "change.txt", "base\n", "the reviewed change\n")
    anchors = _anchors(work)
    _edit_and_push(work, "change.txt", "a different change\n")
    assert _state(anchors)[0] == "stale"


def test_a_clean_catch_up_still_holds_with_the_exact_id_recorded(tmp_path, monkeypatch):
    """The treadmill must not come back: main moves, the change does not, and the exact id agrees."""
    work = _repo(tmp_path, monkeypatch, "m.py", "x = 1\n", "x = 1\ny = 2\n")
    anchors = _anchors(work)
    _git(work, "checkout", "main")
    (work / "elsewhere.txt").write_text("unrelated work on main\n", encoding="utf-8")
    _git(work, "add", ".")
    _git(work, "commit", "-m", "main moves")
    _git(work, "push", "origin", "main")
    _git(work, "checkout", "feature")
    _git(work, "merge", "main", "-m", "catch up")
    _git(work, "push", "origin", "feature")
    _git(work, "fetch", "origin")
    assert _git(work, "rev-parse", "origin/feature^{tree}") not in anchors
    state, detail = _state(anchors)
    assert state == "holds", f"a catch-up that leaves the change alone must hold: {detail}"


def test_an_old_confirm_with_no_exact_id_still_holds_and_says_it_matched_ignoring_whitespace(
    tmp_path, monkeypatch
):
    work = _repo(tmp_path, monkeypatch, "m.py", "x = 1\n", "x = 1\ny = 2\n")
    anchors = _anchors(work, with_exact=False)
    _git(work, "checkout", "main")
    (work / "elsewhere.txt").write_text("unrelated\n", encoding="utf-8")
    _git(work, "add", ".")
    _git(work, "commit", "-m", "main moves")
    _git(work, "push", "origin", "main")
    _git(work, "checkout", "feature")
    _git(work, "merge", "main", "-m", "catch up")
    _git(work, "push", "origin", "feature")
    _git(work, "fetch", "origin")
    state, detail = _state(anchors)
    assert state == "holds"
    assert "ignoring whitespace" in detail.lower() and "predates" in detail.lower()


def test_a_confirm_with_an_exact_id_and_a_current_one_that_cannot_be_computed_is_cannot_check(
    tmp_path, monkeypatch
):
    work = _repo(tmp_path, monkeypatch, "m.py", "x = 1\n", "x = 1\ny = 2\n")
    anchors = _anchors(work)
    _edit_and_push(work, "m.py", "x = 1\ny = 2\n\n")  # tree moves; stable id may or may not
    real = compute_branch_patch_id

    def no_exact(branch_ref, main_ref="origin/main", verbatim=False):
        return None if verbatim else real(branch_ref, main_ref)

    with patch("divineos.cli.audit_commands.compute_branch_patch_id", side_effect=no_exact):
        state, detail = _state(anchors)
    assert state != "holds", "could not check is never a pass"


def test_the_exact_id_does_not_depend_on_autocrlf(tmp_path, monkeypatch):
    work = _repo(tmp_path, monkeypatch, "m.txt", "one\n", "one\ntwo\n")
    ids = set()
    for setting in ("true", "false", "input"):
        _git(work, "config", "core.autocrlf", setting)
        ids.add(compute_branch_patch_id("origin/feature", "origin/main", verbatim=True))
    assert len(ids) == 1, (
        "git diff between commits reads stored objects, so autocrlf must not enter the id"
    )


# --- the pure ladder ------------------------------------------------------------------------------------

_A = "a" * 40
_B = "b" * 40
_C = "c" * 40
_D = "d" * 40


def test_the_ladder_refuses_when_the_stable_id_matches_but_the_exact_one_differs():
    ok, reason, basis = validate_external_confirm_inputs(
        actor="aletheia",
        claimed_tree=_A,
        actual_tree=_B,
        claimed_patch_id=_C,
        actual_patch_id=_C,
        claimed_verbatim=_D,
        actual_verbatim=_A,
    )
    assert not ok and basis == "" and "whitespace" in reason.lower()


def test_the_ladder_holds_when_both_ids_match_after_a_catch_up():
    ok, _reason, basis = validate_external_confirm_inputs(
        actor="aletheia",
        claimed_tree=_A,
        actual_tree=_B,
        claimed_patch_id=_C,
        actual_patch_id=_C,
        claimed_verbatim=_D,
        actual_verbatim=_D,
    )
    assert ok and basis == "patch-id-after-catchup"


def test_the_ladder_refuses_when_the_exact_id_was_recorded_and_cannot_be_computed_now():
    ok, reason, _basis = validate_external_confirm_inputs(
        actor="aletheia",
        claimed_tree=_A,
        actual_tree=_B,
        claimed_patch_id=_C,
        actual_patch_id=_C,
        claimed_verbatim=_D,
        actual_verbatim=None,
    )
    assert not ok and "exact" in reason.lower()


def test_the_exact_id_is_read_back_by_its_own_label_and_not_mistaken_for_the_stable_one():
    description = f"Tree {_A} patch-id {_C} verbatim-patch-id {_D} git-version 2.45.0"
    assert _anchor_after(description, "patch-id") == _C
    assert _anchor_after(description, "verbatim-patch-id") == _D
