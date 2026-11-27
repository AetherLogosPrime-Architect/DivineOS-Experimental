"""Bandit (MEDIUM+) failed on main itself: three f-strings in moment_links.py put a column list into SQL.

The list is a module constant, so there is no injection here, and the right fix is a `# nosec B608` with the
reason beside it. A nosec is only honest while the interpolated text stays a constant: if a later edit puts a
parameter or a variable into one of those f-strings, the marker would quietly cover an input. So the second
test pins what the marker claims, and the first pins that the file passes the same gate main is held to."""

import ast
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

MODULE = Path(__file__).resolve().parents[1] / "src" / "divineos" / "core" / "moment_links.py"


def _tree():
    return ast.parse(MODULE.read_text(encoding="utf-8"))


_SQL_WORDS = ("SELECT ", "INSERT ", "UPDATE ", "DELETE ")


def _fstrings_that_interpolate(tree):
    """f-strings that put something into SQL text (an id like f"mlink-{x}" is not SQL)."""

    def is_sql(node):
        head = next((v.value for v in node.values if isinstance(v, ast.Constant)), "")
        return str(head).lstrip().startswith(_SQL_WORDS)

    return [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.JoinedStr)
        and any(isinstance(v, ast.FormattedValue) for v in n.values)
        and is_sql(n)
    ]


def test_the_only_text_put_into_sql_by_an_fstring_is_the_column_constant():
    tree = _tree()
    # Module level only (tree.body, not ast.walk, so a local `x = "a"` does not count), and a name assigned
    # exactly once anywhere in the file, so a later rebinding to a parameter cannot hide behind the marker.
    assigned = [
        t.id
        for n in ast.walk(tree)
        if isinstance(n, ast.Assign)
        for t in n.targets
        if isinstance(t, ast.Name)
    ]
    consts = {
        t.id
        for n in tree.body
        if isinstance(n, ast.Assign)
        and isinstance(n.value, ast.Constant)
        and isinstance(n.value.value, str)
        for t in n.targets
        if isinstance(t, ast.Name) and assigned.count(t.id) == 1
    }
    assert "_COLS" in consts, "control: the column list is a module-level string assigned once"
    found = _fstrings_that_interpolate(tree)
    assert found, "control: the file does build SQL with f-strings, or this test pins nothing"
    for node in found:
        for part in node.values:
            if isinstance(part, ast.FormattedValue):
                assert isinstance(part.value, ast.Name) and part.value.id in consts, (
                    f"line {node.lineno}: an f-string in moment_links.py interpolates something "
                    "that is not a module-level string constant; the nosec B608 beside it would now cover an input"
                )


def test_each_such_line_carries_the_marker_and_the_reason():
    lines = MODULE.read_text(encoding="utf-8").splitlines()
    for node in _fstrings_that_interpolate(_tree()):
        text = lines[node.lineno - 1]
        assert "nosec B608" in text and "constant" in text, (
            f"line {node.lineno} lacks marker and reason"
        )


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
