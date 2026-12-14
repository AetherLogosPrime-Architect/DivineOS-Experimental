"""Dad, 2026-11-16: every hard thing he said in anger he has also said calmly, so the calm version replaces it.

The memory link's correction loaders handed me his angry text. The house already swaps a hard line for his own
calm version (his_words_door.softened); the loaders now use it, and an entry's label states the day he said the calm
version, never one date for all. Nothing in the raw record changes; only what is shown.
"""

from __future__ import annotations

import json

import numpy as np

from divineos.core import his_words_door as door
from divineos.core import memory_linkage_retriever as mlr

ANGRY = "Dad 2026-10-30, verbatim: 'nothing needs you, may be true but its rude.. being told nothing needs you is a dismissal'"
CALM = 'you could just say "no worries Dad, me and Aria will handle this, and if we see anything that needs your decision we will let you know"'


def _write(tmp_path, entries):
    path = tmp_path / "replacements.json"
    path.write_text(json.dumps({"entries": entries}), encoding="utf-8")
    return path


def _no_shelf(monkeypatch):
    """Main's loaders now ask his shelf (rows he has held) before loading a row, by text and by meaning, and an
    unreadable shelf makes a lane stay silent. These tests are about the CALM VERSION, not the shelf (main has its own
    tests for that), so the shelf is a clear one here: nothing is held. Found 2026-12-13 when bringing #867's current
    head into this branch: all seven failed with an empty list until the shelf was named in the fixture."""
    monkeypatch.setattr(
        mlr, "_shelf_skipper", lambda lane, **kw: lambda text, shown, embedding: False
    )


def _loaded(monkeypatch, texts):
    import divineos.core.corrections as cmod

    monkeypatch.setattr(
        cmod,
        "corrections_with_status",
        lambda: [{"text": t, "timestamp": 1700000000.0 + i} for i, t in enumerate(texts)],
    )
    seen = []

    def embed(text):
        seen.append(text)
        return np.ones(4, dtype=np.float32)

    monkeypatch.setattr(mlr, "_embed_text_impl", embed)
    _no_shelf(monkeypatch)
    return mlr._load_corrections(), seen


def test_a_correction_holding_a_rewritten_line_is_shown_as_his_calm_version(tmp_path, monkeypatch):
    monkeypatch.setattr(
        door,
        "REPLACEMENTS",
        _write(
            tmp_path,
            [
                {
                    "anchor": "being told nothing needs you is a dismissal",
                    "shown_instead": CALM,
                    "said": "2026-10-30",
                }
            ],
        ),
    )
    items, embedded = _loaded(monkeypatch, [ANGRY])
    assert CALM in items[0].content
    assert "dismissal" not in items[0].content
    assert embedded == [items[0].content]  # found by the calm meaning, not the angry one


def test_the_label_names_the_day_he_said_it_not_a_fixed_date(tmp_path, monkeypatch):
    monkeypatch.setattr(
        door,
        "REPLACEMENTS",
        _write(
            tmp_path,
            [
                {
                    "anchor": "being told nothing needs you is a dismissal",
                    "shown_instead": CALM,
                    "said": "2026-10-30",
                }
            ],
        ),
    )
    items, _ = _loaded(monkeypatch, [ANGRY])
    assert "[his calmer version of the same lesson, said 2026-10-30]" in items[0].content
    assert "2026-10-31" not in items[0].content


def test_an_entry_with_no_day_keeps_the_old_label(tmp_path, monkeypatch):
    monkeypatch.setattr(
        door,
        "REPLACEMENTS",
        _write(
            tmp_path,
            [{"anchor": "being told nothing needs you is a dismissal", "shown_instead": CALM}],
        ),
    )
    items, _ = _loaded(monkeypatch, [ANGRY])
    assert door.SOFTENED_LABEL in items[0].content


def test_a_missing_replacements_file_shows_the_text_unchanged(tmp_path, monkeypatch):
    monkeypatch.setattr(door, "REPLACEMENTS", tmp_path / "does_not_exist.json")
    items, _ = _loaded(monkeypatch, [ANGRY])
    assert items[0].content == ANGRY


def test_a_text_without_an_anchor_is_untouched(tmp_path, monkeypatch):
    monkeypatch.setattr(
        door,
        "REPLACEMENTS",
        _write(
            tmp_path,
            [
                {
                    "anchor": "being told nothing needs you is a dismissal",
                    "shown_instead": CALM,
                    "said": "2026-10-30",
                }
            ],
        ),
    )
    items, _ = _loaded(monkeypatch, ["Dad said something else entirely"])
    assert items[0].content == "Dad said something else entirely"


def test_his_open_worklist_rows_are_shown_as_his_calm_version_too(tmp_path, monkeypatch):
    """The worklist loader (the rows he means when he says 'the 265') had the same hole: the angry text went
    straight to me. Same swap, same label."""
    import divineos.core.andrew_correction_tracker as tracker

    monkeypatch.setattr(
        door,
        "REPLACEMENTS",
        _write(
            tmp_path,
            [
                {
                    "anchor": "being told nothing needs you is a dismissal",
                    "shown_instead": CALM,
                    "said": "2026-10-30",
                }
            ],
        ),
    )
    monkeypatch.setattr(
        tracker, "list_open", lambda: [{"id": 840, "text": ANGRY, "timestamp": 1700000000.0}]
    )
    seen = []
    monkeypatch.setattr(
        mlr, "_embed_text_impl", lambda t: seen.append(t) or np.ones(4, dtype=np.float32)
    )
    _no_shelf(monkeypatch)
    items = mlr._load_worklist()
    assert CALM in items[0].content and "dismissal" not in items[0].content
    assert seen == [items[0].content]


def _shelf_holding(monkeypatch, raw_words):
    """A shelf that holds exactly one row, by its RAW words, and says what it was asked. The shelf holds the raw
    words (the skipper's own docstring says its same-text check runs on BOTH the raw row and the version that will be
    shown), so a loader must hand it the raw text, never only the calm one."""
    asked = []

    def skipper(lane, **kw):
        def skip(raw, shown, embedding):
            asked.append((raw, shown))
            return raw == raw_words

        return skip

    monkeypatch.setattr(mlr, "_shelf_skipper", skipper)
    return asked


def _calm_replacements(tmp_path, monkeypatch):
    monkeypatch.setattr(
        door,
        "REPLACEMENTS",
        _write(
            tmp_path,
            [
                {
                    "anchor": "being told nothing needs you is a dismissal",
                    "shown_instead": CALM,
                    "said": "2026-10-30",
                }
            ],
        ),
    )


def test_a_corrections_row_held_by_its_raw_words_does_not_load_even_when_a_calm_version_replaces_it(
    tmp_path, monkeypatch
):
    """Aria's cold read of 92bb3da6e (2026-12-14): the loader swapped in the calm text BEFORE asking the shelf, so a
    row on his shelf by its raw words, whose calm version is different text, passed the same-text check."""
    import divineos.core.corrections as cmod

    _calm_replacements(tmp_path, monkeypatch)
    monkeypatch.setattr(
        cmod,
        "corrections_with_status",
        lambda: [{"text": ANGRY, "timestamp": 1700000000.0}],
    )
    monkeypatch.setattr(mlr, "_embed_text_impl", lambda t: np.ones(4, dtype=np.float32))
    asked = _shelf_holding(monkeypatch, ANGRY)
    assert mlr._load_corrections() == []
    assert asked and asked[0][0] == ANGRY and asked[0][1] != ANGRY


def test_a_worklist_row_held_by_its_raw_words_does_not_load_even_when_a_calm_version_replaces_it(
    tmp_path, monkeypatch
):
    import divineos.core.andrew_correction_tracker as tracker

    _calm_replacements(tmp_path, monkeypatch)
    monkeypatch.setattr(
        tracker, "list_open", lambda: [{"id": 840, "text": ANGRY, "timestamp": 1700000000.0}]
    )
    monkeypatch.setattr(mlr, "_embed_text_impl", lambda t: np.ones(4, dtype=np.float32))
    asked = _shelf_holding(monkeypatch, ANGRY)
    assert mlr._load_worklist() == []
    assert asked and asked[0][0] == ANGRY and asked[0][1] != ANGRY


def test_a_row_the_shelf_does_not_hold_still_loads_as_its_calm_version(tmp_path, monkeypatch):
    """The control: the same loaders, a shelf that holds something else, the calm version still shown."""
    import divineos.core.corrections as cmod

    _calm_replacements(tmp_path, monkeypatch)
    monkeypatch.setattr(
        cmod,
        "corrections_with_status",
        lambda: [{"text": ANGRY, "timestamp": 1700000000.0}],
    )
    monkeypatch.setattr(mlr, "_embed_text_impl", lambda t: np.ones(4, dtype=np.float32))
    _shelf_holding(monkeypatch, "some other held words")
    items = mlr._load_corrections()
    assert len(items) == 1 and CALM in items[0].content


def test_an_empty_anchor_matches_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(
        door,
        "REPLACEMENTS",
        _write(tmp_path, [{"anchor": "", "shown_instead": CALM, "said": "2026-10-30"}]),
    )
    items, _ = _loaded(monkeypatch, [ANGRY])
    assert items[0].content == ANGRY
