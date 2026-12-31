"""Landing cites his standing confirm instead of asking him again, and a hold stops it."""

from __future__ import annotations

from divineos.core.landing_homework import (
    STANDING_CONFIRM,
    STANDING_CONFIRM_SAID,
    confirm_steps,
    held_by_him,
)

SHA = "a" * 40


def _steps(**more):
    return confirm_steps(
        pr=7,
        title="t",
        branch="b",
        tip=SHA,
        tree=SHA,
        patch_id=SHA,
        her_short="aaaaaaaaa",
        round_id="round-abcdef",
        **more,
    )


def test_standing_files_his_step_quoted_and_dated_and_says_it_is_not_fresh():
    record = _steps(andrew_said=None, standing=True)["user"][-1]
    assert STANDING_CONFIRM in record and STANDING_CONFIRM_SAID in record
    assert "not fresh words" in record and "not asked about this request" in record
    assert "Andrew said, in chat" not in record


def test_without_standing_or_words_his_step_is_still_left_out():
    assert "user" not in _steps(andrew_said=None)


def test_a_recorded_hold_is_read_back_and_no_hold_is_none(tmp_path):
    assert held_by_him(7, tmp_path) is None
    (tmp_path / "7.txt").write_text("leave that one\n", encoding="utf-8")
    assert held_by_him(7, tmp_path) == "leave that one"
    assert held_by_him(8, tmp_path) is None
