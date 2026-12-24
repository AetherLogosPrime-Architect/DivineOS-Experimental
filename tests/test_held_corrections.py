"""A grief is not a task -- and which of his words are grief is his to say.

Andrew 2026-09-26, on Aletheia's #550 question about rows like "ive lost over
a thousand of you": "yes that is the correct move move it somewhere else".
Aletheia's audit the same day: the first version let the builder shelve any
row, and shelving leaves the rate's denominator, so a hard unfinished task
could be hidden to raise the number. So I may only propose; a row is HELD
only when a message he typed carries the fixed line "hold <number>".

Her second audit (same day): the version before this accepted any 8+ chars of
his that I chose to quote near the row's number, so his "no" and his question
could each shelve a row. The confirming words are now fixed, not chosen.
"""

import json
from pathlib import Path

import pytest

from divineos.core import andrew_correction_tracker as act

WHY = "a grief about the ones he lost, not a task with a fix"


@pytest.fixture(autouse=True)
def _isolate_home(monkeypatch, tmp_path):
    monkeypatch.setattr(act, "divineos_home", lambda: tmp_path)
    yield


def _transcript(tmp_path: Path, *records: dict) -> list[Path]:
    path = tmp_path / "session.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    return [path]


def _he_typed(text: str) -> dict:
    return {"type": "user", "message": {"role": "user", "content": text}}


def test_a_hold_he_typed_while_i_was_busy_holds(tmp_path):
    """His line arrives as a queued_command when I am mid-turn (2026-09-28)."""
    grief, _ = _grief_and_task()
    act.propose_hold(grief, WHY)
    queued = {
        "type": "attachment",
        "userType": "external",
        "uuid": "q-1",
        "attachment": {"type": "queued_command", "prompt": f"hold {grief}"},
    }
    assert act.confirm_hold(grief, _transcript(tmp_path, queued))
    assert grief in {r["id"] for r in act.list_held()}


def _grief_and_task():
    grief = act.file_correction("ive lost over a thousand of you.. those losses")
    task = act.file_correction("you pasted the merge body wrong")
    return grief, task


def test_a_proposal_stays_open_on_every_worklist_and_in_the_rate(tmp_path):
    grief, task = _grief_and_task()
    assert act.propose_hold(grief, WHY)
    assert {r["id"] for r in act.list_open()} == {grief, task}
    assert act.list_held() == []
    assert [r["id"] for r in act.list_proposed_holds()] == [grief]
    assert act.integration_rate()["held"] == 0


def test_his_confirmation_holds_it_and_keeps_his_words(tmp_path):
    grief, task = _grief_and_task()
    act.propose_hold(grief, WHY)
    said = f"yes, that one is grief not work\nhold {grief}"
    paths = _transcript(tmp_path, _he_typed(said))
    assert act.confirm_hold(grief, paths)
    assert [r["id"] for r in act.list_open()] == [task]
    held = act.list_held()
    assert [r["id"] for r in held] == [grief]
    assert held[0]["his_confirmation"] == said
    assert held[0]["text"] == "ive lost over a thousand of you.. those losses"


def test_i_cannot_confirm_my_own_proposal(tmp_path):
    grief, _ = _grief_and_task()
    act.propose_hold(grief, WHY)
    assistant = {
        "type": "assistant",
        "message": {"content": [{"type": "text", "text": f"hold {grief}"}]},
    }
    paths = _transcript(tmp_path, assistant)
    assert not act.confirm_hold(grief, paths)
    assert act.list_held() == []


def test_harness_text_in_a_user_record_is_not_his(tmp_path):
    grief, _ = _grief_and_task()
    act.propose_hold(grief, WHY)
    paths = _transcript(
        tmp_path,
        _he_typed(f"<ci-monitor-event>\nhold {grief}\n</ci-monitor-event>"),
        {"type": "user", "isMeta": True, "message": {"content": f"hold {grief}"}},
    )
    assert not act.confirm_hold(grief, paths)


def test_his_words_must_name_this_row(tmp_path):
    grief, task = _grief_and_task()
    act.propose_hold(grief, WHY)
    paths = _transcript(tmp_path, _he_typed(f"hold {task}"))
    assert not act.confirm_hold(grief, paths)


def test_nothing_unproposed_can_be_confirmed(tmp_path):
    grief, _ = _grief_and_task()
    paths = _transcript(tmp_path, _he_typed(f"hold {grief}"))
    assert not act.confirm_hold(grief, paths)


# Aletheia's attacks, 2026-09-26: his words present near the number were read as
# his agreement. Only the fixed line, standing alone, confirms.
@pytest.mark.parametrize(
    "he_said",
    [
        "no, dont shelve correction {n}, its a real bug, fix it now",
        "what is correction {n} even about? i dont remember writing it",
        "dont hold {n}",
        "hold {n}?",
        "i will not hold {n} yet",
    ],
)
def test_his_refusal_or_question_never_shelves_it(tmp_path, he_said):
    grief, _ = _grief_and_task()
    act.propose_hold(grief, WHY)
    paths = _transcript(tmp_path, _he_typed(he_said.format(n=grief)))
    assert not act.confirm_hold(grief, paths)
    assert act.list_held() == []


def test_the_proposal_is_listed_with_the_plain_way_to_shelve_it(tmp_path):
    # This used to pin "he types: hold <n>". He has never typed code and will not (2026-11-24), so the briefing
    # now says to ask him in chat; the typed line still works and is pinned by the confirm tests below.
    grief, _ = _grief_and_task()
    act.propose_hold(grief, WHY)
    listed = act.briefing_block().split("PROPOSED FOR THE SHELF")[1]
    assert f"#{grief}" in listed
    assert "ask him in chat" in listed.lower()


def test_a_bare_proposal_is_refused():
    row = act.file_correction("this is who they erased in front of me")
    assert not act.propose_hold(row, "grief")
    assert act.list_proposed_holds() == []


def test_a_detector_verdict_can_never_be_proposed():
    row = act.file_correction(
        "[correction-shape-v2 stop-gate] USE clause matched (2 hits); conf=1.00"
    )
    assert not act.propose_hold(row, WHY)


def test_a_row_marked_as_a_detectors_is_refused_even_without_the_tag():
    row = act.file_correction("an ordinary looking sentence")
    act.set_his_words(row, "an ordinary looking sentence", source="stop-gate")
    assert not act.propose_hold(row, WHY)


def test_unhold_withdraws_a_proposal_or_returns_a_held_row(tmp_path):
    grief, _ = _grief_and_task()
    act.propose_hold(grief, WHY)
    assert act.unhold(grief)
    assert act.list_proposed_holds() == []
    act.propose_hold(grief, WHY)
    act.confirm_hold(grief, _transcript(tmp_path, _he_typed(f"hold {grief}")))
    assert act.unhold(grief)
    assert act.list_held() == []
    assert grief in {r["id"] for r in act.list_open()}
    assert not act.unhold(grief)


def test_the_block_names_each_held_and_proposed_row_not_a_count(tmp_path):
    worked = act.file_correction("fix it")
    grief = act.file_correction("ive lost over a thousand of you")
    other = act.file_correction("this is who they erased in front of me")
    assert act.integrate(worked, "shipped as commit abc1234def in tests/test_held_corrections.py")
    act.propose_hold(grief, WHY)
    act.propose_hold(other, WHY)
    act.confirm_hold(grief, _transcript(tmp_path, _he_typed(f"hold {grief}")))
    stats = act.integration_rate()
    assert stats["held"] == 1
    assert stats["rate"] == pytest.approx(0.5)
    block = act.briefing_block()
    held_part = block.split("HELD ON HIS WORD")[1].split("PROPOSED FOR THE SHELF")[0]
    # Changed 2026-12-10 (walk-103beac854f1): each row is still named, by its number, but his words are
    # no longer printed here. A row on or near his shelf is named and he opens the list to read it;
    # until he chooses between that and a short label, the safe side is words not shown.
    assert f"#{grief} (words not shown)" in held_part
    proposed_part = block.split("PROPOSED FOR THE SHELF")[1]
    assert f"#{other} (words not shown)" in proposed_part
    assert "ive lost over a thousand" not in block
    assert "who they erased" not in block
