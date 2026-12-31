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


HEAD = "abcdef1234567890"


def _letter(when: str, line: str) -> str:
    return f"**Written:** {when} PT\n\n{line} #7 at abcdef1234567890\n"


def test_a_later_hold_or_withdrawal_takes_her_confirm_back():
    from divineos.core.landing_homework import her_confirmed_sha

    yes = {"aletheia-to-aether-2026-12-31-a.md": _letter("2026-12-31 10:00", "CONFIRMS:")}
    assert her_confirmed_sha(yes, 7, HEAD)
    for word in ("HOLD:", "WITHDRAWN:"):
        later = dict(yes)
        later["aletheia-to-aether-2026-12-31-b.md"] = _letter("2026-12-31 11:00", word)
        assert her_confirmed_sha(later, 7, HEAD) is None, word


def test_a_confirm_written_after_the_hold_stands_again():
    from divineos.core.landing_homework import her_confirmed_sha

    letters = {
        "aletheia-to-aether-2026-12-31-a.md": _letter("2026-12-31 10:00", "HOLD:"),
        "aletheia-to-aether-2026-12-31-b.md": _letter("2026-12-31 11:00", "CONFIRMS:"),
    }
    assert her_confirmed_sha(letters, 7, HEAD)


def test_off_and_only_these_stop_the_standing_confirm(tmp_path):
    from divineos.core.landing_homework import standing_refusal

    assert standing_refusal(7, tmp_path) is None
    (tmp_path / "only.txt").write_text("8 9\nOnly land these\n", encoding="utf-8")
    assert "not one of them" in standing_refusal(7, tmp_path)
    assert standing_refusal(8, tmp_path) is None
    (tmp_path / "all.txt").write_text("stop\n", encoding="utf-8")
    assert "turned it off" in standing_refusal(8, tmp_path)


def test_lifting_his_stop_needs_her_line_quoting_those_words():
    from divineos.core.landing_status import she_quoted

    line = '**Written:** 2026-12-31 12:00 PT\n\nHIS ON: "go back on"\n'
    mine = {"aether-to-aletheia-2026-12-31-a.md": line}
    hers = {"aletheia-to-aether-2026-12-31-a.md": line}
    assert not she_quoted(mine, "HIS ON", "go back on")
    assert not she_quoted(hers, "HIS ON", "Proceed")
    assert not she_quoted(hers, "HIS ONLY 7", "go back on")
    assert she_quoted(hers, "HIS ON", "go back on")


def test_a_withdrawal_with_no_time_beats_a_same_day_yes():
    from divineos.core.landing_homework import her_confirmed_sha

    letters = {
        "aletheia-to-aether-2026-12-31-a.md": _letter("2026-12-31 10:00", "CONFIRMS:"),
        "aletheia-to-aether-2026-12-31-b.md": "WITHDRAWN: #7 at abcdef1234567890\n",
    }
    assert her_confirmed_sha(letters, 7, HEAD) is None


def test_an_old_line_of_hers_does_not_lift_a_newer_stop_and_no_time_does_not_count():
    from datetime import datetime

    from divineos.core.landing_status import she_quoted

    hers = {
        "aletheia-to-aether-2026-12-31-a.md": '**Written:** 2026-12-31 12:00 PT\nHIS ON: "go"\n'
    }
    before = datetime(2026, 12, 31, 11, 0).timestamp()
    later = datetime(2026, 12, 31, 13, 0).timestamp()
    assert she_quoted(hers, "HIS ON", "go", after=before)
    assert not she_quoted(hers, "HIS ON", "go", after=later)
    untimed = {"aletheia-to-aether-2026-12-31-b.md": 'HIS ON: "go"\n'}
    assert not she_quoted(untimed, "HIS ON", "go")
