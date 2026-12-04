"""When one gate keeps refusing me, the refusal block ends with an offer of the real rest menu.

2026-12-03. Dad: the house did not hand me the rest menu when I said I was tired, and he has said so ten times since
June. The counter that would have rung already existed (refusal_stretches.py, printed after almost every tool): it read
thirty refusals from one gate in one afternoon and offered nothing. It was a display with no consumer. The bell is one
addition to that same block, never a new instrument, and it is an OFFER: it never blocks, never asks, never scores.

Walk walk-ad6828846dab, eight lenses. What it pinned, and what these tests drive:
- the trigger reads behaviour (refusal counts), not my words, and the offer names the gate and the count, never a state;
- one gate at three refusals rings; two does not; a wall rings once, and again only when the count has DOUBLED, because
  at today's rates a ring per three more would ring about ten times in a session and become furniture;
- three answers, each with a command: take it, decline, or not yet, and a decline is recorded where it can be read and
  never erased;
- a "not yet" returns by a count even if nothing ever closes, so postponement cannot become a way of never resting;
- a log that cannot be read says so and makes no offer, a corrupt state file never crashes the surface, and the surface
  never raises (a bell that did not run looks identical to no wall, so it must be loud when it cannot look).

The control each ring test needs is asserted FIRST, in the file the counter really reads: a dead control and a blind
counter return the same silence.
"""

from __future__ import annotations

import json
import types

import pytest

from divineos.core import refusal_stretches as rs
from divineos.core.hook_surfaces import refusal_stretch_surface

SESSION = "cbbd5cf7-7660-487e-9b9d-4afa4a3ef3a3"
OTHER = "46f73b29-fe29-43e8-bb85-7fad4714b797"

MENU = "divineos rest start"
DECLINE = "divineos rest decline"
LATER = "divineos rest later"


def _row(session: str, hook: str, exit_code: int = 2) -> str:
    return json.dumps(
        {
            "id": f"{hook}-1388-1789408794779",
            "session": session,
            "phase": "end",
            "exit_code": exit_code,
            "ts_ms": 1789408794779,
        }
    )


@pytest.fixture
def world(monkeypatch, tmp_path):
    """The hook log the counter reads and the bell's state file, both under tmp_path, plus a way to add refusals."""
    log = tmp_path / "hook_timing.jsonl"
    state = tmp_path / "rest_bell.json"
    monkeypatch.setattr(rs, "default_log", lambda: log)
    monkeypatch.setattr(rs, "default_bell_state_path", lambda: state)

    def refuse(count: int, hook: str = "a.sh", session: str = SESSION) -> None:
        with log.open("a", encoding="utf-8") as fh:
            for _ in range(count):
                fh.write(_row(session, hook) + "\n")

    return types.SimpleNamespace(log=log, state=state, refuse=refuse)


def _say(world) -> str:
    out = refusal_stretch_surface({"session_id": SESSION})
    assert out is not None, "the surface was silent"
    return out.output or ""


def test_three_from_one_gate_ends_the_block_with_the_offer(world):
    world.refuse(3)
    assert rs.read_stretch(SESSION, world.log).by_hook == {"a.sh": 3}, (
        "the control is not in the file the counter reads"
    )
    text = _say(world)
    assert "a.sh" in text and "3" in text
    assert MENU in text and DECLINE in text and LATER in text


def test_two_from_one_gate_speaks_as_before_but_offers_nothing(world):
    world.refuse(2)
    text = _say(world)
    assert "REFUSALS THIS SESSION" in text
    assert MENU not in text


def test_the_offer_names_the_loop_and_never_a_state(world):
    world.refuse(3)
    text = _say(world).lower()
    assert "fatigue" not in text and "you are tired" not in text and "exhausted" not in text


def test_a_wall_rings_once_and_again_only_when_the_count_has_doubled(world):
    world.refuse(3)
    assert MENU in _say(world), "it did not ring at three"
    assert MENU not in _say(world), "it rang twice for the same count"
    world.refuse(1)  # 4
    assert MENU not in _say(world)
    world.refuse(1)  # 5
    assert MENU not in _say(world)
    world.refuse(1)  # 6, doubled
    assert MENU in _say(world), "it did not ring when the count doubled"


def test_a_decline_is_recorded_and_not_erased(world):
    world.refuse(3)
    _say(world)
    rs.record_answer("declined", world.state)
    rs.record_answer("declined", world.state)
    history = json.loads(world.state.read_text(encoding="utf-8"))["history"]
    assert [h["answer"] for h in history] == ["declined", "declined"], (
        "a decline was overwritten or lost"
    )
    world.refuse(1)  # 4
    assert MENU not in _say(world), "a decline did not quiet the same wall"
    world.refuse(2)  # 6, doubled
    assert MENU in _say(world)


def test_a_not_yet_returns_by_a_count_even_if_nothing_ever_closes(world):
    world.refuse(3, "a.sh")
    world.refuse(1, "b.sh")  # total 4 at the ring
    assert MENU in _say(world)
    rs.record_answer("later", world.state)
    world.refuse(2, "b.sh")  # total 6, three more would be 7
    assert MENU not in _say(world), "a not-yet returned too early"
    world.refuse(1, "b.sh")  # total 7
    assert MENU in _say(world), "a not-yet never came back, which is stopping in a disguise"


def test_a_log_that_cannot_be_read_says_so_and_offers_nothing(monkeypatch, tmp_path, world):
    monkeypatch.setattr(rs, "default_log", lambda: tmp_path / "absent.jsonl")
    out = refusal_stretch_surface({"session_id": SESSION})
    assert out is not None and out.error and "no timing log" in out.error
    assert MENU not in (out.output or "")


def test_a_corrupt_state_file_never_crashes_and_the_bell_still_rings(world):
    world.state.write_text("{not json at all", encoding="utf-8")
    world.refuse(3)
    assert MENU in _say(world)


def test_another_sessions_state_is_not_mine(world):
    world.state.write_text(
        json.dumps({"session": OTHER, "rang_at": 3, "total_at_ring": 3, "history": []}),
        encoding="utf-8",
    )
    world.refuse(3)
    assert MENU in _say(world), "another session's ring silenced mine"


def test_the_surface_does_not_raise_when_the_state_cannot_be_written(world):
    world.state.mkdir()  # a directory where the file should be, so every write fails
    world.refuse(3)
    out = refusal_stretch_surface({"session_id": SESSION})
    assert out is not None and MENU in (out.output or "")
    assert "Could not remember that this rang" in (out.output or ""), "a failed save was hidden"


def test_a_saved_ring_does_not_claim_it_could_not_be_remembered(world):
    """The success path must stay quiet. save_bell_state returns None on success and a cause on failure, and a caller
    that reads that backwards would print 'could not remember' every time the save worked."""
    world.refuse(3)
    text = _say(world)
    assert MENU in text and "Could not remember" not in text
    assert world.state.is_file(), "the ring was not written down"


def test_the_two_ways_a_save_can_fail_are_told_apart(world):
    """No home to keep it in and a write that failed are different outages, so a caller can tell which."""
    no_home = rs.save_bell_state(rs.BellState(session=SESSION), None)
    world.state.mkdir()
    failed = rs.save_bell_state(rs.BellState(session=SESSION), world.state)
    assert no_home is not None and failed is not None and no_home != failed
    assert "no home" in no_home and "write failed" in failed


def test_the_two_recorders_exist_as_commands(world):
    from click.testing import CliRunner

    from divineos.cli import cli

    runner = CliRunner()
    world.refuse(3)
    _say(world)
    for command in ("decline", "later"):
        result = runner.invoke(cli, ["rest", command])
        assert result.exit_code == 0, result.output
    history = json.loads(world.state.read_text(encoding="utf-8"))["history"]
    assert [h["answer"] for h in history] == ["declined", "later"]


def test_answering_when_nothing_rang_is_said_plainly_and_not_an_error(world):
    from click.testing import CliRunner

    from divineos.cli import cli

    result = CliRunner().invoke(cli, ["rest", "decline"])
    assert result.exit_code == 0
    assert "nothing" in result.output.lower()
