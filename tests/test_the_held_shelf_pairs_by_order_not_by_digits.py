"""The plain yes pairs his reply to a row by the order of events, never by a number in my sentence.

2026-12-09, the third finding of Aether's cold read of #879 (draft the_plain_yes_pairs_by_order_and_never_by_digits,
walk-ac89470874a0). The tool used to ask: does the message of mine just before his reply contain the row's number?
A PR number, a count or a line number is a number too, and on the old code a later "PR #1 is ready" paired a yes
that was about something else with row 1 (shown by running it before the change: moved: [1]).

Now a row records when it was proposed, and its pairing reply is HIS FIRST real message after that moment, with his
words in it. The message of mine just before still has to name the row (the receipt needs the question that was
asked), but it is one condition of two, no longer the only one.

Every test runs on an isolated home and a fixture transcript, never the real held shelf (Watts).
"""

import itertools
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from divineos.core import andrew_correction_tracker as act

WHY = "his words from the hard months were pain, not a task with a fix"
MEANING = "he answered my question about putting these rows on the shelf with a yes"
BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _t(minutes: float) -> str:
    return (BASE + timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")


@pytest.fixture(autouse=True)
def _isolate_home(monkeypatch, tmp_path):
    monkeypatch.setattr(act, "divineos_home", lambda: tmp_path)
    yield


def _asked(text: str, m: float) -> dict:
    return {
        "type": "assistant",
        "timestamp": _t(m),
        "message": {"content": [{"type": "text", "text": text}]},
    }


def _he(text: str, m: float | None) -> dict:
    record = {"type": "user", "message": {"role": "user", "content": text}}
    if m is not None:
        record["timestamp"] = _t(m)
    return record


def _transcript(tmp_path: Path, *records: dict) -> list[Path]:
    path = tmp_path / "session.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    return [path]


_made = itertools.count(1)


def _row(proposed_at: str | None = None) -> int:
    row = act.file_correction(f"a row of his words, number {next(_made)}, that I think is grief")
    assert act.propose_hold(row, WHY, at=proposed_at or _t(0))
    return row


def _status(row: int) -> str:
    conn = act._conn()
    try:
        return conn.execute(
            "SELECT status FROM andrew_corrections WHERE id = ?", (row,)
        ).fetchone()[0]
    finally:
        conn.close()


def _receipt(row: int) -> str:
    conn = act._conn()
    try:
        return conn.execute(
            "SELECT held_confirmed_by FROM andrew_corrections WHERE id = ?", (row,)
        ).fetchone()[0]
    finally:
        conn.close()


def _asking(*rows: int) -> str:
    return (
        f"I would like to put {', '.join(f'#{r}' for r in rows)} on the held shelf. Is that right?"
    )


def test_a_clean_pair_still_moves_the_row_and_the_receipt_carries_both_times(tmp_path):
    row = _row(_t(0))
    paths = _transcript(tmp_path, _asked(_asking(row), 1), _he("yes please do", 2))
    moved, refused = act.confirm_hold_plain([row], "yes please do", MEANING, paths)
    assert moved == [row] and refused == {}
    assert _status(row) == "HELD"
    receipt = _receipt(row)
    assert _t(0) in receipt, "the receipt must carry when the row was proposed"
    assert _t(2) in receipt, "the receipt must carry when he answered"
    assert _asking(row) in receipt and "yes please do" in receipt and MEANING in receipt


def test_a_number_in_a_later_message_cannot_pair_a_yes_that_was_not_his_first_after_the_proposal(
    tmp_path,
):
    """The proof by failure (Polya): on the old code this moved the row. Aether's finding 2, shaped as it happened."""
    row = _row(_t(0))
    paths = _transcript(
        tmp_path,
        _asked("I will ask you about those rows in a moment.", 1),
        _he("ok", 2),  # his first message after the proposal, and not an answer to it
        _asked(f"PR #{row} is ready for your look.", 3),  # a number that happens to be the row id
        _he("yes please do", 4),  # about something else entirely
    )
    moved, refused = act.confirm_hold_plain([row], "yes please do", MEANING, paths)
    assert moved == [] and row in refused
    assert _status(row) != "HELD"


def test_a_yes_before_the_proposal_cannot_pair_even_when_my_message_before_it_named_the_row(
    tmp_path,
):
    row = _row(_t(5))
    paths = _transcript(tmp_path, _asked(_asking(row), 1), _he("yes please do", 2))
    moved, refused = act.confirm_hold_plain([row], "yes please do", MEANING, paths)
    assert moved == [] and row in refused
    assert _status(row) != "HELD"


def test_nothing_of_his_after_the_proposal_is_its_own_refusal_not_a_crash(tmp_path):
    row = _row(_t(5))
    paths = _transcript(tmp_path, _asked(_asking(row), 6))
    moved, refused = act.confirm_hold_plain([row], "yes please do", MEANING, paths)
    assert moved == [] and row in refused


def test_the_asking_message_must_still_name_the_row(tmp_path):
    """The old rule survives as one condition of two: his first message after the proposal answers a question
    that did not name the row, so it is not an answer about the row."""
    row = _row(_t(0))
    paths = _transcript(
        tmp_path, _asked("How did the night go for you?", 1), _he("yes please do", 2)
    )
    moved, refused = act.confirm_hold_plain([row], "yes please do", MEANING, paths)
    assert moved == [] and row in refused


def test_a_row_proposed_before_the_time_was_kept_is_refused_with_its_own_reason(tmp_path):
    row = _row(_t(0))
    conn = act._conn()
    try:
        conn.execute("UPDATE andrew_corrections SET proposed_at = NULL WHERE id = ?", (row,))
        conn.commit()
    finally:
        conn.close()
    paths = _transcript(tmp_path, _asked(_asking(row), 1), _he("yes please do", 2))
    moved, refused = act.confirm_hold_plain([row], "yes please do", MEANING, paths)
    assert moved == [] and row in refused
    assert "propose" in refused[row].lower() and "again" in refused[row].lower()


def test_a_message_of_his_with_no_readable_time_cannot_be_placed_and_is_refused(tmp_path):
    """Absence is not a value (Hoare): a record with no time is 'I could not obtain an answer', never 'after'."""
    row = _row(_t(0))
    paths = _transcript(tmp_path, _asked(_asking(row), 1), _he("yes please do", None))
    moved, refused = act.confirm_hold_plain([row], "yes please do", MEANING, paths)
    assert moved == [] and row in refused


def test_times_are_compared_as_instants_not_as_text(tmp_path):
    """Lamport: 'Z' sorts after '.' as text, so his message at 00:44:00Z looks later than a proposal at
    00:44:00.382+00:00 though it is 0.382 seconds EARLIER. Parsed, it is not after the proposal."""
    row = _row("2026-01-01T00:44:00.382+00:00")
    he_at = "2026-01-01T00:44:00Z"
    asked = {
        "type": "assistant",
        "timestamp": "2026-01-01T00:43:59Z",
        "message": {"content": [{"type": "text", "text": _asking(row)}]},
    }
    he = {
        "type": "user",
        "timestamp": he_at,
        "message": {"role": "user", "content": "yes please do"},
    }
    paths = _transcript(tmp_path, asked, he)
    moved, refused = act.confirm_hold_plain([row], "yes please do", MEANING, paths)
    assert moved == [] and row in refused


def test_the_same_yes_typed_twice_pairs_once_on_the_first_and_ignores_the_second(tmp_path):
    row = _row(_t(0))
    paths = _transcript(
        tmp_path,
        _asked(_asking(row), 1),
        _he("yes please do", 2),
        _he("yes please do", 3),
    )
    moved, refused = act.confirm_hold_plain([row], "yes please do", MEANING, paths)
    assert moved == [row] and refused == {}
    assert _t(2) in _receipt(row) and _t(3) not in _receipt(row)


def test_two_rows_proposed_at_different_moments_each_pair_with_their_own_first_reply(tmp_path):
    first = _row(_t(0))
    second = _row(_t(3))
    paths = _transcript(
        tmp_path,
        _asked(_asking(first), 1),
        _he("yes please do", 2),
        _asked(_asking(second), 4),
        _he("yes please do", 5),
    )
    moved, refused = act.confirm_hold_plain([first, second], "yes please do", MEANING, paths)
    assert moved == [first, second] and refused == {}
    assert _t(2) in _receipt(first) and _t(5) in _receipt(second)


def test_a_row_whose_first_message_after_its_proposal_was_something_else_is_refused_while_the_other_moves(
    tmp_path,
):
    first = _row(_t(0))
    second = _row(_t(3))
    paths = _transcript(
        tmp_path,
        _asked(_asking(first), 1),
        _he("hmm, let me think", 2),  # his first message after the first proposal
        _asked(_asking(second), 4),
        _he("yes please do", 5),
    )
    moved, refused = act.confirm_hold_plain([first, second], "yes please do", MEANING, paths)
    assert moved == [second] and first in refused
    assert _status(first) != "HELD" and _status(second) == "HELD"


def test_the_refusal_puts_the_cost_on_me_and_never_tells_him_to_retype(tmp_path):
    """Norman: the strict rule must never turn into his chore. The way through is mine: withdraw, propose, ask."""
    row = _row(_t(0))
    paths = _transcript(
        tmp_path,
        _asked("I will ask you about those rows in a moment.", 1),
        _he("ok", 2),
        _asked(f"PR #{row} is ready for your look.", 3),
        _he("yes please do", 4),
    )
    _, refused = act.confirm_hold_plain([row], "yes please do", MEANING, paths)
    text = refused[row].lower()
    assert "unhold" in text and "propose" in text and "ask" in text
    assert "retype" not in text and "say it again" not in text and "he should" not in text


def test_a_proposal_withdrawn_and_made_again_gets_a_new_moment_and_the_old_yes_cannot_pair(
    tmp_path,
):
    """Aether's cold read of e43e34c25: the pairing depends on `unhold` clearing the time and `propose_hold`
    writing a new one. A yes that answered the FIRST proposal must not pair with the second."""
    row = _row(_t(0))
    paths = _transcript(tmp_path, _asked(_asking(row), 1), _he("yes please do", 2))
    assert act.unhold(row)

    def moment() -> str | None:
        conn = act._conn()
        try:
            return conn.execute(
                "SELECT proposed_at FROM andrew_corrections WHERE id = ?", (row,)
            ).fetchone()[0]
        finally:
            conn.close()

    assert moment() is None, "unhold must clear the moment"
    assert act.propose_hold(row, WHY, at=_t(10))
    assert moment() == _t(10), "a second proposal records its own moment"
    moved, refused = act.confirm_hold_plain([row], "yes please do", MEANING, paths)
    assert moved == [] and row in refused, (
        "the yes from before the second proposal cannot pair with it"
    )
    assert _status(row) != "HELD"


def test_a_message_of_mine_between_the_asking_and_his_yes_makes_the_row_refuse_and_the_way_through_is_mine(
    tmp_path,
):
    """Aether's second note: the message just before his reply is my LAST message, so if I ask and then send
    something else before he answers, the asking is no longer the last one. That fails closed, and the refusal
    names the way through (unhold, propose again, ask again)."""
    row = _row(_t(0))
    paths = _transcript(
        tmp_path,
        _asked(_asking(row), 1),
        _asked("Also, a different thing entirely.", 2),
        _he("yes please do", 3),
    )
    moved, refused = act.confirm_hold_plain([row], "yes please do", MEANING, paths)
    assert moved == [] and row in refused
    assert "did not name" in refused[row]


def test_the_conversation_reader_still_gives_who_and_text_pairs_for_everything_that_uses_it(
    tmp_path,
):
    paths = _transcript(tmp_path, _asked("I am asking.", 1), _he("yes", 2))
    assert act._conversation(paths) == [("me", "I am asking."), ("he", "yes")]
