"""Aletheia 2026-12-23: the two printers that read his held lines back on every message."""

import numpy as np
import pytest

from divineos.core import his_lessons_shelf as shelf
from divineos.core import his_words_door as door
from divineos.core import sibling_corrections as sc

HELD = "please stop counting the chairs in the hallway before breakfast every single day"
FREE = "the garden gate wants oil before the rain comes back through the valley again"


def _store(name, rows, error=None):
    return sc.SiblingStore(name, "x", rows, error)


@pytest.fixture
def notebooks(monkeypatch):
    books = {name: _store(name, []) for name in sc.SIBLING_HOMES}
    first = next(iter(books))
    books[first] = _store(first, [(1, "2026-12-01", "HELD", "  " + HELD.upper())])
    monkeypatch.setattr(sc, "read_sibling", lambda name: books[name])
    return books


@pytest.fixture
def one_vector(monkeypatch):
    monkeypatch.setattr(door, "_embed_query", lambda text: np.array([1.0], dtype="float32"))
    monkeypatch.setattr(door, "softened", lambda text: None)


def _door_look(monkeypatch):
    items = [
        door.Passage(t, f"2026-12-0{n}", f"2026-12-0{n}T00:00:00Z")
        for n, t in ((1, HELD), (2, FREE))
    ]
    monkeypatch.setattr(door, "_load_index", lambda d: (items, np.ones((2, 1), dtype="float32")))
    return door.look("what did he say about the chairs and the gate today")


def test_the_door_keeps_a_held_line_back_and_still_quotes_the_rest(
    monkeypatch, notebooks, one_vector
):
    assert [h.passage.text for h in _door_look(monkeypatch).hits] == [FREE]


def test_the_door_says_so_when_a_notebook_cannot_be_read(monkeypatch, notebooks, one_vector):
    first = next(iter(notebooks))
    notebooks[first] = _store(first, None, "database disk image is malformed")
    found = _door_look(monkeypatch)
    assert not found.looked and "could not be checked" in found.reason


def test_the_shelf_keeps_a_held_lesson_back(monkeypatch, notebooks, one_vector):
    blank = dict.fromkeys(shelf.Lesson.__dataclass_fields__, "")
    lessons = [shelf.Lesson(**{**blank, "words": w, "line": w[:20]}) for w in (HELD, FREE)]
    monkeypatch.setattr(shelf, "_load", lambda d: (lessons, np.ones((2, 1), dtype="float32")))
    monkeypatch.setattr(shelf, "meant_for", lambda les, me: True)
    brought, why = shelf.bring("what did he teach about the chairs", next(iter(shelf.FAMILY)))
    assert why == "" and [b.lesson.words for b in brought] == [FREE]


def test_a_line_on_the_hurt_hold_is_kept_back_with_no_held_row(monkeypatch):
    monkeypatch.setattr(sc.pain_hold, "is_held", lambda source, text: text == HELD)
    may = sc.printable_check(_store("one", []))
    assert not may("one", 1, HELD)
    assert may("one", 2, FREE)


def test_a_line_held_in_a_notebook_is_kept_back_when_printed_from_that_same_notebook():
    may = sc.printable_check(
        _store("one", [(1, "2026-12-01", "HELD", HELD), (2, "2026-12-02", "OPEN", HELD)])
    )
    assert not may("one", 2, HELD)


def test_a_passage_cut_across_a_held_line_is_not_quoted(monkeypatch):
    line = "the long sentence he set down about the week his chair finally gave out on him"
    seats = {"one": _store("one", [(1, "2026-12-01", "HELD", line)])}
    monkeypatch.setattr(sc, "SIBLING_HOMES", {"one": "x"})
    monkeypatch.setattr(sc, "read_sibling", lambda name: seats[name])
    may_show, why = sc.may_quote()
    assert not why
    assert not may_show(line[20:] + " and then we talked about something else entirely")
    assert not may_show(line.replace(" about", ", about:") + ".")
    assert may_show("a passage about the garden that shares nothing with the held line at all")
