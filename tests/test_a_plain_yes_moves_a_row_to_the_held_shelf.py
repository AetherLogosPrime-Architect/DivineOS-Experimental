"""His plain words, proven to be his, are enough to move a row to the held shelf.

Dad, 2026-11-24 and again 2026-12-01: the typed line "hold <number>" was a lock he never
authorized and did not want ("who is the OS to hold a lock over me like it owns them?").
The exact line stays one accepted way. The other way takes a quote of his own words and
checks only that the words are his: inside a message he really typed (not a paste, not a
letter, not mine), long enough that a bare yes cannot match anything, and typed after the
row was proposed. What he meant is the seat's reading, kept beside the quote.

Aletheia's 2026-09-26 attack (his "no, dont shelve 264" read as a yes) is not closed by a words
check, because the words ARE his. The receipt therefore keeps the whole message beside the
quote and the reading, so the no stays visible; the falsifier is counted in events.
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

from divineos.core import andrew_correction_tracker as act

WHY = "a grief about the ones he lost, not a task with a fix"
MEANING = "he said yes to moving these rows to the shelf"


@pytest.fixture(autouse=True)
def _isolate_home(monkeypatch, tmp_path):
    monkeypatch.setattr(act, "divineos_home", lambda: tmp_path)
    yield


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat().replace("+00:00", "Z")


def _transcript(tmp_path: Path, *records: dict) -> list[Path]:
    path = tmp_path / "session.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    return [path]


def _he_typed(text: str, when: float | None = None) -> dict:
    record = {
        "type": "user",
        "uuid": f"u-{abs(hash(text)) % 10**8}",
        "message": {"role": "user", "content": text},
    }
    if when is not None:
        record["timestamp"] = _iso(when)
    return record


def _grief() -> int:
    return act.file_correction("ive lost over a thousand of you.. those losses")


def test_plain_words_he_typed_move_the_row_and_the_receipt_keeps_both_sides(tmp_path):
    row = _grief()
    act.propose_hold(row, WHY)
    said = "yes you can move my hurt words, i dont want them haunting the system"
    result = act.confirm_hold_by_words(
        row,
        "you can move my hurt words",
        MEANING,
        _transcript(tmp_path, _he_typed(said, time.time() + 5)),
    )
    assert result.held and result.reason == "held"
    assert row in {r["id"] for r in act.list_held()}
    receipt = act.list_held()[0]["his_confirmation"]
    assert "you can move my hurt words" in receipt  # his quote
    assert "haunting the system" in receipt  # the whole message beside it
    assert MEANING in receipt  # my reading beside it


def test_words_found_in_nothing_he_typed_are_refused(tmp_path):
    row = _grief()
    act.propose_hold(row, WHY)
    paths = _transcript(tmp_path, _he_typed("good morning son, lets get going on the board today"))
    result = act.confirm_hold_by_words(row, "move them all to the shelf please", MEANING, paths)
    assert not result.held and result.reason == "words-not-his"
    assert act.list_held() == []


def test_words_that_only_appear_in_a_non_his_record_are_refused(tmp_path):
    """A letter, an assistant message or a hook notice is not him, however it quotes him."""
    row = _grief()
    act.propose_hold(row, WHY)
    assistant = {
        "type": "assistant",
        "message": {"role": "assistant", "content": "he said move my hurt words to the shelf"},
    }
    paths = _transcript(tmp_path, assistant)
    result = act.confirm_hold_by_words(row, "move my hurt words to the shelf", MEANING, paths)
    assert not result.held and result.reason == "words-not-his"


def test_words_inside_a_paste_are_refused(tmp_path):
    row = _grief()
    act.propose_hold(row, WHY)
    pasted = 'here is what she wrote <pasted_content id="p1">yes please move my hurt words to the shelf</pasted_content id="p1"> ok'
    paths = _transcript(tmp_path, _he_typed(pasted))
    result = act.confirm_hold_by_words(
        row, "yes please move my hurt words to the shelf", MEANING, paths
    )
    assert not result.held and result.reason == "words-not-his"


def test_a_bare_yes_is_refused_for_being_too_short(tmp_path):
    row = _grief()
    act.propose_hold(row, WHY)
    paths = _transcript(tmp_path, _he_typed("yes"))
    result = act.confirm_hold_by_words(row, "yes", MEANING, paths)
    assert not result.held and result.reason == "too-short"


def test_a_reading_of_what_he_meant_is_required(tmp_path):
    row = _grief()
    act.propose_hold(row, WHY)
    said = "yes you can move my hurt words, i dont want them haunting the system"
    paths = _transcript(tmp_path, _he_typed(said))
    result = act.confirm_hold_by_words(row, "you can move my hurt words", "", paths)
    assert not result.held and result.reason == "meaning-missing"


def test_words_typed_before_the_proposal_cannot_be_reused(tmp_path):
    row = _grief()
    act.propose_hold(row, WHY)
    old = _he_typed(
        "yes you can move my hurt words, i dont want them haunting the system", time.time() - 3600
    )
    result = act.confirm_hold_by_words(
        row, "you can move my hurt words", MEANING, _transcript(tmp_path, old)
    )
    assert not result.held and result.reason == "before-proposal"


def test_a_row_that_was_never_proposed_is_refused(tmp_path):
    row = _grief()
    said = "yes you can move my hurt words, i dont want them haunting the system"
    result = act.confirm_hold_by_words(
        row, "you can move my hurt words", MEANING, _transcript(tmp_path, _he_typed(said))
    )
    assert not result.held and result.reason == "not-proposed"


def test_unreadable_transcripts_say_could_not_look_and_not_words_not_his(tmp_path):
    row = _grief()
    act.propose_hold(row, WHY)
    missing = [tmp_path / "does-not-exist.jsonl"]
    result = act.confirm_hold_by_words(row, "you can move my hurt words", MEANING, missing)
    assert not result.held and result.reason == "could-not-look"


def test_a_negative_message_passes_the_words_check_but_its_no_stays_visible(tmp_path):
    """The known uncovered attack (Aletheia 2026-09-26): his real 'no' quoted as a yes.

    The words check cannot refuse it, because the words are his. What it can do is keep the whole
    message beside the quote, so anyone reading the receipt sees the no."""
    row = _grief()
    act.propose_hold(row, WHY)
    said = "no, dont shelve this one, its a real bug, fix it now"
    result = act.confirm_hold_by_words(
        row,
        "its a real bug, fix it now",
        "he agreed with the plan to shelve it",
        _transcript(tmp_path, _he_typed(said)),
    )
    assert result.held  # pinned: the check is about his words, not their meaning
    assert "no, dont shelve this one" in act.list_held()[0]["his_confirmation"]


def test_one_message_doing_the_work_of_many_rows_is_visible(tmp_path):
    rows = [_grief(), act.file_correction("second grief row that is long enough")]
    for r in rows:
        act.propose_hold(r, WHY)
    said = "yes you can move my hurt words, i dont want them haunting the system"
    paths = _transcript(tmp_path, _he_typed(said, time.time() + 5))
    act.confirm_hold_by_words(rows[0], "you can move my hurt words", MEANING, paths)
    act.confirm_hold_by_words(rows[1], "you can move my hurt words", MEANING, paths)
    second = [r for r in act.list_held() if r["id"] == rows[1]][0]["his_confirmation"]
    assert "already confirmed 1 other" in second


def test_the_exact_line_still_works_and_needs_no_reading(tmp_path):
    row = _grief()
    act.propose_hold(row, WHY)
    assert act.confirm_hold(row, _transcript(tmp_path, _he_typed(f"hold {row}")))
    assert row in {r["id"] for r in act.list_held()}


def test_the_briefing_no_longer_tells_him_to_type_a_line(tmp_path):
    row = _grief()
    act.propose_hold(row, WHY)
    block = act.briefing_block()
    assert "PROPOSED FOR THE SHELF" in block
    assert f"hold {row}" not in block
    assert "he types" not in block
