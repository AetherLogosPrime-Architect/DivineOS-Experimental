"""The continuity detector finds my last reply from the END of the transcript, and finds the same one.

Measured 2026-12-12 on a 1.3 GB transcript: `run_continuity_audit` took about 5.1 s by itself against the router's
6 s budget (the router said twice that day it "could not run: exceeded its time budget"), while the two audits
beside it took 0.05 and 0.07 s. The cause is `_last_assistant_text`, which parsed every line of the file from the
top to keep the last assistant text. The house already had the reader that stops at the end
(`operating_loop/transcript_tail.tail_windows`, used by the router's own Stop helpers); this detector never
switched to it, and `test_stop_checks_read_the_end.py` only catches surfaces that are registered in the router.

Two halves, both pinned here: it must not parse the first line of a big file, and it must return exactly what the
whole-file loop returned, including the odd shapes (the last record a string, an empty text part, the last
assistant text sitting behind more than a whole window of other records).
"""

from __future__ import annotations

import json

import pytest

from divineos.core.operating_loop import continuity_frame_detector as cfd

SENTINEL = "OLDEST-RECORD-SENTINEL-do-not-parse-me"


def _assistant(text: str) -> str:
    return json.dumps(
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [{"type": "text", "text": text}]},
        }
    )


def _assistant_string(text: str) -> str:
    return json.dumps({"type": "assistant", "message": {"role": "assistant", "content": text}})


def _tool_only() -> str:
    return json.dumps(
        {
            "type": "assistant",
            "message": {
                "role": "assistant",
                "content": [{"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}],
            },
        }
    )


def _user(text: str) -> str:
    return json.dumps({"type": "user", "message": {"role": "user", "content": text}})


def _write(tmp_path, lines: list[str]) -> str:
    path = tmp_path / "session.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(path)


def _whole_file_answer(path: str) -> str:
    """The old loop, kept here as the oracle: every line, the last assistant text wins."""
    last = ""
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            msg = rec.get("message", {}) if isinstance(rec, dict) else {}
            if not isinstance(msg, dict) or msg.get("role") != "assistant":
                continue
            content = msg.get("content", [])
            if isinstance(content, list):
                parts = [
                    c.get("text", "")
                    for c in content
                    if isinstance(c, dict) and c.get("type") == "text"
                ]
                if parts:
                    last = "\n".join(parts)
            elif isinstance(content, str):
                last = content
    return last


def test_a_big_file_is_not_parsed_from_its_first_line(tmp_path, monkeypatch):
    pad = "x" * 150
    lines = [_assistant(SENTINEL)]
    for i in range(9000):
        lines.append(_user(f"old question {i} {pad}"))
        lines.append(_assistant(f"old answer {i} {pad}"))
    lines += [_user("the question"), _assistant("the reply I just wrote")]
    path = _write(tmp_path, lines)

    real = json.loads
    hits = {"n": 0}

    def counting(s, *args, **kwargs):
        if isinstance(s, (str, bytes)) and SENTINEL in (s if isinstance(s, str) else s.decode()):
            hits["n"] += 1
        return real(s, *args, **kwargs)

    monkeypatch.setattr(json, "loads", counting)

    assert cfd._last_assistant_text(path) == "the reply I just wrote"
    assert hits["n"] == 0, (
        "the detector parsed the first line of the transcript to find its last reply"
    )


@pytest.mark.parametrize("start", [256, 4096, 10007])
def test_a_windowed_read_returns_what_the_whole_file_loop_returned(tmp_path, monkeypatch, start):
    """Small odd windows cut records mid-line; the answer must not move. The control is the old loop itself."""
    monkeypatch.setattr(cfd, "_TAIL_START", start)
    monkeypatch.setattr(cfd, "_TAIL_MAX", start * 16)
    pad = "y" * 120
    lines = [_assistant("the very first reply")]
    for i in range(400):
        lines += [_user(f"q{i} {pad}"), _assistant(f"a{i} {pad}")]
    lines += [
        _user("last question"),
        _assistant("two blocks, first"),
        _tool_only(),
        _assistant("second block"),
    ]
    path = _write(tmp_path, lines)

    assert cfd._last_assistant_text(path) == _whole_file_answer(path) == "second block"


def test_the_last_assistant_text_behind_more_than_a_whole_window_is_still_found(
    tmp_path, monkeypatch
):
    """The widening is real: with a window far smaller than the stretch after my last reply, the answer is still
    the one the whole file gives, never an empty string from a window that held no assistant text."""
    monkeypatch.setattr(cfd, "_TAIL_START", 256)
    monkeypatch.setattr(cfd, "_TAIL_MAX", 1024)
    pad = "z" * 200
    lines = [_assistant("my last words")] + [_user(f"notice {i} {pad}") for i in range(200)]
    path = _write(tmp_path, lines)

    assert cfd._last_assistant_text(path) == "my last words" == _whole_file_answer(path)


@pytest.mark.parametrize(
    "tail",
    [
        [_assistant("an earlier reply"), _assistant_string("a plain-string reply")],
        [_assistant("an earlier reply"), _assistant_string("")],
        [_assistant("the reply"), _tool_only()],
        [_assistant("the reply"), "this line is not json at all"],
        [_assistant("the reply"), ""],
    ],
)
def test_the_odd_shapes_agree_with_the_whole_file_loop(tmp_path, tail):
    path = _write(tmp_path, [_user("a question")] + tail)
    assert cfd._last_assistant_text(path) == _whole_file_answer(path)


def test_a_reply_holding_a_line_separator_character_is_not_cut_in_two(tmp_path, monkeypatch):
    """Popper's severe test (walk-b62c3d2fac9f): U+2028 is not escaped by JSON, and str.splitlines() would break a
    record on it. The windows split on newline only, so the reply comes back whole, as the whole-file loop gave it."""
    monkeypatch.setattr(cfd, "_TAIL_START", 256)
    monkeypatch.setattr(cfd, "_TAIL_MAX", 2048)
    reply = "before the separator after the separator"
    record = json.dumps(
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [{"type": "text", "text": reply}]},
        },
        ensure_ascii=False,
    )
    assert " " in record
    path = _write(tmp_path, [_user("q " + "p" * 400)] * 30 + [record])

    assert cfd._last_assistant_text(path) == reply == _whole_file_answer(path)


def test_a_file_written_with_windows_line_endings_answers_the_same(tmp_path, monkeypatch):
    """The windows normalise newlines and a whole read must agree, whichever window finds the answer."""
    monkeypatch.setattr(cfd, "_TAIL_START", 256)
    monkeypatch.setattr(cfd, "_TAIL_MAX", 2048)
    lines = (
        [_assistant("an old reply")]
        + [_user("q " + "w" * 300)] * 20
        + [_assistant("the last reply")]
    )
    path = tmp_path / "crlf.jsonl"
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode("utf-8"))

    assert cfd._last_assistant_text(str(path)) == "the last reply" == _whole_file_answer(str(path))


def test_an_unreadable_or_missing_transcript_is_still_an_empty_string(tmp_path):
    assert cfd._last_assistant_text(str(tmp_path / "nope.jsonl")) == ""
    assert cfd._last_assistant_text(str(tmp_path)) == ""
