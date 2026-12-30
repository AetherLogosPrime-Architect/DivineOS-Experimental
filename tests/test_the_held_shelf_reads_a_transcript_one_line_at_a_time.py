"""A hand confirmation reads a transcript one line at a time, never the whole file into memory.

2026-12-08, Aether's cold read of #879: `_conversation` and `_his_messages` did
`path.read_text(...).splitlines()` on each transcript from `_default_transcripts()`. Transcripts here run to
1.1 GB and 1.6 GB, so one hand confirmation would hold several gigabytes and the memory guard refuses much
smaller things. A line-by-line read holds one line.

The test makes a whole-file read of a transcript impossible (read_text raises on a .jsonl) and asks the two
readers for what is in the file. A reader that slurps the file meets the OSError its own handler swallows, so
it returns nothing and the assertions fail; a reader that walks lines gets the messages.
"""

from __future__ import annotations

import json
from pathlib import Path

from divineos.core import andrew_correction_tracker as tracker


def _transcript(tmp_path: Path) -> Path:
    path = tmp_path / "session.jsonl"
    records = [
        {"type": "user", "message": {"role": "user", "content": "hold #77"}},
        {
            "type": "assistant",
            "message": {"content": [{"type": "text", "text": "I am proposing row 77."}]},
        },
    ]
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    return path


def _no_whole_file_reads(monkeypatch) -> None:
    real = Path.read_text

    def refuse(self, *args, **kwargs):
        if self.suffix == ".jsonl":
            raise OSError("a transcript must not be read whole into memory")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", refuse)


def test_his_messages_are_found_without_a_whole_file_read(tmp_path, monkeypatch):
    path = _transcript(tmp_path)
    _no_whole_file_reads(monkeypatch)
    assert "hold #77" in tracker._his_messages([path])


def test_the_conversation_is_found_without_a_whole_file_read(tmp_path, monkeypatch):
    path = _transcript(tmp_path)
    _no_whole_file_reads(monkeypatch)
    events = tracker._conversation([path])
    assert ("he", "hold #77") in events
    assert ("me", "I am proposing row 77.") in events
