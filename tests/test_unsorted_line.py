"""The standing line: how many of his kept messages are unsorted, never refusing and never claiming anything was read.

Draft: docs/drafts/the_circle_as_structure_aether_own_flow_draft_2026-12-08.md ("The build, written 2026-12-09").
Walk walk-4dd44669a291. A message is "unsorted" only in the concrete sense that the store holds it with no sort
row. The line counts those since a one-time cutoff, and shows the older pile as held, never as read. A store that
cannot be read says so in words and is never an empty line.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from divineos.core import unsorted_line as ul

CUT = "2026-12-09T18:00:00.000+00:00"
BEFORE = "2026-10-04T01:08:49.886+00:00"
AFTER1 = "2026-12-09T18:05:00.000+00:00"
AFTER2 = "2026-12-09T18:30:00.000+00:00"


@pytest.fixture(autouse=True)
def _own_state(tmp_path, monkeypatch):
    monkeypatch.setattr(ul, "state_dir", lambda name: tmp_path / name)


def _kept(seat, said_at, text="words"):
    return SimpleNamespace(
        seat=seat, said_at=said_at, his_text=text, sort_id=f"{seat}-{said_at}", record_found=True
    )


def _line(pending, seat="aether"):
    ul.cutoff_path().parent.mkdir(parents=True, exist_ok=True)
    if not ul.cutoff_path().exists():
        ul.cutoff_path().write_text(CUT, encoding="utf-8")
    return ul.table_line(seat, pending_fn=lambda: pending)


def test_nothing_pending_prints_nothing():
    assert _line([]) == ""


def test_new_unsorted_messages_are_counted_and_the_oldest_is_named_in_his_words():
    out = _line(
        [_kept("aether", AFTER2, "second thing"), _kept("aether", AFTER1, "first thing he said")]
    )
    assert "2 of his kept messages are unsorted" in out
    assert "first thing he said" in out


def test_the_old_pile_is_shown_as_held_and_never_as_read():
    out = _line([_kept("aether", BEFORE), _kept("aether", BEFORE), _kept("aether", AFTER1)])
    assert (
        "1 of his kept messages are unsorted" in out or "1 of his kept message is unsorted" in out
    )
    assert "2 older" in out and "held" in out and "not marked read" in out
    assert "were read" not in out and "was read" not in out


def test_only_old_messages_pending_says_no_new_ones_and_still_shows_the_pile():
    out = _line([_kept("aether", BEFORE), _kept("aether", BEFORE)])
    assert "No new" in out and "2 older" in out


def test_the_other_seats_messages_are_not_counted():
    assert _line([_kept("aria", AFTER1), _kept("aria", BEFORE)], seat="aether") == ""


def test_a_store_that_cannot_be_read_says_so_and_is_never_empty():
    out = _line(None)
    assert out and "could not" in out.lower()


def test_the_cutoff_is_written_once_and_never_moves(monkeypatch):
    first = ul.cutoff()
    assert ul.cutoff() == first
    assert ul.cutoff_path().read_text(encoding="utf-8").strip() == first


def test_the_line_never_raises_on_a_broken_message_row():
    broken = SimpleNamespace(
        seat="aether", said_at=None, his_text=None, sort_id="x", record_found=False
    )
    out = _line([broken])
    assert isinstance(out, str)
