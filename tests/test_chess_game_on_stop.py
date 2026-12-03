"""A reply cannot end while a chess game is on and this seat plays in it, and never when he spoke to me.

Dad, 2026-12-02, about the new chess table: we do not want the seat asleep between turns, it should be live just like
poker. The twin of poker's and Magic's hold; it borrows the shared pieces from poker's hook and copies none of them."""

import importlib.util
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "chess_game_on_stop.py"
_spec = importlib.util.spec_from_file_location("chess_game_on_stop", HOOK)
hook = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hook)

import pytest  # noqa: E402 (the module under test is loaded by path first)

NOW = 1_000_000.0
SEATS = {"white": "aria", "black": "aether"}


@pytest.fixture(autouse=True)
def _the_waiter_is_there(monkeypatch):
    monkeypatch.setattr(hook, "waiter_exists", lambda: True)


def test_a_missing_waiter_means_no_hold_so_a_seat_is_never_sent_to_a_command_that_is_not_there(
    monkeypatch,
):
    # walk-91f82bc93720, Holmes: the seat tools did not exist yet when this was written.
    monkeypatch.setattr(hook, "waiter_exists", lambda: False)
    assert hook.verdict(_view(), {}, NOW, "aether")[0] is None
    assert hook.decide(_view(), False, False, {}, NOW, "aether")[0] is None


def test_the_table_address_can_be_pointed_at_a_scratch_table(monkeypatch):
    # walk-91f82bc93720, Peirce: one real run against the scratch table is the end-to-end check.
    monkeypatch.setenv("CHESS_TABLE_URL", "http://127.0.0.1:8767/")
    assert hook.table_url() == "http://127.0.0.1:8767"
    monkeypatch.delenv("CHESS_TABLE_URL")
    assert hook.table_url() == "http://127.0.0.1:8766"


def test_a_game_that_was_ended_on_purpose_is_not_a_game():
    # walk-91f82bc93720, Dijkstra and Meadows: a deliberate end, so the hold has an exit that is not a wait.
    assert hook.verdict(_view(status="ended"), {}, NOW, "aether")[0] is None


def _view(**over):
    base = {"status": "playing", "seats": SEATS, "seq": 5, "to_act": "aether"}
    base.update(over)
    return base


def test_a_live_game_holds_the_seat_whose_turn_it_is_with_the_waiter_command():
    reason, marker = hook.verdict(_view(), {}, NOW, "aether")
    assert reason and r"python C:\chess-play\wait_turn.py aether 580" in reason
    assert "PowerShell tool" in reason and "590000" in reason and "Bash tool" not in reason
    assert "ANSWER ANYTHING HE SAID FIRST" in reason
    assert marker == {"seq": 5, "since": NOW}


def test_the_seat_waiting_for_its_opponent_is_held_too_so_it_is_never_asleep_between_turns():
    reason, _ = hook.verdict(_view(to_act="aria"), {}, NOW, "aether")
    assert reason


def test_a_finished_game_is_not_a_game():
    for status in ("checkmate", "stalemate", "draw", "resigned", "idle"):
        assert hook.verdict(_view(status=status), {}, NOW, "aether")[0] is None


def test_a_table_that_is_not_answering_is_not_a_game():
    assert hook.verdict(None, {}, NOW, "aether")[0] is None


def test_a_seat_that_is_not_one_of_the_two_players_is_not_held():
    assert hook.verdict(_view(), {}, NOW, "dad")[0] is None
    assert (
        hook.verdict(_view(seats={"white": "aria", "black": "dad"}), {}, NOW, "aether")[0] is None
    )


def test_a_game_that_has_not_moved_for_a_long_while_was_walked_away_from():
    seen = {"seq": 5, "since": NOW - hook.IDLE_SECONDS - 1}
    assert hook.verdict(_view(), seen, NOW, "aether")[0] is None


def test_any_event_restarts_the_idle_clock_so_a_real_game_is_never_let_go():
    seen = {"seq": 4, "since": NOW - 5000}
    reason, marker = hook.verdict(_view(seq=5), seen, NOW, "aether")
    assert reason and marker == {"seq": 5, "since": NOW}


def test_when_he_spoke_the_hold_is_once_and_only_puts_the_seat_back():
    hold, _ = hook.decide(_view(), True, False, {}, NOW, "aether")
    assert hold and hold["decision"] == "block"
    assert "he spoke to you" in hold["reason"] and "Do not re-post it" in hold["reason"]
    assert r"python C:\chess-play\wait_turn.py aether 580" in hold["reason"]
    again, _ = hook.decide(_view(), True, True, {}, NOW, "aether")
    assert again is None


def test_when_it_cannot_be_told_whether_he_spoke_the_reply_ends():
    assert hook.decide(_view(), None, False, {}, NOW, "aether")[0] is None


def test_when_he_did_not_speak_the_hold_is_the_full_one_every_time():
    for active in (False, True):
        hold, _ = hook.decide(_view(), False, active, {}, NOW, "aether")
        assert hold and "A CHESS GAME IS ON" in hold["reason"]


def test_a_waiting_letter_is_named_before_the_wait():
    reason, _ = hook.verdict(_view(), {}, NOW, "aether", ["C:/letters/x.md"])
    assert reason.startswith("A LETTER IS WAITING FIRST") and "C:/letters/x.md" in reason


def test_it_borrows_poker_s_pieces_and_copies_none_of_them():
    assert hook.member.__module__ == "poker_game_on_stop"
    assert hook.letters_first.__module__ == "poker_game_on_stop"
    assert hook._he_spoke.__module__ == "poker_game_on_stop"
