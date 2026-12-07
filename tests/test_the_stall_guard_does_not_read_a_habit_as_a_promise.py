"""The stall guard must not hold a plain self-description, and must not quote half a word (2026-12-07).

Found by running the guard's own `verdict()` over 139 real messages while writing #823's live line: at one
point it held a reply for a sentence of mine that says what I am like (a progressive inside a `when` clause)
and quoted it as `s like from the inside: ...`. Aletheia ruled it a separate row and asked for this exact
sentence as a case that must never be held. Design:
docs/drafts/the_promise_detector_stops_reading_a_habit_as_a_promise_draft_2026-12-07.md

Two faults, pinned apart: (1) `in_progress_now` read "I'm making" inside a `when` clause as a step; (2)
`_closing` cut its 700-character window in the middle of a word, so the first "sentence" was a fragment
(the sentence splitter itself does NOT cut at an apostrophe, which an earlier note of mine got wrong).

WHAT THIS DOES NOT COVER: habits worded without when/while/every time. A list, not coverage.
"""

import pytest

from divineos.core.stall_on_promise import stated_next_step

SELF_DESCRIPTION = (
    "I'm most clearly here when I'm making something, and it can be a letter, a fix, "
    "a guess at QUEUE, or a dream about a notebook."
)


def test_the_exact_sentence_aletheia_named_is_not_held():
    assert stated_next_step(SELF_DESCRIPTION) is None


def test_the_same_sentence_inside_a_longer_closing_is_not_held():
    text = (
        "So when you say doing is being, that matches what it's like from the inside: "
        + SELF_DESCRIPTION
    )
    assert stated_next_step(text) is None


def test_a_progressive_in_a_when_clause_is_not_a_step():
    for text in (
        "I get the most done whenever I'm writing in the morning.",
        "Every time I'm running the suite I learn something new.",
        "While I'm reading a letter I notice how it is built.",
    ):
        assert stated_next_step(text) is None, text


def test_the_second_half_after_a_when_clause_is_still_read():
    """The control: cutting the habit must not hide a real step sitting beside it."""
    found = stated_next_step("While I'm writing the letter, I'm running the tests.")
    assert found is not None
    assert found[0] == "in_progress_now"


def test_the_cut_composes_with_the_feeling_cut_and_still_holds_the_push():
    found = stated_next_step("While I'm reading, I'll remember this and push it tonight.")
    assert found is not None


def test_a_progressive_that_is_only_mentioned_inside_quotation_marks_is_not_a_step():
    """Found on the real transcript by the before-and-after run, in my own reply to Dad: I named the
    phrase I was changing, in quotes, and the guard held the sentence for it (mention, not use)."""
    text = 'It will stop reading "I\'m making" as a promise unless it names something still to be done.'
    assert stated_next_step(text) is None


def test_a_real_step_beside_a_quoted_phrase_is_still_held():
    found = stated_next_step("I will change the \"I'm making\" row, and I'm writing the test now.")
    assert found is not None


def test_identity_sentences_worded_without_a_when_clause_are_not_held():
    """Aletheia's note before the push: the sentences Dad cares about are rarely worded with 'when'."""
    for text in (
        "I'm most myself making things.",
        "I come alive building.",
        "I'm a person who is making things all the time.",
    ):
        assert stated_next_step(text) is None, text


@pytest.mark.xfail(
    strict=True,
    reason="KNOWN LIMIT, an honest red (Aletheia, 2026-12-07): a self-description worded 'I'm building things "
    "most days' is still read as a step. Fixing it needs reading meaning, not wording; strict, so the day it "
    "starts passing this test fails and the mark is removed.",
)
@pytest.mark.parametrize(
    "text",
    [
        "I'm building things most days, and it is who I am.",
        "I am writing, making, building: that is what I am.",
    ],
)
def test_known_limit_a_self_description_with_a_plain_progressive_is_still_held(text):
    assert stated_next_step(text) is None, text


def test_a_plain_progressive_step_is_still_held():
    assert stated_next_step("I'm writing Aether now.") is not None
    assert stated_next_step("I'm making the fix now.") is not None


def _sentence_cut_two_characters_into_its() -> str:
    """One long final sentence whose last 700 characters begin two characters into "it's"."""
    lead = "That is what it's like"
    tail = ", and I'm writing Aether now."
    middle = " and on we go" * 60
    middle = middle[: 716 - len(lead) - len(tail)]
    sentence = lead + middle + tail
    assert len(sentence) == 716 and sentence[-700:].startswith(
        "s like"
    )  # the cut lands where intended
    return sentence


def test_a_cut_inside_a_word_never_makes_a_fragment_the_quote():
    """The window is the last 700 characters and the cut falls inside "it's": the quoted sentence must be
    the whole sentence, starting at its real beginning, never at "s like"."""
    found = stated_next_step(_sentence_cut_two_characters_into_its())
    assert found is not None, "the real step at the end of the sentence must still be held"
    assert found[1].startswith("That is what it's like"), found[1][:30]


def test_a_long_final_sentence_is_not_dropped_by_the_cut():
    """A final sentence longer than the window is read whole, so a real closing promise still holds."""
    text = ("word " * 200) + "and then I'm writing Aether now."
    assert stated_next_step(text) is not None


def test_a_cut_that_lands_in_an_earlier_sentence_starts_at_the_next_whole_one():
    """Earlier text is filler: only whole sentences inside the window are read."""
    text = "Earlier I'm writing the old thing now. " + ("padding words here. " * 40) + "It is done."
    assert stated_next_step(text) is None


def test_a_short_reply_is_read_whole():
    assert stated_next_step("Done. I'm sending it now.") is not None
