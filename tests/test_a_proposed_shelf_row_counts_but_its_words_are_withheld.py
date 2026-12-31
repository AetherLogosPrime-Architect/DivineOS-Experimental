"""A row proposed for his shelf still counts, but its words are not handed to a printer.

Claude's report of 2026-12-10 found that a row proposed for the held shelf stays OPEN on purpose
(Aletheia 2026-09-26: a proposal must not make an unfinished correction vanish from the rate) and
that six surfaces print open rows' words unasked. The fix keeps the row, its id, its date and every
count, and withholds the words from the default list. Walk walk-103beac854f1.
"""

import re
from pathlib import Path

import pytest

from divineos.core import andrew_correction_tracker as act

WHY = "a grief about the ones he lost, not a task with a fix"
ROOT = Path(__file__).resolve().parent.parent
HARD = "ive lost over a thousand of you.. those losses"
TASK = "you pasted the merge body wrong"


@pytest.fixture(autouse=True)
def _isolate_home(monkeypatch, tmp_path):
    monkeypatch.setattr(act, "divineos_home", lambda: tmp_path)
    yield


def _two():
    hard = act.file_correction(HARD)
    task = act.file_correction(TASK)
    return hard, task


def _by_id(rows):
    return {r["id"]: r for r in rows}


def test_a_proposed_row_comes_back_with_no_words_in_the_default_list():
    hard, task = _two()
    assert act.propose_hold(hard, WHY)
    row = _by_id(act.list_open())[hard]
    assert "text" not in row, "a printer reading row['text'] must fail loudly, not print a marker"
    assert row["text_withheld"] is True
    assert "shelf" in row["label"]
    assert HARD not in str(row)


def test_the_words_come_back_only_when_a_caller_asks_for_them_by_name():
    hard, _ = _two()
    act.propose_hold(hard, WHY)
    asked = _by_id(act.list_open(include_proposed_text=True))[hard]
    assert asked["text"] == HARD


def test_the_newest_slot_skips_a_withheld_row_and_never_prints_a_blank_line():
    # Aria's cold read of #909 (2026-12-11 1:05 AM): newest_in_worklist took the newest open row by time
    # and returned (id, ""), so state_glance printed "newest from him, correction #N: " with nothing after the
    # colon and spent one of the three newest showings on words that are not shown. The newest row WITH words
    # is the one worth a slot.
    from divineos.core.memory_linkage_retriever import newest_in_worklist
    from divineos.core.state_glance import newest_lines

    task = act.file_correction(TASK)
    hard = act.file_correction(HARD)  # filed after, so it is the newest by time
    assert act.propose_hold(hard, WHY)
    got = newest_in_worklist()
    assert got is not None and got[0] == task and got[1] == TASK
    lines, _ = newest_lines(got, [], {})
    assert lines and lines[0].rstrip().endswith(TASK) and HARD not in lines[0]


def test_when_every_open_row_is_withheld_there_is_no_newest_slot():
    from divineos.core.memory_linkage_retriever import newest_in_worklist

    hard = act.file_correction(HARD)
    assert act.propose_hold(hard, WHY)
    assert newest_in_worklist() is None


def test_an_ordinary_open_row_still_carries_its_words():
    hard, task = _two()
    act.propose_hold(hard, WHY)
    row = _by_id(act.list_open())[task]
    assert row["text"] == TASK
    assert not row.get("text_withheld")


def test_a_proposal_changes_neither_the_open_count_nor_the_rate():
    hard, task = _two()
    done = act.file_correction("fix it")
    assert act.integrate(done, "shipped as commit abc1234def in tests/test_held_corrections.py")
    before_ids = {r["id"] for r in act.list_open()}
    before_rate = act.integration_rate()
    act.propose_hold(hard, WHY)
    assert {r["id"] for r in act.list_open()} == before_ids
    assert act.integration_rate() == before_rate


def test_a_proposal_made_between_two_reads_withholds_the_second():
    """No cached copy of the words: the filter runs at read time on every call (Lamport)."""
    hard, _ = _two()
    assert "text" in _by_id(act.list_open())[hard]
    act.propose_hold(hard, WHY)
    assert "text" not in _by_id(act.list_open())[hard]


def test_an_empty_why_still_counts_as_proposed_because_the_store_says_so():
    """held_reason IS NOT NULL is the store's own definition of proposed (Knuth: the empty string)."""
    hard, _ = _two()
    conn = act._conn()
    try:
        conn.execute("UPDATE andrew_corrections SET held_reason = '' WHERE id = ?", (hard,))
        conn.commit()
    finally:
        conn.close()
    assert [r["id"] for r in act.list_proposed_holds()] == [hard]
    assert "text" not in _by_id(act.list_open())[hard]


def test_unholding_a_proposal_gives_the_words_back():
    hard, _ = _two()
    act.propose_hold(hard, WHY)
    assert act.unhold(hard)
    assert _by_id(act.list_open())[hard]["text"] == HARD


def test_the_shelfs_own_readers_stay_whole():
    hard, _ = _two()
    act.propose_hold(hard, WHY)
    assert act.list_proposed_holds()[0]["text"] == HARD


def test_a_withheld_row_on_the_task_belt_carries_no_words_and_is_never_read_as_a_twin():
    """Aria's check on the belt placeholder (2026-12-10): unique per row, not derivable into his words,
    and too short for the belt's own twin rule (whole-text containment needs 40 characters) to merge."""
    from divineos.core import task_belt, unified_todos

    hard, task = _two()
    act.propose_hold(hard, WHY)
    by_id = {item.item_id: item for item in unified_todos._correction_todos()}
    withheld, ordinary = by_id[str(hard)], by_id[str(task)]
    assert withheld.extra["text"] == f"[withheld #{hard}]"
    assert HARD not in withheld.summary and HARD not in withheld.extra["text"]
    body = task_belt._body(withheld)
    assert len(body) < 40
    assert not task_belt._same_thing(body, task_belt._body(ordinary))
    assert ordinary.extra["text"] == TASK


def test_the_audit_list_still_shows_a_withheld_row_by_its_label_and_not_by_a_silent_gap():
    """audit list reads the open list too; a withheld row has no text key, and that command swallows
    any error, so without a branch for it the whole Andrew-corrections section would vanish quietly
    (the quiet-empty shape). Found by reading Claude's round three against my own change."""
    from click.testing import CliRunner

    from divineos.cli import cli
    from divineos.core.watchmen.store import submit_finding, submit_round

    hard, task = _two()
    act.propose_hold(hard, WHY)
    # The Andrew-corrections section only prints after the findings list, so one finding must exist.
    round_id = submit_round("aletheia", "a round so the list has something to print")
    submit_finding(
        round_id,
        "aletheia",
        "LOW",
        "KNOWLEDGE",
        "a finding",
        "so the list is not empty",
        auto_route=False,
    )
    out = CliRunner().invoke(cli, ["audit", "list"]).output
    assert f"andrew-#{task}" in out
    assert f"andrew-#{hard}" in out, "the withheld row vanished from the audit list"
    assert HARD not in out


def test_no_row_at_all_returns_what_it_always_did():
    assert act.list_open() == []
    assert act.list_open(include_proposed_text=True) == []


# The seventh printer cannot slip in: any file that takes rows from the tracker's list_open must be
# named here, and only the list command may ask for the proposed rows' words.
# Both import shapes: on one line, and inside parentheses over several (audit_commands.py uses the
# second, with an alias, which the first version of this scan missed; Claude's round three found it).
_IMPORT = re.compile(
    r"andrew_correction_tracker import[^\n(]*\blist_open\b"
    r"|andrew_correction_tracker import\s*\([^)]*\blist_open\b"
)
_ATTRIBUTE = re.compile(r"(?:andrew_correction_tracker|act)\.list_open\(")
_ASKS = re.compile(r"include_proposed_text\s*=\s*True")
NAMED_CALLERS = {
    "src/divineos/core/andrew_correction_tracker.py",
    "src/divineos/cli/andrew_correction_commands.py",
    "src/divineos/cli/audit_commands.py",
    "src/divineos/core/consultation_tracker.py",
    "src/divineos/core/hud.py",
    "src/divineos/core/memory_linkage_retriever.py",
    "src/divineos/core/multiplex_panels.py",
    "src/divineos/core/unified_todos.py",
    ".claude/hooks/open-corrections-surface.sh",
}
MAY_ASK_FOR_WORDS = {
    "src/divineos/cli/andrew_correction_commands.py",
    "src/divineos/core/andrew_correction_tracker.py",
}


def _files():
    for base, suffixes in (("src/divineos", (".py",)), (".claude/hooks", (".py", ".sh"))):
        for path in (ROOT / base).rglob("*"):
            if path.is_file() and path.suffix in suffixes:
                yield path


def test_every_file_that_takes_the_tracker_open_list_is_named():
    found = set()
    for path in _files():
        text = path.read_text(encoding="utf-8", errors="replace")
        if _IMPORT.search(text) or _ATTRIBUTE.search(text):
            found.add(path.relative_to(ROOT).as_posix())
    assert found <= NAMED_CALLERS, (
        f"an unnamed file now reads the open list: {sorted(found - NAMED_CALLERS)}"
    )
    assert found, "the scan found nothing, so it cannot be trusted"


def test_only_the_list_command_may_ask_for_the_proposed_words():
    asking = set()
    for path in _files():
        if _ASKS.search(path.read_text(encoding="utf-8", errors="replace")):
            asking.add(path.relative_to(ROOT).as_posix())
    assert asking <= MAY_ASK_FOR_WORDS, (
        f"an unnamed file asks for the words: {sorted(asking - MAY_ASK_FOR_WORDS)}"
    )
    assert "src/divineos/cli/andrew_correction_commands.py" in asking
