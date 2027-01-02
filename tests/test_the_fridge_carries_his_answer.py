"""His answer to one seat reaches the other.

Dad, 2026-10-08: "i dont need you to repeat Arias questions to me.. i can read them when
she literally asks me them in her window the shared folder is for both of you, not for me..
add the answers to the questions as well and then stop telling me about it.. that way one of
my answers to your questions goes to both of you so you dont have to ask me the same thing."

The answer half is built here: his words reach the other seat once, an answered card is not a
question still waiting, and a broken card shows nothing. The OTHER half of the 10-08 commit, a
Stop check that sent a reply back when most of its words matched another seat's question, is
NOT here on purpose (Aria, 2026-12-12, reading it before it went to draft): it judged and
blocked by counting shared words, and Dad's 2026-11-14 ruling is that no phrase or word-count
check may judge, enforce or block. Showing his answer to both seats is the fix; refusing a
sentence for its words is not. The tests at the bottom pin that the refusal does not come back.
"""

from __future__ import annotations

from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "question_hold.py"
CIRCLE = "work\n\n## INNER CIRCLE\n\nDad, it is done. Do you want Aria to press her own stamp on the guard repair?"
ARIAS_QUESTION = "Do you want Aria to press her own stamp on the guard repair?"


@pytest.fixture
def qh(tmp_path, monkeypatch):
    from divineos.core import operator_asks as asks
    from divineos.core import question_hold as mod

    monkeypatch.setattr(mod, "STATE", tmp_path / "hold.json")
    monkeypatch.setattr(mod, "HOLD_LOG", tmp_path / "log.jsonl")
    monkeypatch.setattr(mod, "ESCAPED", tmp_path / "escaped.json")
    monkeypatch.setattr(mod, "BOARD", tmp_path / "board")
    monkeypatch.setattr(mod, "CARD", tmp_path / "board" / "aria.json")
    monkeypatch.setattr(mod, "AWAY", tmp_path / "away.json")
    monkeypatch.setattr(mod, "ANSWERS_SEEN", tmp_path / "answers_seen.json")
    monkeypatch.setattr(asks, "ask_andrew", lambda q, plain, context="": "q-1")
    return mod


def _become(mod, monkeypatch, tmp_path, seat: str) -> None:
    monkeypatch.setattr(mod, "CARD", tmp_path / "board" / f"{seat}.json")
    monkeypatch.setattr(mod, "ANSWERS_SEEN", tmp_path / f"answers_seen_{seat}.json")


class TestHisAnswerReachesTheOtherSeat:
    def test_the_other_seat_is_shown_his_words_once(self, qh, tmp_path, monkeypatch):
        qh.arm(CIRCLE)
        qh.release("his message", his_words="yes, press it yourself")
        _become(qh, monkeypatch, tmp_path, "aether")
        lines = qh.new_answers()
        assert len(lines) == 1
        assert "yes, press it yourself" in lines[0]
        assert ARIAS_QUESTION in lines[0]
        assert qh.new_answers() == []  # once, not every turn

    def test_a_seat_never_sees_its_own_answer_back(self, qh):
        qh.arm(CIRCLE)
        qh.release("his message", his_words="yes")
        assert qh.new_answers() == []

    def test_an_escape_is_not_an_answer(self, qh, tmp_path, monkeypatch):
        qh.arm(CIRCLE)
        qh.release("escape", reason="he was away")
        _become(qh, monkeypatch, tmp_path, "aether")
        assert qh.new_answers() == []

    def test_an_answered_card_is_not_a_question_waiting(self, qh, tmp_path, monkeypatch):
        qh.arm(CIRCLE)
        qh.release("his message", his_words="yes")
        _become(qh, monkeypatch, tmp_path, "aether")
        assert qh.others_waiting() == []

    def test_a_broken_card_shows_nothing_and_does_not_raise(self, qh, tmp_path, monkeypatch):
        qh.BOARD.mkdir(parents=True)
        (qh.BOARD / "aria.answered.json").write_text("{not json", encoding="utf-8")
        _become(qh, monkeypatch, tmp_path, "aether")
        assert qh.new_answers() == []

    @pytest.mark.parametrize(
        "card",
        [
            {"question": "Q", "words": "yes", "at": "soon"},
            {"question": "Q", "words": "yes", "at": [1]},
            {"question": "Q", "words": "yes", "at": {"when": 1}},
        ],
        ids=["time is a word", "time is a list", "time is an object"],
    )
    def test_a_card_whose_time_is_not_a_number_shows_nothing_and_does_not_raise(
        self, qh, tmp_path, monkeypatch, card
    ):
        """Found trying to break it (Aria, 2026-12-12, walk on this piece): valid JSON with a non-number where
        the time belongs got past the guard, because the conversion sat outside it, so one bad card from one
        seat crashed the OTHER seat's hook on every turn until someone removed the file."""
        import json

        qh.BOARD.mkdir(parents=True)
        (qh.BOARD / "aria.answered.json").write_text(json.dumps(card), encoding="utf-8")
        _become(qh, monkeypatch, tmp_path, "aether")
        assert qh.new_answers() == []

    def test_a_seen_file_with_a_word_for_a_time_does_not_raise_and_still_shows_the_answer(
        self, qh, tmp_path, monkeypatch
    ):
        import json

        qh.arm(CIRCLE)
        qh.release("his message", his_words="yes")
        _become(qh, monkeypatch, tmp_path, "aether")
        qh.ANSWERS_SEEN.write_text(json.dumps({"aria.answered.json": "abc"}), encoding="utf-8")
        shown = qh.new_answers()
        assert (
            len(shown) == 1 and "yes" in shown[0]
        )  # a seen-mark it cannot read counts as not seen

    # Aether's cold read, 2026-12-13: two more ways a damaged file raises or repeats, in the class already fixed.

    def test_a_seen_file_that_is_valid_json_but_not_a_dictionary_does_not_raise(
        self, qh, tmp_path, monkeypatch
    ):
        qh.arm(CIRCLE)
        qh.release("his message", his_words="yes")
        _become(qh, monkeypatch, tmp_path, "aether")
        for junk in ("[]", "5", '"x"', "null", "true"):
            qh.ANSWERS_SEEN.write_text(junk, encoding="utf-8")
            shown = qh.new_answers()
            assert len(shown) == 1 and "yes" in shown[0], (
                junk
            )  # unreadable seen-file = nothing seen

    def test_a_time_that_is_not_a_finite_number_is_no_time_and_shows_once_not_forever(
        self, qh, tmp_path, monkeypatch
    ):
        import json

        for bad in ("nan", "NaN", float("nan"), "inf", float("inf"), "-inf"):
            card = {"question": ARIAS_QUESTION, "words": "yes", "at": bad}
            qh.BOARD.mkdir(parents=True, exist_ok=True)
            (qh.BOARD / "aria.answered.json").write_text(
                json.dumps(card, allow_nan=True), encoding="utf-8"
            )
            _become(qh, monkeypatch, tmp_path, "aether")
            qh.ANSWERS_SEEN.unlink(missing_ok=True)
            first = qh.new_answers()
            second = qh.new_answers()
            assert second == [], (bad, first, second)  # never shown again on the next turn

    def test_a_good_time_still_shows_once(self, qh, tmp_path, monkeypatch):
        qh.arm(CIRCLE)
        qh.release("his message", his_words="yes")
        _become(qh, monkeypatch, tmp_path, "aether")
        assert len(qh.new_answers()) == 1 and qh.new_answers() == []


class TestNoReplyIsRefusedForItsWords:
    """Dad's 2026-11-14 ruling: no word-count or phrase check may judge, enforce or block."""

    def test_the_module_has_no_word_overlap_refusal(self, qh):
        assert not hasattr(qh, "recites_other_seat")

    def test_the_stop_door_does_not_call_a_recital_check(self):
        text = HOOK.read_text(encoding="utf-8")
        assert "recites_other_seat" not in text
        assert "new_answers" in text  # the answer half is still shown
