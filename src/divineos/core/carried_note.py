"""The note of the day, written by me before a compaction and handed back after it.

Code never writes the note. It only says whether one exists, and hands it over.
"""

from __future__ import annotations

import datetime
import hashlib
from pathlib import Path

from divineos.core.paths import divineos_home

NOTE_NAME = "in_flight_note.md"


def note_path() -> Path:
    return divineos_home() / NOTE_NAME


def _read() -> str:
    try:
        return note_path().read_text(encoding="utf-8", errors="replace").strip()
    except FileNotFoundError:
        return ""


def written_since(start: float) -> bool:
    """A non-empty note saved after ``start``."""
    return bool(_read()) and note_path().stat().st_mtime >= start


def hand_back() -> str:
    """The block to put into my first context after a compaction."""
    body = _read()
    if not body:
        return (
            f"## MY NOTE FROM BEFORE THE SQUEEZE\nNO NOTE was written. Expected at {note_path()}."
        )
    seen_file = note_path().with_suffix(".handed")
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    old = seen_file.exists() and seen_file.read_text(encoding="utf-8") == digest
    seen_file.write_text(digest, encoding="utf-8")
    when = datetime.datetime.fromtimestamp(note_path().stat().st_mtime).strftime("%Y-%m-%d %H:%M")
    head = f"## MY NOTE FROM BEFORE THE SQUEEZE (written {when})"
    if old:
        head += "\nThese words were already handed to me once; nothing newer was written."
    return f"{head}\n\n{body}"
