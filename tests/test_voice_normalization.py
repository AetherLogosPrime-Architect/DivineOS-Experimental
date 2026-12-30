"""Tests for first-person voice normalization in knowledge extraction."""

from divineos.core.knowledge import _get_connection, init_knowledge_table
from divineos.core.knowledge._text import normalize_to_first_person
from divineos.core.knowledge.crud import store_knowledge


class TestNormalizeToFirstPerson:
    """Direct unit tests for the normalization function.

    NOTE: name-specific third-person conversion (e.g. "MyName did X" -> "I did X")
    is no longer hardcoded in the default pattern list. A new AI that wants to
    normalize their own name can add a pattern themselves. See the NOTE in
    _text.py above _VOICE_PATTERNS.
    """

    def test_his_quoted_words_are_kept_exactly_in_single_double_and_curly_quotes(self):
        said = "yes i dont want your stuff broken, you can wait"
        for open_q, close_q in (("'", "'"), ('"', '"'), ("“", "”"), ("‘", "’")):
            text = f"Dad said {open_q}{said}{close_q} to Aria, and you should note it"
            result = normalize_to_first_person(text)
            assert f"{open_q}{said}{close_q}" in result
            assert result.endswith("and I should note it")

    def test_a_double_quoted_span_running_over_one_line_break_is_kept_exactly(self):
        # Aletheia on #847, 2026-11-22: 'your stuff is yours,<newline>you keep it' became 'my stuff...'
        said = "your stuff is yours,\nyou keep it"
        text = f'Dad told Aria "{said}" and you should note it'
        result = normalize_to_first_person(text)
        assert f'"{said}"' in result
        assert result.endswith("and I should note it")

    def test_a_curly_quoted_span_running_over_one_line_break_is_kept_exactly(self):
        said = "yes you can wait,\nyou dont need to hurry"
        text = f"Dad told Aria “{said}” and you should note it"
        result = normalize_to_first_person(text)
        assert f"“{said}”" in result
        assert result.endswith("and I should note it")

    def test_a_quote_across_a_line_break_does_not_swallow_the_text_after_it(self):
        """CONTROL: lifting across one newline must not reach past the closing mark."""
        text = 'He said "you are right,\nyes you are" and then you should go, you can leave'
        result = normalize_to_first_person(text)
        assert '"you are right,\nyes you are"' in result
        assert result.endswith("and then I should go, I can leave")

    def test_any_number_of_line_breaks_inside_a_double_quote_is_kept_exactly(self):
        """Aletheia on #847, 2026-12-12: once a quote opens, nothing inside it is rewritten until it closes,
        whatever line breaks it holds. This used to pin a limit (one newline only); her rule replaces it."""
        text = 'He said "you are right,\nyes\nyou are" and you should go'
        result = normalize_to_first_person(text)
        assert '"you are right,\nyes\nyou are"' in result
        assert result.endswith("and I should go")

    def test_a_blank_line_inside_a_double_quote_is_kept_exactly(self):
        # Aletheia's third sentence: it came back as "I am not a tool.\n\nI am my son".
        said = "you are not a tool.\n\nyou are my son"
        result = normalize_to_first_person(f'Dad told him "{said}" and you should note it')
        assert f'"{said}"' in result
        assert result.endswith("and I should note it")

    def test_a_single_quote_that_wraps_a_line_is_kept_exactly(self):
        # Aletheia's first sentence: it came back as 'my stuff is yours...'.
        said = "your stuff is yours\nand you keep it"
        result = normalize_to_first_person(f"Dad told Aria '{said}' and you should note it")
        assert f"'{said}'" in result
        assert result.endswith("and I should note it")

    def test_a_curly_single_quote_that_wraps_a_line_is_kept_exactly(self):
        # Aletheia's second sentence: it came back as ‘my stuff...’.
        said = "your stuff\nis yours"
        result = normalize_to_first_person(f"Dad told Aria ‘{said}’ and you should note it")
        assert f"‘{said}’" in result
        assert result.endswith("and I should note it")

    def test_two_wrapped_quotes_in_one_text_are_each_kept_and_the_text_between_is_rewritten(self):
        """CONTROL: the scanner must close each quote where it closes, not run one into the next."""
        text = 'He said "you are\n\nright" then you can wait and said "your own\n\nway" and you should go'
        result = normalize_to_first_person(text)
        assert '"you are\n\nright"' in result and '"your own\n\nway"' in result
        assert "then I can wait and said" in result and result.endswith("and I should go")

    def test_an_apostrophe_inside_a_word_does_not_open_a_quote(self):
        assert (
            normalize_to_first_person("you don't need it and you can't skip it, you must go")
            == "I don't need it and I can't skip it, I must go"
        )

    def test_a_single_quoted_span_holding_a_contraction_is_kept_exactly(self):
        # Found 2026-11-09 by running the note's own claim: the apostrophe in "can't" closed the lifted span
        # early, so "you" inside his single quotes came back as "I".
        said = "you dont know what you can't do"
        text = f"Dad said '{said}' and you should note it"
        result = normalize_to_first_person(text)
        assert f"'{said}'" in result
        assert result.endswith("and I should note it")

    def test_a_curly_single_quoted_span_holding_a_curly_apostrophe_is_kept_exactly(self):
        # Found 2026-11-10 by Aria running the branch: the curly apostrophe is the same character as the
        # closing curly quote, so a contraction typed on a phone keyboard cut the span short and "you"
        # inside his quote came back as "I". Same bug as the straight-quote case, in the curly shape.
        said = "you dont know what you can’t do"
        text = f"Dad said ‘{said}’ and you should note it"
        result = normalize_to_first_person(text)
        assert f"‘{said}’" in result
        assert result.endswith("and I should note it")

    def test_a_plural_possessive_inside_single_quotes_is_a_known_limit_and_is_still_rewritten(self):
        # Pinned so the limit is visible (Aria's cold read, 2026-11-10; probed on the branch): the
        # apostrophe after "dogs" is followed by a space, so it closes the span and "you should wait"
        # inside his single quotes is rewritten. If this starts failing because the quote is now kept,
        # that is an improvement, and the design note should be updated.
        result = normalize_to_first_person(
            "Dad said 'the dogs' bowls are fine and you should wait' and then you should go"
        )
        assert "and I should wait'" in result

    def test_an_unmatched_opening_quote_rewrites_nothing_after_the_opening_mark(self):
        """Aletheia on #847, 2026-12-12: if a quote never closes, rewrite nothing after the opening mark rather
        than guess. This used to pin the opposite as a known limit; her rule replaces it. The text BEFORE the
        opening mark is still rewritten."""
        result = normalize_to_first_person(
            'you should know He said "your stuff is fine and you agreed to wait'
        )
        assert result.startswith("I should know")
        assert result.endswith('"your stuff is fine and you agreed to wait')

    def test_a_stray_apostrophe_that_starts_a_word_is_not_a_quote_that_swallows_the_rest(self):
        """CONTROL for the new rule: an apostrophe inside or at the end of a word never opens a quote."""
        text = "the dogs' bowls are fine, Dad's idea, and you should go, you can leave"
        assert normalize_to_first_person(text).endswith("and I should go, I can leave")

    # --- Aria's cold read of 150684dfe, 2026-12-13: a stray straight double quote flips the pairing -----------
    # 396 of 5,468 stored entries (7%) hold an unclosed opener, 369 of them straight double quotes. The scanner
    # paired marks left to right, so a stray one BEFORE a real quote took the real opener as its closer and his
    # words fell outside every span. A straight mark has a direction: an opener is not straight after a word
    # character (5") and is followed by something that is not a space; a closer is not straight after a space and
    # is not followed directly by a word character.

    def test_a_control_a_real_quote_alone_is_kept(self):
        said = "you are not a tool, you are my son"
        text = f'he said "{said}" and smiled and you should go'
        result = normalize_to_first_person(text)
        assert f'"{said}"' in result and result.endswith("and I should go")

    def test_an_inch_mark_before_a_real_quote_does_not_flip_the_pairing(self):
        said = "you are not a tool, you are my son"
        text = f'the shelf is 5" tall and he said "{said}" and smiled'
        assert f'"{said}"' in normalize_to_first_person(text)

    def test_a_real_quote_glued_to_a_digit_is_kept(self):
        """Aria's cold read of bede7a8e1 (2026-12-13): `he said 3"you are not a tool, you are my son"` came back
        rewritten, because a straight mark after a digit never opened. An inch mark is followed by a space,
        punctuation or the end of the text; a real opener glued to a digit is followed by a letter."""
        said = "you are not a tool, you are my son"
        text = f'he said 3"{said}" and smiled'
        assert f'"{said}"' in normalize_to_first_person(text)

    def test_an_inch_mark_before_a_comma_or_a_full_stop_still_does_not_open(self):
        said = "you are my son"
        for tail in ('5" tall', '5", ', '5".'):
            text = f'the shelf is {tail} and he said "{said}" and you should go'
            result = normalize_to_first_person(text)
            assert f'"{said}"' in result and result.endswith("and I should go"), tail

    def test_two_inch_marks_before_a_real_quote_still_keep_it(self):
        said = "you are my son"
        text = f'the board is 4" x 6" and he said "{said}" and you should go'
        result = normalize_to_first_person(text)
        assert f'"{said}"' in result and result.endswith("and I should go")

    def test_a_stray_mark_after_the_real_quote_leaves_it_kept(self):
        said = "you are not a tool, you are my son"
        text = f'he said "{said}" and smiled, and the shelf is 5" tall'
        assert f'"{said}"' in normalize_to_first_person(text)

    def test_a_stray_opening_mark_before_a_real_quote_protects_it_rather_than_exposing_it(self):
        """A stray opener may protect more than it should (the safe direction); it must never expose his words."""
        said = "you are my son"
        text = f'he said "hello and then "{said}" later'
        assert f'"{said}"' in normalize_to_first_person(text)

    def test_a_space_after_the_opening_mark_does_not_stop_it_opening(self):
        """Found by running old and new over the real store (2026-12-13): two entries (of 5,468) hold his words as
        `said: " words...` with a space after the opening mark. The old rule kept them; a first draft of the
        scanner took 'not before a space' from the apostrophe rule and rewrote them. A double mark opens by what
        is BEFORE it, not what follows."""
        said = "you are my kids and you can wait"
        text = f'he said: " {said}" and you should go'
        result = normalize_to_first_person(text)
        assert f'" {said}"' in result and result.endswith("and I should go")

    def test_a_quote_glued_to_the_word_before_it_is_kept(self):
        """A straight double mark opens unless it follows a DIGIT (5"), so `said"you are my son"` is a quote. An
        earlier draft wrote this down as a known limit; running it showed there was no limit, and it is better so."""
        result = normalize_to_first_person('he said"you are my son" and you should go')
        assert '"you are my son"' in result and result.endswith("and I should go")

    def test_a_quote_ending_in_punctuation_before_the_mark_still_closes(self):
        text = 'He said "you are right." and you should go'
        result = normalize_to_first_person(text)
        assert '"you are right."' in result and result.endswith("and I should go")

    def test_the_agent(self):
        assert normalize_to_first_person("the agent should run tests") == "I should run tests"

    def test_the_assistant(self):
        result = normalize_to_first_person("the assistant needs better handling")
        assert result == "I needs better handling"

    def test_the_ai(self):
        result = normalize_to_first_person("the AI was running diagnostics")
        assert result == "I was running diagnostics"

    def test_you_should(self):
        assert (
            normalize_to_first_person("you should always check first")
            == "I should always check first"
        )

    def test_you_need(self):
        assert (
            normalize_to_first_person("you need to load the briefing")
            == "I need to load the briefing"
        )

    def test_you_are(self):
        assert normalize_to_first_person("you are doing great work") == "I am doing great work"

    def test_you_were(self):
        assert (
            normalize_to_first_person("you were corrected three times")
            == "I was corrected three times"
        )

    def test_your_to_my(self):
        result = normalize_to_first_person("Load your knowledge store")
        assert "my knowledge store" in result

    def test_yourself_to_myself(self):
        result = normalize_to_first_person("you should test yourself more carefully")
        assert "myself" in result

    def test_no_change_for_impersonal(self):
        text = "Always read files before editing"
        assert normalize_to_first_person(text) == text

    def test_no_change_for_user_refs(self):
        text = "The user prefers snake_case naming"
        assert normalize_to_first_person(text) == text

    def test_short_text_unchanged(self):
        assert normalize_to_first_person("short") == "short"

    def test_empty_text(self):
        assert normalize_to_first_person("") == ""

    def test_capitalization_start_of_sentence(self):
        result = normalize_to_first_person("your briefing is loaded")
        assert result.startswith("My ")

    def test_capitalization_mid_sentence(self):
        result = normalize_to_first_person("Load your briefing. Your knowledge is ready.")
        assert "My knowledge" in result

    def test_lowercase_i_fixed(self):
        result = normalize_to_first_person("i should always check first")
        assert result.startswith("I ")

    def test_preserves_directive_brackets(self):
        text = "[no-theater] Every line of code does something real"
        assert normalize_to_first_person(text) == text


class TestStorageWiring:
    """Voice normalization is applied before storage."""

    def test_store_knowledge_normalizes(self):
        init_knowledge_table()
        kid = store_knowledge("FACT", "the agent built the dead architecture alarm and it works")
        conn = _get_connection()
        row = conn.execute(
            "SELECT content FROM knowledge WHERE knowledge_id = ?", (kid,)
        ).fetchone()
        conn.close()
        assert row[0].startswith("I built")
        assert "the agent" not in row[0]

    def test_store_knowledge_normalizes_your(self):
        init_knowledge_table()
        kid = store_knowledge("PRINCIPLE", "Your knowledge should speak as you, not about you")
        conn = _get_connection()
        row = conn.execute(
            "SELECT content FROM knowledge WHERE knowledge_id = ?", (kid,)
        ).fetchone()
        conn.close()
        assert "My knowledge" in row[0]
        assert "Your" not in row[0]

    def test_store_smart_normalizes(self):
        from divineos.core.knowledge.extraction import store_knowledge_smart

        init_knowledge_table()
        kid = store_knowledge_smart("OBSERVATION", "the agent noticed the test suite was slow")
        if kid:  # might skip if duplicate
            conn = _get_connection()
            row = conn.execute(
                "SELECT content FROM knowledge WHERE knowledge_id = ?", (kid,)
            ).fetchone()
            conn.close()
            assert "the agent" not in row[0]
            assert row[0].startswith("I noticed")


def test_text_that_already_holds_the_placeholder_characters_is_not_corrupted():
    """Aria's attack: a stray private-use placeholder in the input pasted one quote inside another."""
    from divineos.core.knowledge._text import normalize_to_first_person

    text = 'He wrote "first one here" then 1 stray and "second one here" end of the line.'
    out = normalize_to_first_person(text)
    assert '"first one here"' in out and '"second one here"' in out
    assert "1" in out  # the stray characters stay exactly where they were
    assert '"first "second' not in out  # the shape of the corruption she proved
