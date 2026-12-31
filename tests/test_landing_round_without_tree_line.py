"""The clerk says why a hand-made round cannot be matched to a head.

A round filed by hand has no `tree-hash:` line, so the clerk silently counts it as no
match and the fix shows as unconfirmed with no hint of the cause. It cost a night.
Matching is unchanged; only the explanation is added.
"""

from __future__ import annotations

import pytest

from divineos.core.landing_homework import her_confirm_filed_at, rounds_without_tree_line
from divineos.core.watchmen.store import list_rounds, submit_round

TREE = "39a1a9b5727b5e7c8ce767aae8d842be2dee330d"


def _says(pr: int) -> list[str]:
    return rounds_without_tree_line(pr, list_rounds(limit=500))


def test_a_round_naming_the_pr_without_the_line_is_explained() -> None:
    rid = submit_round("user", "PR 812 hand made round, branch x: Andrew confirms")
    assert _says(812) == [
        f"round {rid} has no tree-hash line: it cannot be matched to a head; "
        "file a new round with the designed first call"
    ]


def test_a_round_with_the_line_gets_no_explanation() -> None:
    submit_round("aletheia", "PR 813 clerk made", notes=f"tree-hash: {TREE}; patch-id: x")
    assert _says(813) == []


def test_a_pr_with_no_round_gets_no_false_explanation() -> None:
    submit_round("user", "PR 900 something else entirely")
    assert _says(814) == []


@pytest.mark.parametrize(
    "focus",
    ["pull 5 commits", "issue#7 fixed", "pr 7th attempt", "pull 7 times"],
)
def test_a_number_that_does_not_stand_alone_does_not_name_the_pr(focus: str) -> None:
    from divineos.core.landing_homework import _names_pr

    for pr in (5, 7):
        assert not _names_pr(pr).search(focus), (focus, pr)


@pytest.mark.parametrize(
    "focus",
    [
        "PR 7 changes the clerk warning",
        "PR 7 files a round",
        "PR 7 issues a warning",
        "pr 7 items are listed in the note",
        "pull request 7 days later was merged",
    ],
)
def test_a_count_word_after_pr_is_also_a_verb_so_it_never_hides_the_pr(focus: str) -> None:
    """Aria's cold read of #832: the count exclusion dropped `PR 7 changes the clerk warning`, so a round
    written like that was not found and the clerk went quiet, the direction that hides. After `PR` or
    `pull request` the number names the PR whatever word follows; only the bare git word `pull` keeps
    the count exclusion (`pull 5 commits`)."""
    from divineos.core.landing_homework import _names_pr

    assert _names_pr(7).search(focus), focus


@pytest.mark.parametrize(
    "focus",
    [
        "pull-request 7",
        "PR No. 7",
        "pr/7",
        "https://github.com/o/r/pull/7",
        "#7",
        "PR 7",
        "PR-7",
        "pr7",
        "pull request 7: fix",
        "(#7)",
        "owner/DivineOS#7",
        "some-org/repo.name#7",
    ],
)
def test_every_way_of_writing_the_pr_still_names_it(focus: str) -> None:
    from divineos.core.landing_homework import _names_pr

    assert _names_pr(7).search(focus), focus


@pytest.mark.parametrize("focus", ["see the PR. 7 files changed", "this is the pr. 7 tests run"])
def test_a_full_stop_ends_the_sentence_so_the_next_number_is_not_the_pr(focus: str) -> None:
    from divineos.core.landing_homework import _names_pr

    assert not _names_pr(7).search(focus), focus


def test_a_longer_pr_number_is_not_this_pr() -> None:
    submit_round("user", "PR 8120 hand made")
    assert _says(812) == []


# --- the warning must agree with the matcher it speaks for (Aria's cold read, 2026-11-03) ---------------------
# "cannot be matched to a head" is a claim about her_confirm_filed_at, which reads the round's NOTES and the
# exact text "tree-hash: <tree>" (one space, lowercase tree). The warning may not be looser than that, or it
# stays silent about a round the clerk will still refuse.


class _Round:
    def __init__(self, focus: str, notes: str, round_id: str = "round-test") -> None:
        self.focus, self.notes, self.round_id = focus, notes, round_id


class _Finding:
    actor = "aletheia"
    tags = ["external-confirm"]
    created_at = 1_700_000_000.0


_FORMS = {
    "the clerk's own form, in the notes": ("PR 50 hand made", f"tree-hash: {TREE}", True),
    "no space after the colon": ("PR 50 hand made", f"tree-hash:{TREE}", False),
    "two spaces after the colon": ("PR 50 hand made", f"tree-hash:  {TREE}", False),
    "capital letters in the label": ("PR 50 hand made", f"Tree-Hash: {TREE}", False),
    "the line is only in the focus": (f"PR 50 tree-hash: {TREE}", "", False),
    "an eight-character abbreviation": ("PR 50 hand made", "tree-hash: 39a1a9b5", False),
    "no line at all": ("PR 50 hand made", "just notes", False),
}


class _Status:
    def __init__(self, label: str) -> None:
        self.label, self.detail, self.next_step = label, "detail", "next"


def _listing(monkeypatch, label: str, prs: list[dict], rounds_error: bool = False) -> str:
    """Run `divineos landing` through click with the outside world faked and the real warning wired in."""
    import click
    from click.testing import CliRunner

    from divineos.cli import landing_commands as lc

    monkeypatch.setattr(lc, "open_prs", lambda: prs)
    monkeypatch.setattr(lc, "_held_by_pr", lambda: {})
    monkeypatch.setattr(lc, "read_letters", lambda: [])
    monkeypatch.setattr(
        lc, "classify_pile", lambda p, letters, today, held: [(x, _Status(label)) for x in p]
    )
    if rounds_error:

        def _boom(limit: int = 500):
            raise OSError("store unreadable")

        monkeypatch.setattr(lc, "list_rounds", _boom)
    group = click.Group()
    lc.register(group)
    result = CliRunner().invoke(group, ["landing"])
    assert result.exit_code == 0, result.output
    return result.output


def test_the_listing_explains_a_round_missing_the_line_under_its_pr(monkeypatch) -> None:
    from divineos.core.landing_status import NEVER_TOLD

    rid = submit_round("user", "PR 61 hand made round")
    out = _listing(monkeypatch, NEVER_TOLD, [{"number": 61, "headRefName": "x"}])
    assert f"round {rid} has no tree-hash line" in out


def test_the_listing_is_quiet_about_a_pr_that_is_already_confirmed(monkeypatch) -> None:
    from divineos.core.landing_status import CONFIRMED

    submit_round("user", "PR 62 hand made round")
    out = _listing(monkeypatch, CONFIRMED, [{"number": 62, "headRefName": "x"}])
    assert "has no tree-hash line" not in out


def test_the_listing_says_so_when_the_rounds_cannot_be_read(monkeypatch) -> None:
    from divineos.core.landing_status import NEVER_TOLD

    out = _listing(monkeypatch, NEVER_TOLD, [{"number": 63, "headRefName": "x"}], rounds_error=True)
    assert "Could not read the audit rounds" in out and "not a clean bill" in out


@pytest.mark.parametrize(
    "focus",
    [
        "pull 50 hand made",
        "PR-50 hand made",
        "pr50 hand made",
        "pull request 50 hand made",
        "Pull Request #50",
    ],
)
def test_every_way_of_writing_the_pr_is_named(focus: str) -> None:
    assert rounds_without_tree_line(50, [_Round(focus, "just notes")]) != []


@pytest.mark.parametrize("focus", ["pull 500 hand made", "PR-501", "pr5", "pull request 5"])
def test_other_pr_numbers_are_not_named(focus: str) -> None:
    assert rounds_without_tree_line(50, [_Round(focus, "just notes")]) == []


OLDER = "1" * 40


def test_a_round_for_an_older_head_is_explained_when_the_tree_is_given() -> None:
    older = _Round("PR 50 hand made", f"tree-hash: {OLDER}", "round-old")
    assert her_confirm_filed_at(older.notes, [_Finding()], TREE) is None
    said = rounds_without_tree_line(50, [older], TREE)
    assert len(said) == 1 and "round-old" in said[0] and "different tree" in said[0]
    assert "has no tree-hash line" not in said[0]


def test_a_round_for_this_head_is_not_explained_even_with_the_tree() -> None:
    mine = _Round("PR 50 hand made", f"tree-hash: {TREE}")
    assert rounds_without_tree_line(50, [mine], TREE) == []


def test_without_the_tree_a_round_with_a_line_is_not_judged() -> None:
    older = _Round("PR 50 hand made", f"tree-hash: {OLDER}")
    assert rounds_without_tree_line(50, [older]) == []


@pytest.mark.parametrize("name", list(_FORMS))
def test_the_warning_and_the_matcher_agree_on_every_form(name: str) -> None:
    focus, notes, matcher_can_use_it = _FORMS[name]
    matcher_says = her_confirm_filed_at(notes, [_Finding()], TREE) is not None
    assert matcher_says is matcher_can_use_it, "the table itself is wrong about the matcher"
    warned = bool(rounds_without_tree_line(50, [_Round(focus, notes)]))
    assert warned is (not matcher_can_use_it), f"warning and matcher disagree on: {name}"
