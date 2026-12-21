"""A cloud-run entry is pinned to the commit its branch had when the window ended.

Aletheia's hold on #893, 2026-12-12: `claude/serene-bardeen-8cnk28` is on the list and carries three
commits dated after the window ends on 11-04. Those are Aria's own work on #776, pushed from her seat. The
lane would read her additions as cloud-authored, and her own cold read would count. Her fix: pin each entry
to the commit it had at the window's end (`branch at <sha>`), and grant the lane only while the branch head
is still that commit. Also: a seat can move its local `origin/main`, so the board's reading of the list
must be checked against what GitHub says main is.

Every refusal here has a twin that grants, so a board that refuses everything cannot pass.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from divineos.cli import build_flow_commands as bfc
from divineos.core import build_flow
from divineos.core.build_flow import (
    CLOUD_LIST_PATH,
    author_of,
    cloud_grant,
    declared_owner,
    parse_cloud_run_list,
)

_QUOTE = "Anthropic gifted us $250 in cloud credits so you and Aether ran cloud agents"
_PIN_ONE = "a1b2c3d4e5f6"
_PIN_TWO = "0123456789abcdef0123456789abcdef01234567"
_HEADER = f"""Declared-by: andrew, 2026-11-27: "{_QUOTE}"
Window: 2026-11-02 to 2026-11-04

"""
_LIST = (
    _HEADER + f"claude/listed-one at {_PIN_ONE}\nclaude/listed-two at {_PIN_TWO}\nclaude/unpinned\n"
)
_MAIN = "2b294e4fc25ef4636fe6bfe83ae9a7fff7fcdda6"
_HEAD_AT_PIN = _PIN_ONE + "7890123456789012345678"[: 40 - len(_PIN_ONE)]
_HEAD_MOVED = "ffff0000ffff0000ffff0000ffff0000ffff0000"


def _listing():
    parsed = parse_cloud_run_list(_LIST, _MAIN)
    assert parsed is not None
    return parsed


def test_an_entry_reads_as_a_name_and_the_commit_it_is_pinned_to():
    listing = _listing()
    assert listing.pins == {"claude/listed-one": _PIN_ONE, "claude/listed-two": _PIN_TWO}
    assert "claude/unpinned" in listing.branches
    assert "claude/unpinned" not in listing.pins


@pytest.mark.parametrize(
    "pin",
    [
        "abc12",  # five
        "a1b2c3d",  # seven: 28 bits, a commit crafted to begin with it takes minutes of hashing (Aletheia, #893)
        "a1b2c3d4e5f",  # eleven: still under the floor
        "zzzzzzzzzzzz",  # twelve characters, not hex
        "A1B2C3D4E5F6" + "0" * 29,  # forty-one, and upper case
    ],
)
def test_a_pin_that_is_not_twelve_to_forty_lowercase_hex_is_not_a_list(pin: str):
    """Too short to name one commit safely, not hex, or longer than a full sha: the whole list is refused."""
    text = _HEADER + f"claude/listed-one at {pin}\n"
    assert parse_cloud_run_list(text, _MAIN) is None


@pytest.mark.parametrize(
    "pin", ["a1b2c3d4e5f6", "a1b2c3d4e5f6a", "0123456789abcdef0123456789abcdef01234567"]
)
def test_the_controls_twelve_thirteen_and_forty_lowercase_hex_are_a_list(pin: str):
    """The same line with a legal length reads, so the refusals above are about the length and not the header."""
    text = _HEADER + f"claude/listed-one at {pin}\n"
    parsed = parse_cloud_run_list(text, _MAIN)
    assert parsed is not None and parsed.pins == {"claude/listed-one": pin}


def test_the_twin_a_head_that_is_the_pinned_commit_is_granted_with_the_pin_in_its_basis():
    basis, why = cloud_grant("claude/listed-one", _listing(), "2026-11-03", _HEAD_AT_PIN)
    assert why == ""
    assert basis is not None
    assert _PIN_ONE[:9] in basis


def test_a_short_pin_is_matched_as_the_start_of_the_full_head():
    basis, _ = cloud_grant("claude/listed-two", _listing(), "2026-11-03", _PIN_TWO)
    assert basis is not None


def test_a_head_that_has_moved_since_the_window_is_refused_for_that_reason():
    """Aria's three commits on #776: the name is listed, the day is inside the window, the head moved."""
    basis, why = cloud_grant("claude/listed-one", _listing(), "2026-11-03", _HEAD_MOVED)
    assert basis is None
    assert "moved" in why and _PIN_ONE[:9] in why


def test_a_head_the_board_could_not_read_is_not_a_grant():
    basis, why = cloud_grant("claude/listed-one", _listing(), "2026-11-03", None)
    assert basis is None
    assert "cannot" in why


def test_a_listed_name_with_no_pin_never_grants():
    basis, why = cloud_grant("claude/unpinned", _listing(), "2026-11-03", _HEAD_AT_PIN)
    assert basis is None
    assert "pin" in why


def test_the_pin_is_checked_through_the_owner_and_the_author_too(tmp_path: Path):
    owners = tmp_path / "owners"
    owners.mkdir()
    (owners / "claude__listed-one.txt").write_text("Owner: cloud\n", encoding="utf-8")
    moved = declared_owner("claude/listed-one", owners, "2026-11-03", _listing(), _HEAD_MOVED)
    assert moved[0] == "cannot-read" and "moved" in moved[1]
    assert (
        author_of(None, "claude/listed-one", owners, "2026-11-03", _listing(), _HEAD_MOVED) is None
    )
    held = declared_owner("claude/listed-one", owners, "2026-11-03", _listing(), _HEAD_AT_PIN)
    assert held == ("declared", "cloud")
    assert (
        author_of(None, "claude/listed-one", owners, "2026-11-03", _listing(), _HEAD_AT_PIN)
        == "cloud"
    )


def test_the_committed_list_pins_every_entry():
    root = Path(build_flow.__file__).resolve().parents[3]
    listing = parse_cloud_run_list((root / CLOUD_LIST_PATH).read_text(encoding="utf-8"), "0" * 40)
    assert listing is not None
    assert listing.branches, "an empty list grants nothing and was not the intent"
    assert set(listing.pins) == set(listing.branches), "an entry with no pin grants nothing"


# --- main as GitHub says it, not as a local label says it -----------------------


def _git(answers: dict[str, str | None]):
    def fake(args: list[str]) -> str | None:
        return answers.get(" ".join(args))

    return fake


def test_the_board_reads_the_list_only_when_local_main_is_githubs_main(monkeypatch):
    monkeypatch.setattr(
        bfc,
        "_git_out",
        _git(
            {
                "ls-remote origin refs/heads/main": f"{_MAIN}\trefs/heads/main",
                "rev-parse origin/main": _MAIN,
                f"show origin/main:{CLOUD_LIST_PATH}": _LIST,
            }
        ),
    )
    listing = bfc._cloud_listing()
    assert listing is not None and listing.read_at == _MAIN


def test_a_local_main_that_is_not_githubs_main_reads_no_list(monkeypatch):
    """A seat can move its own `origin/main`; a list read there is not the list on main."""
    other = "9" * 40
    monkeypatch.setattr(
        bfc,
        "_git_out",
        _git(
            {
                "ls-remote origin refs/heads/main": f"{other}\trefs/heads/main",
                "rev-parse origin/main": _MAIN,
                f"show origin/main:{CLOUD_LIST_PATH}": _LIST,
            }
        ),
    )
    assert bfc._cloud_listing() is None


def test_a_github_that_cannot_be_asked_reads_no_list_and_never_an_empty_one(monkeypatch):
    monkeypatch.setattr(
        bfc,
        "_git_out",
        _git({"rev-parse origin/main": _MAIN, f"show origin/main:{CLOUD_LIST_PATH}": _LIST}),
    )
    assert bfc._cloud_listing() is None
