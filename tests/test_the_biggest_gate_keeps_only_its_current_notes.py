"""The pre-tool-use gate file may not quietly grow back into a diary.

The gate's notes once reached about half the file (1,340 lines of notes around
940 lines of code), because every new exploit shape added a paragraph and none was
ever taken out. They were condensed to the current meaning (PR #850). This pins a
ceiling on the share of the file that is notes (docstring lines plus comment lines)
so the same growth fails loudly instead of quietly.

It does not judge whether a note is good, only how much note there is. If a change
adds only code and trips it, the measure is wrong and the ceiling moves, with the
reason written in the draft note beside this PR.
"""

from __future__ import annotations

import ast
import io
import tokenize
from pathlib import Path

GATE = (
    Path(__file__).resolve().parent.parent / "src" / "divineos" / "hooks" / "pre_tool_use_gate.py"
)
CEILING = 0.40


def _notes_share(source: str) -> tuple[int, int, float]:
    total = len(source.splitlines())
    tree = ast.parse(source)
    docstring_lines = 0
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            text = ast.get_docstring(node, clean=False)
            if text is not None:
                docstring_lines += text.count("\n") + 1
    comment_lines = sum(
        1
        for tok in tokenize.generate_tokens(io.StringIO(source).readline)
        if tok.type == tokenize.COMMENT
    )
    notes = docstring_lines + comment_lines
    return notes, total, notes / total


def test_the_gate_file_is_read_and_has_notes_to_measure():
    """A control: the measure must find notes where there are notes, or a pass is empty."""
    notes, total, _ = _notes_share(GATE.read_text(encoding="utf-8"))
    assert total > 500
    assert notes > 50


def test_the_gate_notes_stay_under_the_ceiling():
    notes, total, share = _notes_share(GATE.read_text(encoding="utf-8"))
    assert share <= CEILING, (
        f"{notes} of {total} lines in pre_tool_use_gate.py are notes ({share:.0%}), above the "
        f"{CEILING:.0%} ceiling. Condense an older note in the same change."
    )


def test_the_measure_sees_a_planted_diary():
    """Plant a file that is mostly comments and require the measure to flag it."""
    diary = "\n".join(["# a long history of how this check got narrower"] * 80 + ["x = 1"] * 20)
    _, _, share = _notes_share(diary)
    assert share > CEILING
