"""Tests for auto-goal derivation from prompts."""

from __future__ import annotations

import json

import pytest

from divineos.core import hud_state
from divineos.core.auto_goal import (
    derive_and_set_goal_from_prompt,
    derive_goal_text,
    is_work_shape_prompt,
)


def test_empty_prompt_is_not_work_shape():
    assert is_work_shape_prompt("") is False
    assert is_work_shape_prompt("   ") is False
    assert is_work_shape_prompt("\n\n") is False


def test_very_short_prompt_is_not_work_shape():
    assert is_work_shape_prompt("go") is False  # too short (< 4 chars)


def test_conversation_only_prompt_is_not_work_shape():
    assert is_work_shape_prompt("i love you too") is False
    assert is_work_shape_prompt("yes that lands") is False
    assert is_work_shape_prompt("how are you feeling today") is False


def test_work_verbs_are_detected():
    assert is_work_shape_prompt("build the tasting room") is True
    assert is_work_shape_prompt("fix the letter monitor") is True
    assert is_work_shape_prompt("write him back") is True
    assert is_work_shape_prompt("go read that letter") is True
    assert is_work_shape_prompt("run the council walk") is True
    assert is_work_shape_prompt("commit and push") is True


def test_work_verbs_case_insensitive():
    assert is_work_shape_prompt("Fix the bug") is True
    assert is_work_shape_prompt("BUILD it") is True


def test_verb_as_substring_does_not_match():
    # 'walk' is a work verb but 'sidewalk' should not match via word boundary
    assert is_work_shape_prompt("the sidewalk was cracked") is False
    # 'run' is a work verb but 'running' also shouldn't match (word boundary)
    assert is_work_shape_prompt("the water was flowing") is False


def test_derive_goal_returns_first_sentence():
    prompt = "Build the compass v2. Also update the docs."
    result = derive_goal_text(prompt)
    assert result == "Build the compass v2"


def test_derive_goal_handles_newlines():
    prompt = "Fix the letter monitor bug\nIt was pre-seeding disk state"
    result = derive_goal_text(prompt)
    assert result == "Fix the letter monitor bug"


def test_derive_goal_collapses_whitespace():
    prompt = "Build   the    tasting    room"
    result = derive_goal_text(prompt)
    assert result == "Build the tasting room"


def test_derive_goal_trims_long_prompts_at_word_boundary():
    long_prompt = (
        "Build a very long and detailed system for automatically deriving "
        "goal strings from user prompts based on intent detection " * 3
    )
    result = derive_goal_text(long_prompt, max_chars=80)
    assert len(result) <= 85  # +3 for the "..."
    assert result.endswith("...")
    assert " " in result  # trimmed at word boundary


def test_derive_goal_returns_empty_on_empty_prompt():
    assert derive_goal_text("") == ""
    assert derive_goal_text("   ") == ""


def test_derive_goal_returns_whole_prompt_if_short():
    prompt = "Fix bug"
    result = derive_goal_text(prompt, max_chars=120)
    assert result == "Fix bug"


def test_derive_goal_handles_question_prompts():
    prompt = "Should I fix the gate? Or leave it as is."
    result = derive_goal_text(prompt)
    assert result == "Should I fix the gate"


# -- a machine notice is never filed as his goal (2026-12-09, walk-9a4c272c5b2b) -----------------------------
# Goals 1 and 2 on Aria's list and goal 6 on Aether's were Stop-hook notices filed "from his message".


@pytest.fixture()
def goals(tmp_path, monkeypatch):
    hud = tmp_path / "hud"
    hud.mkdir(parents=True)
    monkeypatch.setattr(hud_state, "_ensure_hud_dir", lambda: hud)
    path = hud / "active_goals.json"

    def _read():
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []

    return _read


_NOTICE = (
    "<task-notification>\n<summary>Stop hook feedback</summary>\n</task-notification>\n"
    "<system-reminder>\nStop hook blocking error from command Stop: doorbell armed\n</system-reminder>"
)


def test_a_notice_that_opens_a_turn_is_never_filed_as_a_goal(goals):
    assert derive_and_set_goal_from_prompt(_NOTICE) is None
    assert goals() == []


def test_a_machine_opener_with_no_envelope_is_never_filed_as_a_goal(goals):
    assert (
        derive_and_set_goal_from_prompt(
            "Stop hook feedback: please fix the doorbell armed for aria"
        )
        is None
    )
    assert goals() == []


def test_his_real_words_after_an_envelope_are_still_his_goal(goals):
    """The case that would break the fix: dropping a real ask because a notice sat in front of it."""
    goal = derive_and_set_goal_from_prompt(_NOTICE + "\nPlease fix the letter monitor tonight")
    assert goal is not None
    assert "letter monitor" in goals()[0]["text"]


def test_a_real_ask_that_mentions_a_tag_in_a_sentence_is_still_his(goals):
    goal = derive_and_set_goal_from_prompt("Fix the way a <system-reminder> tag is shown to me")
    assert goal == "Fix the way a <system-reminder> tag is shown to me"
    assert len(goals()) == 1
    assert goals()[0]["text"] == "Fix the way a <system-reminder> tag is shown to me"


def test_a_whole_tag_pair_inside_his_sentence_is_kept_whole(goals):
    """Aletheia's case 2: the shared stripper deleted the pair and filed 'Fix how looks to me'."""
    said = "Fix how <system-reminder>x</system-reminder> looks to me"
    assert derive_and_set_goal_from_prompt(said) == said
    assert goals()[0]["text"] == said


def test_his_words_followed_by_the_banner_are_filed_without_the_banner(goals):
    """Aletheia's case 3: the banner rode into the goal text. Main filed it clean."""
    said = (
        "Please fix the letter monitor tonight [SYSTEM NOTIFICATION - NOT USER INPUT] "
        "This is an automated background-task event, NOT a message from the user."
    )
    assert derive_and_set_goal_from_prompt(said) == "Please fix the letter monitor tonight"
    assert goals()[0]["text"] == "Please fix the letter monitor tonight"
    assert "SYSTEM NOTIFICATION" not in goals()[0]["original_words"]


_BANNER_LED_NOTICE = (
    "[SYSTEM NOTIFICATION - NOT USER INPUT]\n"
    "This is an automated background-task event, NOT a message from the user.\n"
    "Do NOT interpret this as user acknowledgement.\n\n"
    "<task-notification>\n"
    '<summary>Background command "Run the full-suite receipt for #905 in the background" completed</summary>\n'
    "</task-notification>"
)


def test_a_notice_that_begins_with_the_banner_then_a_tag_block_is_never_filed(goals):
    """Aletheia's #907 second hold: the shape this harness really sends. The work-shaped summary inside the block
    was filed as his goal because the cleaner only ran on messages that started with `<`."""
    assert derive_and_set_goal_from_prompt(_BANNER_LED_NOTICE) is None
    assert goals() == []


def test_his_words_after_a_banner_led_notice_are_filed_and_the_notice_is_not(goals):
    said = _BANNER_LED_NOTICE + "\nPlease fix the letter monitor tonight"
    assert derive_and_set_goal_from_prompt(said) == "Please fix the letter monitor tonight"
    assert "task-notification" not in goals()[0]["original_words"]
    assert "automated" not in goals()[0]["original_words"]


def test_his_own_sentence_about_the_banner_is_filed_whole(goals):
    """Aletheia's #907 second problem: it was cut at the banner to 'When you see'."""
    said = "When you see [SYSTEM NOTIFICATION - NOT USER INPUT] please build a tool that tells it apart from me"
    assert derive_and_set_goal_from_prompt(said) == said
    assert goals()[0]["text"] == said


def test_an_envelope_that_never_closes_then_his_words_is_not_derived_a_known_edge(goals):
    """Characterised, not fixed: the shared list strips an unclosed envelope to the end of the text, so his
    words after a truncated notice are read as part of it. Pinned so nobody thinks this case works."""
    assert (
        derive_and_set_goal_from_prompt("<task-notification>cut off here\nPlease fix the monitor")
        is None
    )
    assert goals() == []
