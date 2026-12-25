"""A "#" on one line does not hide the lines after it from the chain reader.

Aletheia, 2026-12-24: newlines become " ; " before lexing, so the comment ran to
the end of the whole command and only the first link was judged.
"""

from __future__ import annotations

import pytest

from divineos.core.command_parsing import runs_only

ALLOWED = (("divineos", "reach"),)


@pytest.mark.parametrize(
    "command",
    [
        "divineos reach x # look first\npython fix.py",
        "divineos reach pr#891\npython fix.py",
        "divineos reach x #\n\npython fix.py",
        "# a note above\npython fix.py",
        "divineos reach x # don't stop here\npython fix.py",
        "divineos reach x # '\nrm victim.txt\n# '",
        'divineos reach x # "\nrm victim.txt\n# "',
        # Aria, 2026-12-25: bash runs the second command in both.
        "divineos reach ${x:- #} ; rm -rf build",
        "divineos reach $'a\\' #' ; rm -rf build",
        # Aletheia, 2026-12-25: the escaped space makes "#x" a word.
        "divineos reach x \\ #x ; rm victim.txt",
    ],
)
def test_a_later_line_is_still_judged(command: str) -> None:
    assert not runs_only(command, ALLOWED)


@pytest.mark.parametrize(
    "command",
    [
        "divineos reach x",
        "divineos reach pr#891",
        "divineos reach x # trailing note",
        "cd /c/repo\ndivineos reach x",
        "# look first\ndivineos reach x",
        "divineos reach x # don't forget",
        "divineos reach x # fixed; see notes",
    ],
)
def test_the_named_command_still_passes(command: str) -> None:
    assert runs_only(command, ALLOWED)
