"""The cloud lane is granted by one committed list, read from main.

Aletheia, 2026-12-01 (hold on #883): any twenty characters Dad ever typed, about anything, counted as
his grant of this lane to this branch, and the window was written by the same hand as the file, so it
limited nothing. Her fix: a grant is a fact Dad and she have both seen, in a place neither seat can
change alone, and adding a branch is itself a pull request.

Every test that expects a refusal has a twin that expects the grant, so a board that refuses everything
cannot pass. The two attacks are here as tests in her words.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from divineos.cli import build_flow_commands as bfc
from divineos.core import build_flow
from divineos.core.build_flow import (
    CLOUD_LIST_PATH,
    author_of,
    declared_owner,
    parse_cloud_run_list,
)
from divineos.core.build_flow import cloud_grant as _cloud_grant

_QUOTE = "Anthropic gifted us $250 in cloud credits so you and Aether ran cloud agents"
# Every entry is pinned to the commit its branch had at the window's end (Aletheia's hold on #893). The pin
# rule itself is tested in test_the_cloud_lane_entry_is_pinned_to_the_commit_at_the_windows_end.py; here the
# head always sits at the pin, so these tests keep asking only what they were written to ask.
_PIN = "a1b2c3d4e5f6"
_HEAD = _PIN + "0" * 28
_LIST = f"""# The branches that ran on the gifted cloud credits, 2026-11-02 to 2026-11-04.
Declared-by: andrew, 2026-11-27: "{_QUOTE}"
Window: 2026-11-02 to 2026-11-04

claude/listed-one at {_PIN}
claude/listed-two at {_PIN}
"""
_MAIN = "2b294e4fc25ef4636fe6bfe83ae9a7fff7fcdda6"


def cloud_grant(branch, listing, opened_on):
    return _cloud_grant(branch, listing, opened_on, _HEAD)


def _listing():
    parsed = parse_cloud_run_list(_LIST, _MAIN)
    assert parsed is not None
    return parsed


def _owner_file(owners: Path, branch: str, extra: str = "") -> None:
    owners.mkdir(parents=True, exist_ok=True)
    (owners / f"{branch.replace('/', '__')}.txt").write_text(
        f"Owner: cloud\n{extra}", encoding="utf-8"
    )


# --- reading the list ---------------------------------------------------------


def test_the_list_is_read_for_its_header_and_its_branches():
    listing = _listing()
    assert listing.branches == frozenset({"claude/listed-one", "claude/listed-two"})
    assert listing.quote == _QUOTE
    assert listing.declared_on == "2026-11-27"
    assert (listing.start, listing.end) == ("2026-11-02", "2026-11-04")
    assert listing.read_at == _MAIN


@pytest.mark.parametrize(
    "text",
    [
        "Window: 2026-11-02 to 2026-11-04\nclaude/x\n",
        'Declared-by: andrew, 2026-11-27: "a quote long enough to count here"\nclaude/x\n',
        'Declared-by: andrew, 2026-11-27: "a quote long enough to count here"\n'
        "Window: 2026-11-04 to 2026-11-02\nclaude/x\n",
        'Declared-by: aether, 2026-11-27: "a quote long enough to count here"\n'
        "Window: 2026-11-02 to 2026-11-04\nclaude/x\n",
        "",
    ],
)
def test_a_list_without_a_good_header_is_not_a_list(text: str):
    """No quote, no window, a window that runs backwards, a declarer who is not him, or nothing at all."""
    assert parse_cloud_run_list(text, _MAIN) is None


# --- granting -----------------------------------------------------------------


def test_a_listed_branch_opened_inside_the_window_is_granted_with_its_basis():
    basis, why = cloud_grant("claude/listed-one", _listing(), "2026-11-03")
    assert why == ""
    assert basis is not None
    assert _QUOTE in basis
    assert "2026-11-02 to 2026-11-04" in basis
    assert _MAIN[:9] in basis
    assert CLOUD_LIST_PATH in basis


def test_a_branch_not_on_the_list_is_refused_for_that_reason():
    basis, why = cloud_grant("claude/my-own-local-work", _listing(), "2026-11-03")
    assert basis is None
    assert "not on the list" in why


def test_an_exact_name_is_required_nothing_fuzzy():
    for near in ("Claude/listed-one", "claude/listed-one ", "claude/listed", "claude/listed-one2"):
        basis, _ = cloud_grant(near, _listing(), "2026-11-03")
        assert basis is None, near


def test_a_listed_branch_opened_outside_the_window_is_refused_for_the_window():
    """A listed name reused by a later branch must not ride on the run."""
    basis, why = cloud_grant("claude/listed-one", _listing(), "2026-11-20")
    assert basis is None
    assert "outside" in why and "2026-11-02" in why


@pytest.mark.parametrize(
    ("day", "granted"),
    [
        ("2026-11-01", False),  # the day before the window
        ("2026-11-02", True),  # the first day, inclusive
        ("2026-11-04", True),  # the last day, inclusive
        ("2026-11-05", False),  # the day after the window
    ],
)
def test_the_window_is_inclusive_at_both_edges_and_exact_beyond_them(day: str, granted: bool):
    """Both sides of both boundaries, so an off-by-one cannot widen or narrow the run."""
    basis, _ = cloud_grant("claude/listed-one", _listing(), day)
    assert (basis is not None) is granted


def test_a_branch_with_no_github_day_cannot_be_checked_and_is_not_granted():
    basis, why = cloud_grant("claude/listed-one", _listing(), None)
    assert basis is None
    assert "opening day" in why


def test_an_unreadable_list_is_never_a_grant():
    basis, why = cloud_grant("claude/listed-one", None, "2026-11-03")
    assert basis is None
    assert "cannot" in why


def test_a_seat_prefix_is_refused_even_when_it_is_on_the_list():
    listing = parse_cloud_run_list(_LIST + "aether/sneaky\naria/sneaky\n", _MAIN)
    assert listing is not None
    for branch in ("aether/sneaky", "aria/sneaky"):
        basis, why = cloud_grant(branch, listing, "2026-11-03")
        assert basis is None
        assert "seat" in why


# --- Aletheia's two attacks, as tests ----------------------------------------


def test_attack_one_any_twenty_characters_of_his_words_do_not_grant(tmp_path: Path):
    """An owner file quoting words he really typed, about freedom, with a window as wide as time, granted
    the lane to claude/my-own-local-work. The file's own quote and window are not read at all now."""
    owners = tmp_path / "owners"
    _owner_file(
        owners,
        "claude/my-own-local-work",
        'Declared-by: andrew, 2026-11-27: "all the freedoms in the world"\n'
        "Window: 2000-01-01 to 2099-12-31\n",
    )
    state, detail = declared_owner(
        "claude/my-own-local-work",
        owners,
        opened_on="2026-11-03",
        listing=_listing(),
        head_sha=_HEAD,
    )
    assert state == "cannot-read"
    assert "not on the list" in detail
    assert (
        author_of(None, "claude/my-own-local-work", owners, "2026-11-03", _listing(), _HEAD) is None
    )


def test_attack_two_a_window_the_file_writes_for_itself_limits_nothing(tmp_path: Path):
    """The only window is the list's. A listed branch opened after it is refused whatever its own file says."""
    owners = tmp_path / "owners"
    _owner_file(owners, "claude/listed-one", "Window: 2000-01-01 to 2099-12-31\n")
    state, detail = declared_owner(
        "claude/listed-one", owners, opened_on="2026-12-01", listing=_listing(), head_sha=_HEAD
    )
    assert state == "cannot-read"
    assert "outside" in detail


def test_the_twin_a_listed_branch_in_the_window_is_declared_cloud(tmp_path: Path):
    owners = tmp_path / "owners"
    _owner_file(owners, "claude/listed-one")
    assert declared_owner(
        "claude/listed-one", owners, opened_on="2026-11-03", listing=_listing(), head_sha=_HEAD
    ) == ("declared", "cloud")
    assert author_of(None, "claude/listed-one", owners, "2026-11-03", _listing(), _HEAD) == "cloud"


def test_a_cloud_prefixed_branch_needs_no_list(tmp_path: Path):
    """Unchanged: a name beginning cloud/ is honoured by its name, with or without a list."""
    owners = tmp_path / "owners"
    _owner_file(owners, "cloud/some-chore")
    assert declared_owner("cloud/some-chore", owners) == ("declared", "cloud")


def test_without_a_list_the_old_refusal_stands(tmp_path: Path):
    owners = tmp_path / "owners"
    _owner_file(owners, "claude/listed-one")
    state, _ = declared_owner("claude/listed-one", owners)
    assert state == "cannot-read"


# --- the committed list itself -----------------------------------------------


def test_the_committed_list_reads_and_holds_only_claude_branches():
    root = Path(build_flow.__file__).resolve().parents[3]
    text = (root / CLOUD_LIST_PATH).read_text(encoding="utf-8")
    listing = parse_cloud_run_list(text, "0" * 40)
    assert listing is not None, "the committed list must have its header"
    assert (listing.start, listing.end) == ("2026-11-02", "2026-11-04")
    assert listing.branches, "an empty list grants nothing and was not the intent"
    assert all(b.startswith("claude/") for b in listing.branches)
    assert not any(b.startswith(("aether/", "aria/")) for b in listing.branches)
    lines = [
        ln
        for ln in text.splitlines()
        if ln.strip() and not ln.startswith(("#", "Declared-by:", "Window:"))
    ]
    assert len(lines) == len(set(lines)), "a branch is listed twice"


# --- the board reads the list from main, once per run ---------------------------


def _git(answers: dict[str, str | None]):
    asked: list[list[str]] = []

    def fake(args: list[str]) -> str | None:
        asked.append(args)
        return answers.get(" ".join(args))

    return fake, asked


def test_the_board_reads_origin_main_and_never_the_working_tree(monkeypatch):
    """A request that edits the list on its own branch grants itself nothing: only main is asked."""
    fake, asked = _git(
        {
            "rev-parse origin/main": _MAIN,
            f"show origin/main:{CLOUD_LIST_PATH}": _LIST,
            "ls-remote origin refs/heads/main": f"{_MAIN}\trefs/heads/main",
        }
    )
    monkeypatch.setattr(bfc, "_git_out", fake)
    listing = bfc._cloud_listing()
    assert listing is not None
    assert listing.branches == frozenset({"claude/listed-one", "claude/listed-two"})
    assert listing.read_at == _MAIN
    assert all("main" in " ".join(a) for a in asked)
    assert not any("show" in a[0] and "origin/main" not in " ".join(a) for a in asked)


@pytest.mark.parametrize(
    "answers",
    [
        {"rev-parse origin/main": _MAIN},  # the file is not on main
        {f"show origin/main:{CLOUD_LIST_PATH}": _LIST},  # main's commit cannot be named
        {
            "rev-parse origin/main": _MAIN,
            f"show origin/main:{CLOUD_LIST_PATH}": "no header\n",
            "ls-remote origin refs/heads/main": f"{_MAIN}\trefs/heads/main",
        },
        {},
    ],
)
def test_an_unreadable_or_malformed_list_is_none_never_an_empty_list(monkeypatch, answers):
    """None reads as cannot-check; an empty list would read as nothing granted and hide an outage."""
    fake, _ = _git(answers)
    monkeypatch.setattr(bfc, "_git_out", fake)
    assert bfc._cloud_listing() is None


def test_the_opening_day_is_githubs_not_a_files():
    assert bfc._opened_on({"createdAt": "2026-11-03T12:30:00Z"}) == "2026-11-03"
    for bad in ({}, {"createdAt": None}, {"createdAt": "yesterday"}, {"createdAt": 20261103}):
        assert bfc._opened_on(bad) is None


def test_the_request_list_asks_github_for_the_opening_day(monkeypatch):
    seen: list[list[str]] = []

    def fake_gh(args: list[str]) -> str:
        seen.append(args)
        return "[]"

    monkeypatch.setattr(bfc, "_gh", fake_gh)
    bfc._open_prs()
    fields = seen[0][seen[0].index("--json") + 1]
    assert "createdAt" in fields.split(",")


# Aletheia, 2026-12-24: a local `git replace` made an unlisted branch read as listed, and a
# curly quote in the list crashed the reader. These two read a real throwaway history.


def _git_in(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    return done.stdout.strip()


@pytest.fixture()
def history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    _git_in(tmp_path, "init", "-q")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _commit(repo: Path, text: str) -> str:
    (repo / "list.txt").write_text(text, encoding="utf-8")
    _git_in(repo, "add", "list.txt")
    _git_in(repo, "commit", "-q", "-m", "list")
    return _git_in(repo, "rev-parse", "HEAD")


def test_a_curly_quote_in_the_list_is_read(history: Path) -> None:
    sha = _commit(history, "Declared-by: \u201chis words\u201d\n")
    assert "\u201chis words\u201d" in (bfc._git_out(["show", f"{sha}:list.txt"]) or "")


def test_a_replaced_object_does_not_change_what_is_read(history: Path) -> None:
    true_sha = _commit(history, "nothing listed\n")
    false_sha = _commit(history, "aether/anything\n")
    _git_in(history, "replace", true_sha, false_sha)
    assert (
        _git_in(history, "show", f"{true_sha}:list.txt") == "aether/anything"
    )  # the trick is live
    assert bfc._git_out(["show", f"{true_sha}:list.txt"]) == "nothing listed"
