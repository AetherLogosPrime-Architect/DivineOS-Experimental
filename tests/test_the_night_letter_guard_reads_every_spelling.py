"""The night-letter guard judges the file Windows would open, not only the name as typed.

Windows opens ``name.md.``, ``name.md `` and ``name.md::$DATA`` as the file ``name.md``. A guard that matched the
literal name would refuse the plain spelling and let each of those through (the #902 finding, folded into the
guard that replaces the old overwrite check). Each spelling below must be refused for every tool that changes
a file, and a name that is not a night letter must stay allowed whatever dots follow it.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from divineos.core import night_letter as nl

LETTER = "the-night-letter-to-andrew-2026-11-03.md"

SPELLINGS = [
    LETTER,
    LETTER + ".",
    LETTER + " ",
    LETTER + "::$DATA",
    LETTER.replace(".md", ".MD") + ". .",
    LETTER + " . ",
    "The-Night-Letter-To-Andrew-2026-11-03.Md",
]


@pytest.mark.parametrize("spelling", SPELLINGS)
def test_every_spelling_windows_opens_as_the_letter_is_a_night_letter_path(spelling):
    assert nl.is_night_letter_path("C:/letters/" + spelling)
    assert nl.is_night_letter_path("C:\\letters\\" + spelling)


@pytest.mark.parametrize("tool", ["Write", "Edit", "MultiEdit", "write"])
@pytest.mark.parametrize("spelling", SPELLINGS)
def test_the_guard_refuses_every_changing_tool_on_every_spelling(tool, spelling):
    assert nl.guard_reason(tool, {"file_path": "C:/letters/" + spelling}) is not None


def test_reading_every_spelling_stays_open():
    for spelling in SPELLINGS:
        assert nl.guard_reason("Read", {"file_path": "C:/letters/" + spelling}) is None


@pytest.mark.parametrize(
    "name",
    [
        "some-other-letter.md.",
        "the-night-letter-to-aria-2026-11-03.md",
        "the-night-letter-to-andrew-tonight.md",
        "the-night-letter-to-andrew-2026-11-03.md.bak",
        "notes::$DATA",
    ],
)
def test_a_name_that_is_not_a_night_letter_stays_allowed_whatever_follows_it(name):
    assert not nl.is_night_letter_path("C:/letters/" + name)
    assert nl.guard_reason("Write", {"file_path": "C:/letters/" + name}) is None


@pytest.mark.skipif(
    os.name != "nt", reason="only Windows opens a trailing dot, space or stream as the file"
)
@pytest.mark.parametrize("tail", [".", " ", "::$DATA"])
def test_the_real_file_agrees_on_a_spelling_windows_opens(tmp_path: Path, tail: str):
    """No injected path logic: write a real night letter, then ask the guard about the spelling Windows opens
    as that same file, which is what runs in the house."""
    real = tmp_path / LETTER
    real.write_text("## From aether\n", encoding="utf-8")
    assert nl.guard_reason("Write", {"file_path": str(real) + tail}) is not None
