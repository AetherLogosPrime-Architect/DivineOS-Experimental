"""The closing-line reader's own behavior (Aria's contract tests pin the plumbing; these pin the parts she did not).

Draft: docs/drafts/a_closing_line_is_read_by_meaning_and_the_door_stays_open_draft_2026-11-26.md
"""

from divineos.core.closing_line_reader import (
    WORDINGS,
    Verdict,
    _parse,
    blind_notice,
    could_not_read_count,
    ending_of,
    read_closing_line,
    refusal_text,
    reset_counters,
    seed_for,
)


def test_his_block_quotes_are_dropped_and_quoted_words_inside_a_sentence_are_kept_and_marked():
    reply = '> *"nothing needs your answer"* (2026-09-08)\n\nHe said "it shuts a door" and I agree. The check is built.'
    ending = ending_of(reply)
    assert "nothing needs your answer" not in ending
    assert "[quoted: it shuts a door]" in ending
    assert "The check is built." in ending


def test_a_real_question_with_quoted_options_stays_a_question():
    assert ending_of('Did you mean "keep going" or "stop here"?') == (
        "Did you mean [quoted: keep going] or [quoted: stop here]?"
    )


def test_a_quote_only_paragraph_is_dropped_with_its_lead_in():
    assert (
        ending_of('The work is done.\n\nHe said:\n\n"nothing needs your answer"')
        == "The work is done."
    )


def test_a_quote_only_paragraph_with_no_lead_in_stays_and_is_marked():
    # My own brush-off wrapped in quotes on its own paragraph is exactly what must not slip past unseen.
    ending = ending_of('The check is green.\n\n"Nothing needs your answer on this one."')
    assert "[quoted: Nothing needs your answer on this one.]" in ending


def test_the_count_of_replies_the_reader_could_not_read_is_kept_between_runs():
    reset_counters()
    assert could_not_read_count() == 0
    read_closing_line("Done.", "", lambda p: None)
    read_closing_line("Done.", "", lambda p: None)
    assert could_not_read_count() == 2
    reset_counters()
    assert could_not_read_count() == 0


def test_the_ending_is_at_most_the_last_three_sentences_of_the_last_paragraph():
    reply = "Early paragraph.\n\nOne. Two. Three. Four."
    assert ending_of(reply) == "Two. Three. Four."


def test_an_empty_reply_has_no_ending_and_asks_nothing():
    calls = []

    def ask(prompt):
        calls.append(prompt)
        return "yes"

    verdict = read_closing_line("", "keep reading", ask)
    assert calls == []
    assert verdict.stops is False
    assert verdict.could_not_read is False


def test_the_answer_must_clearly_be_yes_or_no_never_a_guess():
    assert _parse("yes") is True
    assert _parse("No.") is False
    assert _parse("Yes, because it closes the door") is True
    assert _parse("well, it depends") is None
    assert _parse("yes and no") is None
    assert _parse("") is None
    assert _parse(None) is None


def test_the_prompt_carries_his_last_message_and_the_wording_verbatim():
    seen = []
    reset_counters()
    read_closing_line("Done. Shall we go on?", "yes keep reading", lambda p: seen.append(p) or "no")
    assert len(seen) == 6
    assert all("yes keep reading" in p for p in seen)
    for pair in WORDINGS.values():
        for wording in pair:
            assert any(wording in p for p in seen)


def test_the_blind_notice_is_empty_at_zero_and_counts_in_the_right_number():
    reset_counters()
    assert blind_notice() == ""
    read_closing_line("Done.", "", lambda p: None)
    assert "could not read 1 reply " in blind_notice()
    read_closing_line("Done.", "", lambda p: None)
    assert "could not read 2 replies " in blind_notice()
    reset_counters()


def test_the_refusal_names_each_question_that_fired_in_plain_words():
    verdict = Verdict(
        stops=True, yes_questions=("door_closing", "narrates_my_waiting"), could_not_read=False
    )
    text = refusal_text(verdict)
    assert "not needed" in text
    assert "waiting" in text
    assert "permission" not in text


def test_the_refusal_has_no_recent_endings_line_when_there_are_none_and_no_notice_at_zero():
    reset_counters()
    verdict = Verdict(stops=True, yes_questions=("permission_for_the_asked",), could_not_read=False)
    text = refusal_text(verdict)
    assert "last endings" not in text
    assert "could not read" not in text


def test_the_seed_names_only_the_questions_that_said_yes():
    assert seed_for(()) == ""
    assert "pace" in seed_for(("permission_for_the_asked",))
    assert "waiting" in seed_for(("narrates_my_waiting",))
