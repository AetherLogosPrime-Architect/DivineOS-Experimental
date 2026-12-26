"""Bandit (MEDIUM+) failed on main itself: three f-strings in moment_links.py put a column list into SQL.

The list is a module constant, so there is no injection here, and the right fix is a `# nosec B608` with the
reason beside it. A nosec is only honest while the interpolated text stays a constant: if a later edit puts a
parameter or a variable into one of those f-strings, the marker would quietly cover an input. So the checks below
pin what the marker claims, and the last one pins that the file passes the same gate main is held to.

2026-12-09, walk-69be7a11011c: the first version of the pin was run against scratch copies of the file with the
constant quietly made non-constant (`_COLS += ...`, `_COLS: str = ...`, a tuple rebinding) and with SQL written in
shapes its finder did not recognise (lowercase, a variable in a trailing f-piece), and it passed every one. The
logic now lives in `_problems(source)`, which the real file must satisfy with none, and each of those shapes must
trip it (Beer: the check needs at least the variety of the edits that could make the marker lie)."""

import ast
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

MODULE = Path(__file__).resolve().parents[1] / "src" / "divineos" / "core" / "moment_links.py"

# Words that make a piece of text SQL. A heuristic on purpose, with Bandit itself as the backstop for a shape this
# misses: the last test runs the real gate on the real file.
_SQL_WORDS = re.compile(r"\b(select|insert|update|delete|from|where|values)\b", re.IGNORECASE)


def _bindings(tree: ast.AST, name: str) -> int:
    """How many places in the whole file bind or rebind this name, in every form Python has for it."""
    count = 0
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Name)
            and node.id == name
            and isinstance(node.ctx, (ast.Store, ast.Del))
        ):
            count += 1  # =, +=, annotated, tuple unpacking, for, with, walrus, del
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            count += sum(1 for a in node.names if (a.asname or a.name).split(".")[0] == name)
        elif (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and node.name == name
        ):
            count += 1
        elif isinstance(node, (ast.Global, ast.Nonlocal)) and name in node.names:
            count += 1
    return count


def _constants(tree: ast.Module) -> set[str]:
    """Module-level names holding a plain string and bound exactly once anywhere in the file."""
    return {
        t.id
        for n in tree.body
        if isinstance(n, ast.Assign)
        and isinstance(n.value, ast.Constant)
        and isinstance(n.value.value, str)
        for t in n.targets
        if isinstance(t, ast.Name) and _bindings(tree, t.id) == 1
    }


def _sql_fstrings(tree: ast.AST) -> list[ast.JoinedStr]:
    """f-strings that put something into text that reads as SQL (an id like f"mlink-{x}" is not SQL)."""
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.JoinedStr):
            continue
        if not any(isinstance(v, ast.FormattedValue) for v in node.values):
            continue
        text = "".join(str(v.value) for v in node.values if isinstance(v, ast.Constant))
        if _SQL_WORDS.search(text):
            out.append(node)
    return out


def _problems(source: str) -> list[str]:
    """Everything wrong with how this source puts text into SQL under a nosec marker. Empty means honest."""
    tree = ast.parse(source)
    lines = source.splitlines()
    consts = _constants(tree)
    found = _sql_fstrings(tree)
    out = []
    if "_COLS" not in consts:
        out.append("the column list _COLS is not a module-level string bound exactly once")
    if not found:
        out.append("no SQL f-string found, so this check would pin nothing")
    for node in found:
        for part in node.values:
            if isinstance(part, ast.FormattedValue) and not (
                isinstance(part.value, ast.Name) and part.value.id in consts
            ):
                out.append(
                    f"line {node.lineno}: an f-string puts something that is not a module-level constant into SQL"
                )
        text = lines[node.lineno - 1]
        if not ("nosec B608" in text and "constant" in text):
            out.append(f"line {node.lineno}: a SQL f-string lacks the marker and the reason")
    return out


REAL = MODULE.read_text(encoding="utf-8")


def test_the_real_file_is_honest():
    assert _problems(REAL) == []


@pytest.mark.parametrize(
    "variant, tail",
    [
        ("augmented after definition", '\n_COLS += ", injected"\n'),
        ("annotated rebinding", '\n_COLS: str = "id"\n'),
        ("tuple rebinding", '\n(_COLS, _x) = ("id", 1)\n'),
        ("rebound in a function", '\n\ndef _f():\n    global _COLS\n    _COLS = "id"\n'),
        ("rebound by a loop", '\nfor _COLS in ("a",):\n    pass\n'),
        ("rebound by an import", "\nfrom os import path as _COLS\n"),
    ],
)
def test_a_quiet_rebinding_of_the_constant_is_refused(variant, tail):
    assert _problems(REAL + tail), (
        f"{variant}: the marker would now cover a name that is no longer constant"
    )


@pytest.mark.parametrize(
    "variant, tail",
    [
        (
            "lowercase sql with a variable",
            '\n\ndef _extra(p):\n    return f"select {p} from t"  # nosec B608 - the constant\n',
        ),
        (
            "variable in a trailing f-piece",
            '\n\ndef _extra2(p):\n    return "SELECT 1 " + f"{p} FROM t"  # nosec B608 - the constant\n',
        ),
        (
            "a new SQL f-string with no marker at all",
            '\n\ndef _extra3():\n    return f"SELECT {_COLS} FROM t"\n',
        ),
        (
            "a new SQL f-string with a marker but no reason",
            '\n\ndef _extra4():\n    return f"SELECT {_COLS} FROM t"  # nosec B608\n',
        ),
    ],
)
def test_sql_written_in_a_shape_the_old_finder_missed_is_refused(variant, tail):
    assert _problems(REAL + tail), f"{variant}: the marker would hide an input or a missing reason"


def test_a_prose_fstring_that_only_mentions_a_word_is_left_alone():
    """The control the other way: an f-string that is not SQL must not be asked for a marker."""
    assert _problems(REAL + '\n\ndef _log(n):\n    return f"read {n} lines"\n') == []


@pytest.mark.skipif(
    shutil.which("bandit") is None
    and not Path(sys.executable).parent.joinpath("bandit.exe").exists(),
    reason="bandit not installed here",
)
def test_the_file_passes_the_gate_main_is_held_to():
    out = subprocess.run(
        [sys.executable, "-m", "bandit", "-ll", "-q", str(MODULE)], capture_output=True, text=True
    )
    assert out.returncode == 0, out.stdout + out.stderr
