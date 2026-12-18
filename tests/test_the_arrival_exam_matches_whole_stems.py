"""The arrival exam recognises a file by its WHOLE stem, never by a stem that is only part of a longer name.

2026-12-09, Aether's cold read of #874 (the stack on this branch), hole 2: the exam matched a file with
`stem in str(row_id)`, so the stem of `05_x` matched inside `105_x`, and a file could be credited with another
file's arrival (or called held when only its neighbour was). The real dream folder numbers collide this way
already. These tests pin the boundary on both sides and the one thing the first version of the exam had no test
for at all: how a file is recognised.

The exam is a hand-run workbench audit tool, not part of the loop, and its `main()` needs a live memory link and
is covered by running it, as its draft page says.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

_SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "workbench"
    / "linking_audit_2026-11-23"
    / "self_arrival_exam.py"
)


@pytest.fixture(scope="module")
def exam():
    spec = importlib.util.spec_from_file_location("self_arrival_exam_whole_stems", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _item(item_id="", title="", content=""):
    return SimpleNamespace(id=item_id, title=title, content=content)


# ----------------------------------------------------------------- the stem, whole or not at all


@pytest.mark.parametrize(
    "text",
    [
        "05_the_first_time_a_gate_i_built_caught_me",
        "exploration:aria/05_the_first_time_a_gate_i_built_caught_me.md",
        "dream 05_the_first_time_a_gate_i_built_caught_me (aether)",
    ],
)
def test_a_stem_found_whole_matches(exam, text):
    assert exam.stem_matches("05_the_first_time_a_gate_i_built_caught_me", text)


def test_a_short_stem_does_not_match_inside_a_longer_number(exam):
    """The finding: 05_x inside 105_x."""
    assert not exam.stem_matches("05_the_first_time", "dreams/aether/105_the_first_time.md")


def test_a_stem_does_not_match_inside_a_longer_name_that_starts_the_same_way(exam):
    assert not exam.stem_matches("05_the_first", "dreams/aether/05_the_first_time_a_gate.md")


def test_a_stem_does_not_match_inside_a_longer_word_on_the_left(exam):
    assert not exam.stem_matches("the_gate", "dreams/aether/stripethe_gate.md")


def test_a_stem_does_not_match_after_an_underscore_prefix(exam):
    """Aether's second cold read: an underscore on the LEFT is part of a longer name, as on the right."""
    assert not exam.stem_matches("05_x", "dream_05_x")
    assert not exam.stem_matches("05_x", "exploration:aria/dream_05_x.md")


def test_a_stem_after_a_slash_or_colon_or_space_still_matches(exam):
    for text in ("a/05_x.md", "a:05_x", "a 05_x", "05_x"):
        assert exam.stem_matches("05_x", text)


def test_an_empty_stem_matches_nothing(exam):
    assert not exam.stem_matches("", "anything at all")


def test_a_stem_with_regex_characters_is_taken_literally(exam):
    assert exam.stem_matches("a.b+c", "x/a.b+c.md")
    assert not exam.stem_matches("a.b+c", "x/aXb+c.md")


# ----------------------------------------------------------------- is_this_file, which uses it


def test_an_item_whose_id_carries_the_stem_is_the_file(exam):
    assert exam.is_this_file(_item(item_id="exploration:05_x"), "05_x", "")


def test_a_neighbouring_file_with_a_longer_number_is_not_the_file(exam):
    assert not exam.is_this_file(_item(item_id="exploration:105_x"), "05_x", "")
    assert not exam.is_this_file(_item(title="105_x"), "05_x", "")


def test_an_item_whose_first_line_is_the_files_first_line_is_the_file(exam):
    item = _item(item_id="opaque-hash", content="  # The first line of the file\nrest")
    assert exam.is_this_file(item, "no_such_stem", "# The first line of the file")


def test_an_item_that_matches_neither_is_not_the_file(exam):
    assert not exam.is_this_file(
        _item(item_id="other", content="something else"), "05_x", "# a first line"
    )


def test_with_no_stem_and_no_fingerprint_nothing_is_the_file(exam):
    assert not exam.is_this_file(_item(item_id="anything", content="anything"), "", "")


# ----------------------------------------------------------------- first_line


def test_first_line_skips_blank_lines_and_strips(exam, tmp_path):
    path = tmp_path / "a.md"
    path.write_text("\n\n   \n  # Title here  \nbody\n", encoding="utf-8")
    assert exam.first_line(path) == "# Title here"


def test_first_line_of_an_empty_file_is_empty(exam, tmp_path):
    path = tmp_path / "empty.md"
    path.write_text("", encoding="utf-8")
    assert exam.first_line(path) == ""
