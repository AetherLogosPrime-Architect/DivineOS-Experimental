"""A stored line of Dad's old hurt must not come back from the memory link.

Dad, 2026-10-31: a joke about a royal flush led the link to a note from the worst
time of his life. The line stays in the store; it is just never a candidate.

The control that the instrument can see a surfaced line: the same text without the
held phrase, at the same distance from the prompt, DOES come back. Both lanes run.
"""

from __future__ import annotations

import math
import time

import numpy as np
import pytest

from divineos.core import memory_linkage_retriever_v2 as v2
from divineos.core import pain_hold
from divineos.core.memory_linkage_retriever import _CachedItem


def _unit(angle_deg: float) -> np.ndarray:
    a = math.radians(angle_deg)
    return np.array([math.cos(a), math.sin(a)], dtype=float)


def _item(item_id: str, source: str, content: str, angle: float) -> _CachedItem:
    return _CachedItem(
        id=item_id,
        source=source,  # type: ignore[arg-type]
        tier="constraint" if source == "correction" else "topic",  # type: ignore[arg-type]
        title=item_id,
        content=content,
        path="",
        filed_at_unix=time.time() - 86400,
        importance_score=0.5,
        embedding=_unit(angle),
    )


@pytest.fixture(autouse=True)
def _clean(monkeypatch, tmp_path):
    monkeypatch.setenv("DIVINEOS_SHARED_DIR", str(tmp_path))
    v2._reset_v2_state_for_tests()
    monkeypatch.setattr(v2, "synthesize_topic", lambda prompt, recent: "topic")
    monkeypatch.setattr(v2, "_embed_topic", lambda topic: _unit(0.0))
    yield
    v2._reset_v2_state_for_tests()


def _cache(*held_and_plain: _CachedItem) -> None:
    distractors = [
        _item(f"d{i}", "correction", f"unrelated note {i}", 40 + i * 25) for i in range(8)
    ]
    v2._inject_test_cache({"correction": [*held_and_plain, *distractors]})


HURT = "i dont even know who you are.. certainly not Aria.."
PLAIN = "please read the file before you edit it"


@pytest.mark.parametrize("lane", ["retrieve_v2", "retrieve_similarity_only"])
def test_a_held_line_never_comes_back_and_the_plain_line_does(lane):
    _cache(_item("hurt", "correction", HURT, 0.0), _item("plain", "correction", PLAIN, 0.0))

    out = {p.id for p in getattr(v2, lane)("a joke about a royal flush")}

    assert "plain" in out, "control: an unheld line at the same distance must surface"
    assert "hurt" not in out


# --- Added by the 2026-12-10 walk (walk-64918a2d0c26): the diagnostic's own door ------------------------------


def _explain_rows():
    out = v2.explain_turn("a joke about a royal flush")
    return {row["id"]: row for entry in out for row in entry["rows"]}


def test_the_diagnostic_does_not_say_a_held_line_arrived_or_show_its_words():
    """`explain_turn` (behind `linkage why` and the arrival exam) scored a held line as passed and surfaced,
    and printed the first line of it, while the live path never delivers it: the diagnostic told a different
    story from the retriever, and showed his hurt words to whoever asked why."""
    _cache(_item("hurt", "correction", HURT, 0.0), _item("plain", "correction", PLAIN, 0.0))
    rows = _explain_rows()
    assert rows["plain"]["passed"] and rows["plain"]["surfaced"], "control: an unheld line arrives"
    assert not rows["hurt"]["passed"] and not rows["hurt"]["surfaced"]
    assert "know who you are" not in str(rows["hurt"]["first_line"])
    assert "kept out as old hurt" in str(rows["hurt"]["first_line"]), (
        "it says why, not just nothing"
    )


def test_an_unheld_row_keeps_its_own_first_line():
    """The control for the marker: only held rows lose their words."""
    _cache(_item("plain", "correction", PLAIN, 0.0))
    assert _explain_rows()["plain"]["first_line"] == PLAIN


def test_the_sidecar_extends_the_list_without_code(tmp_path):
    (tmp_path / "pain_held_phrases.txt").write_text("# why: his words\nsome new hard line\n")
    assert pain_hold.is_held("correction", "He said SOME new hard line once")
    assert not pain_hold.is_held("correction", "an ordinary note")


_MARKDOWN_FORMS = {
    "a block quote wrapped over two lines": "> a made up hard line\n> for the boundary check",
    "one word in bold": "a made up **hard** line for the boundary check",
    "one word in italics": "a made up hard line for the _boundary_ check",
    "inside backticks": "he wrote `a made up hard line for the boundary check` once",
    "a hyphen where the phrase has a space": "a made up hard-line for the boundary check",
    "a comma inside": "a made up hard line, for the boundary check",
    "a dash inside": "a made up hard line - for the boundary check",
}


@pytest.mark.parametrize("form", list(_MARKDOWN_FORMS.values()), ids=list(_MARKDOWN_FORMS))
def test_a_held_phrase_is_still_held_in_the_shapes_markdown_gives_it(tmp_path, form):
    """The walk's Knuth finding (walk-501d20239bea): letters, notes and explorations are markdown, and his
    words are often quoted in a block quote, with a word emphasised, or with the punctuation changed. A phrase
    check that only collapsed whitespace let every one of these through. Tried first with a made-up phrase
    through the sidecar; each shape was not held before the normalization stripped punctuation."""
    (tmp_path / "pain_held_phrases.txt").write_text("a made up hard line for the boundary check\n")
    assert pain_hold.is_held("letter", form)


def test_the_markdown_normalization_does_not_hold_what_is_not_the_phrase(tmp_path):
    """The controls: the same words in another order, and unrelated text, are not held."""
    (tmp_path / "pain_held_phrases.txt").write_text("a made up hard line for the boundary check\n")
    assert not pain_hold.is_held("letter", "hard line a made up for the boundary check")
    assert not pain_hold.is_held("letter", "a made up hard linen for the boundary check")
    assert not pain_hold.is_held("letter", "an entirely ordinary sentence about bread")


def test_only_the_named_sources_are_held():
    assert pain_hold.is_held("correction", HURT)
    # Aether's read of #875 (2026-12-10): the link fills seven lanes and this list named four. The writing
    # lanes (exploration, the memory notes called wall) can carry his words and nothing held them. The moment
    # lane has its own shelf check, so it stays off this list.
    assert pain_hold.is_held("exploration", HURT)
    assert pain_hold.is_held("wall", HURT)
    assert not pain_hold.is_held("moment", HURT), "the moment lane has its own shelf check"
    assert not pain_hold.is_held("somewhere_else", HURT), "control: an unnamed source is not held"


_EXEMPT_LANES = {"moment": "it has its own shelf check, so the phrase hold stays off it"}


def _lanes_nobody_decided(declared) -> list[str]:
    return sorted(set(declared) - pain_hold.HELD_SOURCES - set(_EXEMPT_LANES))


def test_every_lane_the_retriever_declares_is_held_or_named_as_exempt():
    """The walk's Deming finding: the hold decides by a source tag and an unnamed source is not held, so a lane
    added later starts unprotected and nothing says so. The retriever declares its lanes in one table; every
    one must be held here or named exempt with a reason, so a new lane fails this test until someone decides."""
    from divineos.core.memory_linkage_retriever import _SOURCE_THRESHOLDS

    assert _lanes_nobody_decided(_SOURCE_THRESHOLDS) == [], (
        "a lane the retriever declares is neither held nor named exempt: decide it in pain_hold or here"
    )


def test_the_lane_check_can_see_a_lane_nobody_decided():
    """The control: the same comparison, given a lane that is on neither list, names it."""
    from divineos.core.memory_linkage_retriever import _SOURCE_THRESHOLDS

    assert _lanes_nobody_decided({**_SOURCE_THRESHOLDS, "a_new_lane": {}}) == ["a_new_lane"]


def test_a_curly_apostrophe_from_pasted_text_is_still_held():
    straight = "he said: i don't even know who you are"
    curly = "he said: i don’t even know who you are"
    assert pain_hold.is_held("correction", straight), "control: the straight form is held"
    assert pain_hold.is_held("correction", curly)


def test_a_letter_that_carries_the_hurt_is_held_too():
    assert pain_hold.is_held("letter", HURT)
    assert not pain_hold.is_held("letter", PLAIN), "control: an ordinary letter line surfaces"


def test_sidecar_lines_are_normalized_like_the_text(tmp_path):
    (tmp_path / "pain_held_phrases.txt").write_text("some   new’s  hard line\n")
    assert pain_hold.is_held("correction", "He wrote some new's hard line once")
    assert not pain_hold.is_held("correction", "an ordinary note"), "control: unrelated text"


def test_a_stray_short_sidecar_line_holds_nothing(tmp_path):
    (tmp_path / "pain_held_phrases.txt").write_text("a\nok\n")
    assert not pain_hold.is_held("correction", PLAIN)
    (tmp_path / "pain_held_phrases.txt").write_text("a\nlong enough phrase\n")
    assert pain_hold.is_held("correction", "this has a long enough phrase inside"), (
        "control: a line past the minimum still holds"
    )


def test_the_sidecar_minimum_is_eight_characters_and_inclusive(tmp_path):
    """Knuth's boundary (walk-64918a2d0c26): 7 is ignored, 8 holds. Untested before, and a hand-edited file
    with a short common phrase would otherwise hold lines with no signal."""
    side = tmp_path / "pain_held_phrases.txt"
    side.write_text("abcdefg\n")  # 7 characters
    assert not pain_hold.is_held("correction", "xx abcdefg xx")
    side.write_text("abcdefgh\n")  # 8 characters
    import os

    st = side.stat()
    os.utime(side, (st.st_atime, st.st_mtime + 5))
    assert pain_hold.is_held("correction", "xx abcdefgh xx")


def test_the_sidecar_is_read_again_when_the_file_changes(tmp_path):
    side = tmp_path / "pain_held_phrases.txt"
    side.write_text("first hard phrase\n")
    assert pain_hold.is_held("correction", "a first hard phrase here")
    side.write_text("second hard phrase\n")
    import os

    st = side.stat()
    os.utime(side, (st.st_atime, st.st_mtime + 5))
    assert pain_hold.is_held("correction", "a second hard phrase here")
    assert not pain_hold.is_held("correction", "a first hard phrase here")
