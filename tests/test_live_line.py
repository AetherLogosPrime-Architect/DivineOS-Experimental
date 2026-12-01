"""The live-line check: are a branch's changes already running in the author's own tree? (src/divineos/core/live_line.py)

Dad, 2026-11-30: nothing should be pushed without us already using it in our workspace, fully wired and plugged in.
Draft: docs/drafts/nothing_leaves_my_house_until_it_runs_in_my_house_draft_2026-11-30.md (walked by 15 lenses, attacked by
Aether, then walked again as walk-4519604e252f before this first piece).

WHAT IS PINNED, each in a real temporary git repository, because the one case real history cannot make is the one that
matters: a change carried by cherry-pick lives in the live tree under another hash.

  * a branch that only adds documents is exempt, decided from the diff's file types (a script placed under docs/ is code);
  * a branch whose patches are all in the live tree is not missing anything even when the hashes differ (cherry-pick), and
    one patch missing from the live tree is named;
  * code with no test in the diff is refused in plain words (there is nothing to have sat in);
  * the diff's own tests must pass in the live tree: the runner is injected, and a failing run refuses;
  * a dark-surface check that was not run says so and is never read as a pass; one that finds a new dark entry refuses.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from divineos.core import live_line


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
def repo(tmp_path: Path) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.email", "t@example.com")
    _git(r, "config", "user.name", "t")
    _git(r, "config", "commit.gpgsign", "false")
    _commit(r, "README.md", "hello\n", "base")
    return r


def _branch(repo: Path, name: str) -> None:
    _git(repo, "switch", "-q", "-c", name, "main")


def _passing(_paths):  # a test runner that always passes
    return True


def _failing(_paths):
    return False


def _clean_dark(_repo):
    return []


def _assess(repo, branch, live, **kw):
    kw.setdefault("run_tests", _passing)
    kw.setdefault("new_dark", _clean_dark)
    return live_line.assess(repo, branch, live=live, base="main", **kw)


def test_a_branch_that_only_adds_documents_is_exempt(repo):
    _branch(repo, "plan")
    _commit(repo, "docs/drafts/a_plan.md", "an idea\n", "a plan")
    assert _assess(repo, "plan", "main").kind == "exempt"


def test_a_script_under_docs_is_code_not_a_document(repo):
    _branch(repo, "sneaky")
    _commit(repo, "docs/helper.py", "print('hi')\n", "a script in docs")
    assert _assess(repo, "sneaky", "main").kind != "exempt"


def test_a_patch_missing_from_the_live_tree_is_named(repo):
    _branch(repo, "feature")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    _commit(repo, "tests/test_a.py", "def test_a():\n    assert True\n", "test a")
    v = _assess(repo, "feature", "main")
    assert v.kind == "missing"
    assert len(v.patches_missing) == 2


def _carried_feature(repo: Path) -> None:
    """A feature branch whose two commits were cherry-picked onto a branch called live (other hashes, same patches)."""
    _branch(repo, "feature")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    _commit(repo, "tests/test_a.py", "def test_a():\n    assert True\n", "test a")
    first = _git(repo, "rev-parse", "HEAD~1")
    second = _git(repo, "rev-parse", "HEAD")
    _git(repo, "switch", "-q", "-c", "live", "main")
    # live has its own history, so the pick cannot fast-forward and must get new hashes
    _commit(repo, "LIVE.md", "own tree\n", "live moves")
    _git(repo, "cherry-pick", first, second)
    assert _git(repo, "rev-parse", "live") != second  # a different hash carries the same patch


def test_a_cherry_picked_patch_shows_as_present_under_another_hash(repo):
    """The made case: the branch's patches are in the live tree by cherry-pick, so the hashes differ."""
    _carried_feature(repo)
    v = _assess(repo, "feature", "live")
    assert v.patches_missing == []
    assert v.kind == "ready"


def _note(repo, branch, live):
    return live_line.house_note(repo, branch, live=live, base="main")


def test_the_board_note_says_docs_only_for_a_documents_branch(repo):
    _branch(repo, "plan")
    _commit(repo, "docs/drafts/a_plan.md", "an idea\n", "a plan")
    assert _note(repo, "plan", "main") == "docs only, nothing to run"


def test_the_board_note_never_says_all_zero_carried_for_an_empty_branch(repo):
    """A branch with nothing ahead of base must not read as a healthy 'all 0 carried'."""
    _branch(repo, "empty")
    assert _note(repo, "empty", "main") == "nothing new on this branch"


def test_the_board_note_says_all_carried_for_a_cherry_picked_branch(repo):
    """Patch identity, not hash: the carried branch reads carried under other hashes."""
    _carried_feature(repo)
    assert _note(repo, "feature", "live") == "all 2 changes carried in my tree"


def test_the_board_note_reads_the_single_change_case_aloud_correctly(repo):
    _branch(repo, "feature")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    only = _git(repo, "rev-parse", "HEAD")
    assert _note(repo, "feature", "main") == "1 of 1 change not in my tree"
    _git(repo, "switch", "-q", "-c", "live", "main")
    _commit(repo, "LIVE.md", "own tree\n", "live moves")
    _git(repo, "cherry-pick", only)
    assert _note(repo, "feature", "live") == "the 1 change is carried in my tree"


def test_a_branch_cut_from_a_newer_main_is_not_charged_with_mains_own_commits(repo):
    """The measurement itself: my live branch was cut from an older main, the pushed head from a newer
    one. Main's own new commit is not the branch's work, so only the branch's own commit is counted."""
    _git(repo, "switch", "-q", "-c", "live", "main")
    _git(repo, "switch", "-q", "main")
    _commit(repo, "MAIN_MOVED.md", "main moved\n", "main moves on")
    _git(repo, "switch", "-q", "-c", "feature", "main")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    assert _note(repo, "feature", "live") == "1 of 1 change not in my tree"
    assert live_line.patches_missing(repo, "feature", "live", base="main") != []
    assert len(live_line.patches_missing(repo, "feature", "live", base="main")) == 1


def test_every_board_state_has_a_phrase_and_the_set_is_closed():
    """A sixth state cannot be added without a phrase for it: each known kind renders."""
    assert set(live_line.HOUSE_KINDS) == {
        "docs-only",
        "nothing-new",
        "all-carried",
        "not-carried",
        "could-not-look",
    }
    for kind in live_line.HOUSE_KINDS:
        state = live_line.HouseState(kind, 1, 2)
        assert live_line.house_note_for(state)


def test_the_board_note_counts_what_is_not_carried(repo):
    _branch(repo, "feature")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    _commit(repo, "tests/test_a.py", "def test_a():\n    assert True\n", "test a")
    assert _note(repo, "feature", "main") == "2 of 2 changes not in my tree"


def test_the_board_note_counts_a_partial_carry(repo):
    """One change carried, one not: the count names the gap, not just 'missing'."""
    _branch(repo, "feature")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    first = _git(repo, "rev-parse", "HEAD")
    _commit(repo, "src/b.py", "y = 2\n", "add b")
    _git(repo, "switch", "-q", "-c", "live", "main")
    _commit(repo, "LIVE.md", "own tree\n", "live moves")
    _git(repo, "cherry-pick", first)
    assert _note(repo, "feature", "live") == "1 of 2 changes not in my tree"


def test_the_board_note_says_could_not_look_for_a_ref_git_cannot_read(repo):
    """Never 'carried' for a ref that does not exist: could not look is not a pass.
    This is also the case of a pushed head whose commit is not on this machine."""
    assert _note(repo, "no-such-branch", "main") == "could not look"
    assert _note(repo, "0123456789abcdef0123456789abcdef01234567", "main") == "could not look"


def test_the_board_state_carries_the_counts_so_the_door_never_parses_words(repo):
    """The push door (piece three) reuses the same numbers; the note only renders them."""
    _branch(repo, "feature")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    state = live_line.house_state(repo, "feature", live="main", base="main")
    assert (state.kind, state.not_carried, state.total) == ("not-carried", 1, 1)


def test_code_with_no_test_in_the_diff_is_refused_in_plain_words(repo):
    _branch(repo, "feature")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    _git(repo, "switch", "-q", "-c", "live", "main")
    _git(repo, "cherry-pick", _git(repo, "rev-parse", "feature"))
    v = _assess(repo, "feature", "live")
    assert v.kind == "missing"
    assert any("no test" in r for r in v.reasons)


def test_the_diffs_own_tests_must_pass_in_the_live_tree(repo):
    _carried_feature(repo)
    ok = _assess(repo, "feature", "live")
    bad = _assess(repo, "feature", "live", run_tests=_failing)
    assert ok.kind == "ready"
    assert bad.kind == "missing"
    assert any("tests did not pass" in r for r in bad.reasons)
    assert ok.tests == ["tests/test_a.py"]


def test_a_dark_check_that_was_not_run_is_never_read_as_a_pass(repo):
    _carried_feature(repo)
    v = _assess(repo, "feature", "live", new_dark=None)
    assert v.kind != "ready"
    assert any("dark-surface check was not run" in r for r in v.reasons)


def test_a_new_dark_entry_refuses(repo):
    _carried_feature(repo)
    v = _assess(repo, "feature", "live", new_dark=lambda _r: ["src/a.py"])
    assert v.kind == "missing"
    assert any("unplugged" in r and "src/a.py" in r for r in v.reasons)


# ---- what the second walk (walk-f46d1709e81a) changed in the plan ---------------------------------------------------


def test_a_mixed_diff_of_a_document_and_a_script_is_not_exempt(repo):
    """Minsky: when the checks disagree, exempt wins only if EVERY file is a document."""
    _branch(repo, "mixed")
    _commit(repo, "docs/note.md", "words\n", "a note")
    _commit(repo, "docs/tool.py", "print('x')\n", "a tool")
    assert _assess(repo, "mixed", "main").kind != "exempt"


def test_a_branch_that_merged_main_in_is_not_charged_with_mains_commits(repo):
    """Feathers: real branches merge main in; main's own commits are not the branch's missing patches."""
    _branch(repo, "feature")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    _commit(repo, "tests/test_a.py", "def test_a():\n    assert True\n", "test a")
    _git(repo, "switch", "-q", "main")
    _commit(repo, "NOTES.md", "main moved on\n", "main moves")
    _git(repo, "switch", "-q", "feature")
    _git(repo, "merge", "-q", "--no-edit", "main")
    _git(repo, "switch", "-q", "-c", "live", "main")
    # feature's own two commits are feature~2 and feature~1 (feature itself is the merge of main)
    _git(
        repo,
        "cherry-pick",
        _git(repo, "rev-parse", "feature~2"),
        _git(repo, "rev-parse", "feature~1"),
    )
    v = _assess(repo, "feature", "live")
    assert v.patches_missing == []


def test_an_unknown_branch_is_could_not_check_never_ready_and_never_missing(repo):
    """Foucault: exempt, ready and missing foreclose could-not-tell, and a git failure must not read as any of them."""
    v = _assess(repo, "no-such-branch", "main")
    assert v.kind == "could-not-check"
    assert v.reasons


def test_ready_is_reachable_only_when_every_input_is_green(repo):
    """Wayne: the invariant. Over every combination of the inputs, ready appears exactly once: all green."""
    import itertools

    _carried_feature(repo)
    ready_cases = []
    for tests_pass, dark_state in itertools.product([True, False], ["clean", "dirty", "not-run"]):
        dark = {"clean": _clean_dark, "dirty": lambda _r: ["src/a.py"], "not-run": None}[dark_state]
        v = _assess(
            repo, "feature", "live", run_tests=_passing if tests_pass else _failing, new_dark=dark
        )
        if v.kind == "ready":
            ready_cases.append((tests_pass, dark_state))
    assert ready_cases == [(True, "clean")]


def test_the_plain_word_text_says_what_to_do_and_uses_no_git_words(repo):
    """Tannen and Hawking: the reasons are read by me when I am about to push, tired, in plain words that say what to
    do next, and the same text goes to the door, the board and the auditor."""
    _branch(repo, "feature")
    _commit(repo, "src/a.py", "x = 1\n", "add a")
    v = _assess(repo, "feature", "main", new_dark=None)
    text = v.describe().lower()
    assert "carry it in" in text and "add a test" in text
    for banned in ("cherry", "hash", "sha"):
        assert banned not in text


def test_the_text_never_claims_live_or_plugged_in(repo):
    """Wittgenstein: ran here means three concrete things. It does not mean live (fires by itself in a real turn)."""
    _carried_feature(repo)
    ready = _assess(repo, "feature", "live").describe().lower()
    missing = _assess(repo, "feature", "main").describe().lower()
    for text in (ready, missing):
        assert "live" not in text and "plugged in" not in text
    assert "ran here" in ready
