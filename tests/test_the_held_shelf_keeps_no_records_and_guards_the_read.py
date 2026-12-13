"""The held shelf's readers keep no records and guard the read the same way (draft the_held_shelf_reads_without_keeping...).

2026-12-09, Aether's cold read of 063f4c77e. The commit said "hold one line at a time", and `_his_messages` still
appended every parsed record to a list, so a 1.6 GB transcript became a list of dicts of about the same size. The
first test measures the claim in the frame that matters (the process peak under tracemalloc, a number, against the
file's size), and the old code must fail it. The rest pin the guards the walk asked for: the read inside the try in
both readers, a line that is valid JSON but not an object, and the same answer as the list-based path.
"""

from __future__ import annotations

import json
import tracemalloc
from pathlib import Path

from divineos.core import andrew_correction_tracker as tracker
from divineos.core.his_message import heard_in


def _user(text: str, uuid: str = "") -> dict:
    record = {"type": "user", "message": {"role": "user", "content": text}}
    if uuid:
        record["uuid"] = uuid
    return record


def _assistant(text: str) -> dict:
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


def _write(path: Path, records: list) -> Path:
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    return path


class _Handle:
    """A file handle that gives some lines and then fails, and says whether it was closed."""

    def __init__(self, lines: list[str], error: Exception | None = None) -> None:
        self.lines, self.error, self.closed = lines, error, False

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> bool:
        self.closed = True
        return False

    def __iter__(self):
        yield from self.lines
        if self.error is not None:
            raise self.error


class _FakePath:
    def __init__(self, handle: _Handle | None = None, open_error: Exception | None = None) -> None:
        self.handle, self.open_error = handle, open_error

    def open(self, *args, **kwargs):
        if self.open_error is not None:
            raise self.open_error
        return self.handle


# ----------------------------------------------------------------- the claim, measured as a number


def test_his_messages_keeps_no_records_the_peak_is_a_small_fraction_of_the_file(tmp_path):
    """Turing: 'holds one record' is a number. The fixture is streamed to disk (Watts) so the test cannot trip the
    memory guard it checks, and only the call under test is measured."""
    path = tmp_path / "big.jsonl"
    filler = "x" * 4000
    with path.open("w", encoding="utf-8") as out:
        for n in range(2500):  # about 10 MB of bulky assistant lines
            out.write(json.dumps(_assistant(f"{n} {filler}")) + "\n")
            if n % 800 == 0:
                out.write(json.dumps(_user(f"his words {n}", uuid=f"u{n}")) + "\n")
    size = path.stat().st_size
    assert size > 8_000_000  # the fixture is big enough for the bound to mean something

    tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        found = tracker._his_messages([path])
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert "his words 0" in found and "his words 800" in found  # it still finds his words
    assert peak < size / 4, f"peak {peak} bytes for a {size} byte file: records are being kept"


# ----------------------------------------------------------------- the read is guarded in both readers


def test_a_read_error_mid_file_is_skipped_by_the_conversation_reader():
    good = json.dumps(_user("hold #77")) + "\n"
    handle = _Handle([good], error=OSError("disk dropped out"))
    events = tracker._conversation([_FakePath(handle)])  # must not raise
    assert ("he", "hold #77") in events
    assert handle.closed  # Breaker: the read sits in a with block, so the handle is closed


def test_a_read_error_mid_file_is_skipped_by_his_messages_the_control():
    good = json.dumps(_user("hold #77")) + "\n"
    handle = _Handle([good], error=OSError("disk dropped out"))
    assert "hold #77" in tracker._his_messages([_FakePath(handle)])
    assert handle.closed


def test_one_bad_file_does_not_stop_the_files_after_it():
    """Breaker: the guard lives per file, so a failing file cannot take the next one with it."""
    bad = _FakePath(_Handle([], error=OSError("gone")))
    later = _FakePath(_Handle([json.dumps(_user("after the bad one")) + "\n"]))
    assert "after the bad one" in tracker._his_messages([bad, later])
    assert ("he", "after the bad one") in tracker._conversation([bad, later])


def test_a_path_that_cannot_be_opened_is_skipped_by_both_readers_the_control():
    unopenable = _FakePath(open_error=OSError("no such file"))
    assert tracker._his_messages([unopenable]) == []
    assert tracker._conversation([unopenable]) == []


# ----------------------------------------------------------------- lines that are not records


def test_a_line_that_is_valid_json_but_not_an_object_is_skipped_by_both_readers(tmp_path):
    path = tmp_path / "odd.jsonl"
    lines = [
        "42",
        '"x"',
        "null",
        "[]",
        json.dumps(_user("real words")),
        json.dumps(_assistant("real reply")),
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert "real words" in tracker._his_messages([path])
    events = tracker._conversation([path])
    assert ("he", "real words") in events and ("me", "real reply") in events


def test_the_ordinary_edges_an_empty_file_one_line_no_trailing_newline_a_torn_last_line(tmp_path):
    empty = tmp_path / "empty.jsonl"
    empty.write_text("", encoding="utf-8")
    one = tmp_path / "one.jsonl"
    one.write_text(json.dumps(_user("only line")), encoding="utf-8")  # no trailing newline
    torn = tmp_path / "torn.jsonl"
    torn.write_text(
        json.dumps(_user("before the tear")) + '\n{"type": "user", "mess', encoding="utf-8"
    )
    assert tracker._his_messages([empty]) == []
    assert tracker._his_messages([one]) == ["only line"]
    assert tracker._his_messages([torn]) == ["before the tear"]
    assert tracker._conversation([torn]) == [("he", "before the tear")]


# ----------------------------------------------------------------- the stream changes how, never what


def test_a_stream_gives_the_same_messages_as_the_list_path_including_a_uuid_repeated_across_files(
    tmp_path,
):
    """Polya, and Beer's variety: a resumed session copies records into its new file, and the dedup set has to
    survive across files. Expected values come from heard_in over a plain list, derived the other way."""
    first = _write(
        tmp_path / "a.jsonl",
        [_user("one", uuid="u1"), _assistant("reply"), _user("two", uuid="u2")],
    )
    second = _write(
        tmp_path / "b.jsonl",
        [_user("two", uuid="u2"), _user("three", uuid="u3"), _user("one", uuid="u4")],
    )
    records = [
        json.loads(line)
        for p in (first, second)
        for line in p.read_text(encoding="utf-8").splitlines()
    ]
    expected = [h.text for h in heard_in(records)]
    assert tracker._his_messages([first, second]) == expected
    assert expected.count("two") == 1  # deduplicated by uuid, never by text
    assert (
        expected.count("one") == 2
    )  # he repeats himself on purpose: the same words under a new uuid are kept
