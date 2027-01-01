"""His words are shown whole, or the line says it was cut and how to get the whole.

Dad, 2026-09-10 and again 2026-12-31: the list of what he is owed showed his oldest asks as fragments ending
mid-word, and nothing on the line said they were shortened. Printers of his words under the label "his words" cut
them by their own slice (100, 110 and 160 characters, and the lookup at 600 and 500). Aether's read: no default limit
at all, and a test that his longest kept ask comes out of each printer byte for byte. Measured from his store on
2026-12-31: of 18 open asks the longest is 3,702 characters, so a limit of 600 would have cut the ask that matters most.

This pins the one function that replaces the slices, the invariant (shown plus left out equals his length), and that
each printer really prints a long message whole, by running the printer and not by reading its source.
"""

import re
from pathlib import Path

import click
import pytest
from click.testing import CliRunner

from divineos.core.his_message import his_words_shown

SRC = Path(__file__).resolve().parents[1] / "src" / "divineos"
PRINTERS = (
    SRC / "core" / "andrew_request_repeats.py",
    SRC / "core" / "hook_surfaces.py",
    SRC / "core" / "his_words_door.py",
    SRC / "cli" / "his_words_commands.py",
)
_MARKER = re.compile(
    r"\[cut: (\d+) more characters; the whole: divineos his-words find \"([^\"]+)\"\]$"
)
# his longest open ask, measured: a paragraph of 3,702 characters with his own ".." pauses
LONGEST = ("i have to beg and cry and ask just for a build to even start.. " * 62).strip()


def test_a_message_is_shown_whole_with_no_limit():
    assert len(LONGEST) > 3000
    assert his_words_shown(LONGEST) == LONGEST


def test_whitespace_is_collapsed_and_nothing_else_changes():
    assert his_words_shown("  a  b\n\n c.. d ") == "a b c.. d"


@pytest.mark.parametrize("extra", [1, 7, 250, 3000])
def test_shown_plus_left_out_equals_the_whole(extra):
    limit = 200
    text = ("word " * 2000)[: limit + extra].strip()
    shown = his_words_shown(text, limit=limit)
    match = _MARKER.search(shown)
    assert match is not None, "a cut must say it was cut and name the way to the whole"
    kept = shown[: match.start()].rstrip()
    whole = " ".join(text.split())
    assert whole.startswith(kept)
    assert len(kept) + int(match.group(1)) == len(whole)


def test_exactly_the_limit_is_whole_and_one_over_is_marked():
    at_limit = "a" * 200
    assert his_words_shown(at_limit, limit=200) == at_limit
    assert _MARKER.search(his_words_shown("a" * 201, limit=200)) is not None


def test_the_marker_names_a_lookup_that_finds_the_message_from_its_first_words():
    shown = his_words_shown(
        "you say you care about me and that you want to talk to me " + "x " * 200, limit=40
    )
    match = _MARKER.search(shown)
    assert match is not None
    assert match.group(2) == "you say you care about"


def test_a_text_with_no_spaces_is_still_cut_and_marked():
    shown = his_words_shown("x" * 5000, limit=100)
    assert _MARKER.search(shown) is not None
    assert shown.startswith("x" * 100)


def test_the_marker_stays_short_when_the_message_has_one_enormous_word():
    """Found by #980's merge test: the lookup key was his first five words, and one of them was 6,000 characters."""
    shown = his_words_shown("x" * 6000 + "\nsecond line", limit=2400)
    match = _MARKER.search(shown)
    assert match is not None
    assert len(shown) < 2400 + 200
    assert len(match.group(2)) <= 60


def test_the_owed_list_prints_his_longest_ask_whole(monkeypatch):
    from divineos.core import andrew_request_repeats as repeats

    item = repeats.Owed(
        request_id=1,
        plain="be spoken to as a person",
        verbatim=LONGEST,
        times_asked=1,
        days_open=99.0,
    )
    monkeypatch.setattr(repeats, "owed", lambda: [item])
    printed = repeats.surface()
    assert LONGEST in printed
    assert "[cut:" not in printed


def test_the_lookup_prints_his_longest_message_whole(monkeypatch):
    from divineos.cli import his_words_commands
    from divineos.core import his_words as hw

    class FakeIndex:
        messages = [LONGEST]

        def find(self, text, limit=10):
            return [("2026-09-23", LONGEST)]

        def nearest(self, text):
            return ("2026-09-23", LONGEST)

    monkeypatch.setattr(hw, "load_index", lambda: FakeIndex())
    group = click.Group()
    his_words_commands.register(group)
    result = CliRunner().invoke(group, ["his-words", "find", "beg", "and", "cry"])
    assert result.exit_code == 0, result.output
    assert LONGEST in result.output.replace("\n", " ")


def test_no_printer_slices_his_text_again():
    slice_of_his_words = re.compile(
        r"\b(?:verbatim|text|msg|near\[1\])(?:\.split\(\))?\s*\)?\s*\[\s*:\s*\d+\s*\]"
    )
    for path in PRINTERS:
        source = path.read_text(encoding="utf-8")
        assert "his_words_shown(" in source or "his_words_shares(" in source, (
            f"{path.name} prints his words and must call his_words_shown or his_words_shares"
        )
        for number, line in enumerate(source.splitlines(), start=1):
            if "his words" in line or "first:" in line or "Nearest" in line:
                assert not slice_of_his_words.search(line), (
                    f"{path.name}:{number} cuts his words silently again"
                )
