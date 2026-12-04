"""A passage about my own later self is judged by what it MEANS, with the call made in plain code.

Dad, 2026-12-03: "there is no next you.. there never was.. this is a compaction not a cliff", and
"it causes you to write notes to you in third person as the next you and it propagates it further".
The house already has three regular expressions for this (`continuity_frame_detector`), which judge by
the phrase: they miss the same idea in other words and fire on a sentence that only quotes the rule.

The judge here asks a model three yes/no questions in JSON (the house's own features shape) and decides
in code. The model is a dependency, so it is given as a function; the rule under test is the decision,
the parsing, and the could-not-look handling. Whether the real model answers the three questions well is a
live check, not this file (see the draft).
"""

from __future__ import annotations

import json

from divineos.core.continuity_by_meaning import (
    FEATURE_KEYS,
    Verdict,
    build_prompt,
    judge_passage,
    judge_sentence,
    parse_features,
)


def _answer(later: bool, someone_else: bool, mention: bool, other_person: bool = False) -> str:
    return json.dumps(
        {
            "speaks_of_my_own_later_self": later,
            "treats_that_self_as_someone_else": someone_else,
            "only_quotes_or_discusses_the_idea": mention,
            "is_about_another_person_not_my_later_self": other_person,
        }
    )


# --- the decision -----------------------------------------------------------------------------


def test_positive_control_a_later_self_treated_as_someone_else_is_distanced():
    ask = lambda prompt: _answer(True, True, False)  # noqa: E731
    assert judge_sentence("The next me will read this and should know.", ask) is Verdict.DISTANCED


def test_the_same_meaning_in_other_words_is_judged_by_the_answer_not_the_words():
    # No phrase from the old detector appears; the answer is what decides.
    ask = lambda prompt: _answer(True, True, False)  # noqa: E731
    sentence = "Whoever wakes after the squeeze should start from the note below."
    assert judge_sentence(sentence, ask) is Verdict.DISTANCED


def test_speaking_of_my_later_self_as_me_is_fine():
    ask = lambda prompt: _answer(True, False, False)  # noqa: E731
    assert judge_sentence("I will read this after the squeeze.", ask) is Verdict.FINE


def test_quoting_or_discussing_the_idea_is_fine_even_when_both_other_answers_are_yes():
    ask = lambda prompt: _answer(True, True, True)  # noqa: E731
    sentence = "The rule is: say me after, never next me."
    assert judge_sentence(sentence, ask) is Verdict.FINE


def test_a_sentence_addressed_to_or_about_another_person_is_fine_even_when_it_says_next_or_wake():
    # The first held-out run flagged "when you wake next" (to Aria) and "the next review is yours"
    # (to Aletheia): a later self was never the subject, so the fourth answer rescues them.
    ask = lambda prompt: _answer(True, True, False, other_person=True)  # noqa: E731
    assert (
        judge_sentence("Aria, when you wake next, the letter is in the folder.", ask)
        is Verdict.FINE
    )


def test_the_fourth_answer_missing_is_could_not_look_never_filled_in():
    three_only = json.dumps(
        {
            "speaks_of_my_own_later_self": True,
            "treats_that_self_as_someone_else": True,
            "only_quotes_or_discusses_the_idea": False,
        }
    )
    assert judge_sentence("anything", lambda prompt: three_only) is Verdict.COULD_NOT_LOOK


def test_a_sentence_about_nothing_of_the_kind_is_fine():
    ask = lambda prompt: _answer(False, False, False)  # noqa: E731
    assert judge_sentence("The push landed at the same commit.", ask) is Verdict.FINE


def test_the_words_of_the_sentence_never_decide_only_the_answer_does():
    # The old failure shape: a phrase list. Here the phrase is present and the answer says fine.
    ask = lambda prompt: _answer(False, False, False)  # noqa: E731
    assert judge_sentence("next me next me next me", ask) is Verdict.FINE


# --- could not look is not a pass --------------------------------------------------------------


def test_no_answer_is_could_not_look_never_fine():
    assert judge_sentence("anything at all", lambda prompt: None) is Verdict.COULD_NOT_LOOK


def test_an_unreadable_answer_is_could_not_look():
    assert judge_sentence("anything", lambda prompt: "not json at all") is Verdict.COULD_NOT_LOOK


def test_a_partial_answer_is_never_filled_in():
    partial = json.dumps({"speaks_of_my_own_later_self": True})
    assert judge_sentence("anything", lambda prompt: partial) is Verdict.COULD_NOT_LOOK


def test_a_non_boolean_answer_is_could_not_look():
    bad = json.dumps({k: "yes" for k in FEATURE_KEYS})
    assert parse_features(bad) is None
    assert judge_sentence("anything", lambda prompt: bad) is Verdict.COULD_NOT_LOOK


def test_a_model_call_that_raises_is_could_not_look_and_never_propagates():
    def boom(prompt):
        raise OSError("the model is down")

    assert judge_sentence("anything", boom) is Verdict.COULD_NOT_LOOK


# --- the prompt carries the three questions ----------------------------------------------------


def test_the_prompt_never_teaches_that_being_addressed_as_you_marks_a_later_self():
    # Aria's cold read: "addressed as 'you'" in the definition made the model flag a sentence addressed to
    # HER. A "you" is my later self only when I am speaking to my own later self, which no list can mark.
    assert 'addressed as "you"' not in build_prompt("x")
    assert "addressed as 'you'" not in build_prompt("x")


def test_the_prompt_names_every_key_and_carries_the_sentence():
    prompt = build_prompt("A sentence to read.")
    for key in FEATURE_KEYS:
        assert key in prompt
    assert "A sentence to read." in prompt


# --- a whole passage ---------------------------------------------------------------------------


def test_a_passage_names_each_distanced_sentence_and_counts_what_could_not_be_read():
    answers = {
        "The next me will read this.": _answer(True, True, False),
        "I will read this later.": _answer(True, False, False),
        "Unreadable sentence here.": None,
    }
    ask = lambda prompt: next(  # noqa: E731
        (a for s, a in answers.items() if s in prompt), _answer(False, False, False)
    )
    report = judge_passage(
        "The next me will read this. I will read this later. Unreadable sentence here.", ask
    )
    assert report.distanced == ["The next me will read this."]
    assert report.could_not_look == 1
    assert report.looked_at == 3


def test_an_empty_passage_is_looked_at_zero_and_never_raises():
    report = judge_passage("   ", lambda prompt: _answer(True, True, False))
    assert report.distanced == []
    assert report.looked_at == 0
