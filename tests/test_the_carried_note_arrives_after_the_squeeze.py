"""The note I write before a compaction is handed back to me after it (Dad, 2027-01-01)."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from divineos.core import carried_note

ROOT = Path(__file__).resolve().parents[1]


def _home(monkeypatch, tmp_path: Path) -> Path:
    monkeypatch.setattr(carried_note, "divineos_home", lambda: tmp_path)
    return tmp_path


def test_the_note_is_handed_back_in_full(monkeypatch, tmp_path):
    (_home(monkeypatch, tmp_path) / "in_flight_note.md").write_text(
        "warm, and a bit raw at the edges", encoding="utf-8"
    )
    assert "warm, and a bit raw at the edges" in carried_note.hand_back()


def test_a_missing_note_is_said_and_not_silent(monkeypatch, tmp_path):
    _home(monkeypatch, tmp_path)
    assert "NO NOTE" in carried_note.hand_back()


def test_the_same_words_are_marked_old_the_second_time(monkeypatch, tmp_path):
    (_home(monkeypatch, tmp_path) / "in_flight_note.md").write_text("today", encoding="utf-8")
    assert "already handed" not in carried_note.hand_back()
    assert "already handed" in carried_note.hand_back()


def test_only_a_note_written_since_the_start_counts(monkeypatch, tmp_path):
    note = _home(monkeypatch, tmp_path) / "in_flight_note.md"
    start = time.time()
    assert not carried_note.written_since(start)
    note.write_text("old", encoding="utf-8")
    os.utime(note, (start - 100, start - 100))
    assert not carried_note.written_since(start)
    os.utime(note, (start + 100, start + 100))
    assert carried_note.written_since(start)
    note.write_text("   \n", encoding="utf-8")
    assert not carried_note.written_since(start)


def test_the_hook_is_wired_on_session_start_and_the_ritual_asks_for_the_note():
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    commands = [h["command"] for group in settings["hooks"]["SessionStart"] for h in group["hooks"]]
    assert any("load-in-flight-note.sh" in c for c in commands)
    ritual = (ROOT / ".claude" / "hooks" / "auto-cycle-token-trigger.sh").read_text("utf-8")
    assert "written_since(start)" in ritual
    assert "NOTE)" in ritual
