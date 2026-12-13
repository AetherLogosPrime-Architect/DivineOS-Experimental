"""The search gate says which search counts (draft the_search_gate_says_which_search_counts).

Walk walk-260b703b443b. 2026-12-09: the refusal said "any Grep/Glob within <folder>" counts. A Glob with the pattern
`tests/*closing_line*` and the path at the repository root plainly looked in the folder and was not recognised: the
check accepts a search whose path, file_path, pattern or glob CONTAINS the folder's absolute path or ENDS with its last
segment, and a relative pattern that merely begins with the folder name is neither. Three tries went on that. The
words now state the rule. What counts does not change by one search, and the first tests pin that.
"""

from __future__ import annotations

import sys
import time
import types

import pytest

from divineos.core import verify_before_build_signal as vbb

CLASS_DIR = "C:/DIVINE OS/DivineOS-Experimental-Aria-new/tests"
REPO_ROOT = "C:/DIVINE OS/DivineOS-Experimental-Aria-new"


def _seen(tool_name: str, tool_input: dict) -> bool:
    """One synthetic tool call, run through the real consult detector against an absolute class dir."""
    now = time.time()
    fake = types.ModuleType("divineos.core.tool_logbook")
    event = {"timestamp": now - 5, "payload": {"tool_name": tool_name, "tool_input": tool_input}}

    def recent(**kw):
        # The real logbook returns only the tool names the caller asks for; the check asks for search-shaped ones
        # only, which is exactly why a Read never reaches the matcher.
        return [event] if tool_name in kw.get("tool_names", ()) else []

    fake.get_recent_events = recent  # type: ignore[attr-defined]
    original = sys.modules.get("divineos.core.tool_logbook")
    sys.modules["divineos.core.tool_logbook"] = fake
    try:
        return vbb._has_doc_consult_within(CLASS_DIR, now - 1800, now, search_only=True)
    finally:
        if original is not None:
            sys.modules["divineos.core.tool_logbook"] = original
        else:
            del sys.modules["divineos.core.tool_logbook"]


# --- the matcher is pinned: only the words change ------------------------------------------------------------


def test_a_grep_whose_path_is_the_folder_counts():
    assert _seen("Grep", {"pattern": "closing_line", "path": CLASS_DIR}) is True


def test_a_glob_whose_path_is_the_folder_counts():
    assert _seen("Glob", {"pattern": "*closing_line*", "path": CLASS_DIR}) is True


def test_a_glob_that_names_the_folder_only_in_its_pattern_with_the_path_elsewhere_is_not_recognised():
    """The case that cost three tries. Pinned so the warning in the refusal stays TRUE."""
    assert _seen("Glob", {"pattern": "tests/*closing_line*", "path": REPO_ROOT}) is False


@pytest.mark.parametrize(
    "path",
    [
        CLASS_DIR.replace("/", "\\"),
        CLASS_DIR + "/",
        CLASS_DIR.replace("/", "\\") + "\\",
        # counts via the LAST-SEGMENT rule (the path still ends in /tests), NOT because the full-path match is
        # case-insensitive: it is case-sensitive. If the last-segment looseness is ever tightened (the draft names
        # it as the older false-permit), this case will fail and that is the point, not a regression.
        # (Aether's cold read, 2026-12-13.)
        "c:/DIVINE OS/DivineOS-Experimental-Aria-new/tests",
        "tests",
    ],
    ids=[
        "backslashes",
        "trailing slash",
        "trailing backslash",
        "lowercase drive",
        "last segment only",
    ],
)
def test_the_other_ways_a_path_is_the_folder_count_as_the_new_words_say(path):
    """Walk walk-f6160d9c4483 (Aria, 2026-12-12): the refusal now describes what counts, so the shapes a hurried
    writer would actually type on this machine are pinned here and the words cannot drift from the check."""
    assert _seen("Grep", {"pattern": "x", "path": path}) is True


def test_a_read_of_a_file_in_the_folder_does_not_count_by_design():
    assert _seen("Read", {"file_path": CLASS_DIR + "/test_a.py"}) is False


# --- the words say it -----------------------------------------------------------------------------------------


@pytest.fixture
def refusal(monkeypatch):
    journal = types.ModuleType("divineos.core.decision_journal")
    journal.list_decisions = lambda **_kw: []  # type: ignore[attr-defined]
    ledger = types.ModuleType("divineos.core.ledger")
    ledger.get_events = lambda **_kw: []  # type: ignore[attr-defined]
    logbook = types.ModuleType("divineos.core.tool_logbook")
    logbook.get_recent_events = lambda **_kw: []  # type: ignore[attr-defined]
    for name, module in (
        ("divineos.core.decision_journal", journal),
        ("divineos.core.ledger", ledger),
        ("divineos.core.tool_logbook", logbook),
    ):
        monkeypatch.setitem(sys.modules, name, module)
    text = vbb.check_should_block(
        tool_name="Write",
        file_paths=("tests/test_a_new_thing.py",),
        bash_command="",
        now=time.time(),
        session_start_ts=time.time() - 60,
    )
    assert text is not None, "the control: with no look in the window the gate must refuse"
    return text


def test_the_refusal_names_the_shape_that_counts(refusal):
    assert "path" in refusal and "Grep(" in refusal  # an example call, not a description
    assert "path set to" in refusal.lower() or "whose path is" in refusal.lower()


def test_the_refusal_warns_about_the_pattern_only_shape(refusal):
    text = refusal.lower()
    assert "pattern" in text and "repository root" in text and "is not recognised" in text


def test_the_refusal_still_says_read_does_not_count(refusal):
    assert "Read does NOT count" in refusal
