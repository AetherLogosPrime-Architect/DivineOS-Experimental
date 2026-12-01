"""The CLI wiring guard, with no roster to keep.

Born from a slip on 2026-12-01: a registration line was added to
``cli/__init__.py`` before the module it imports existed, and every
``divineos`` command failed until it was reverted. The older smoke test
(``test_cli_command_modules_all.py``) checks a hand-kept list of 18 modules
out of well over a hundred; a list someone has to remember to extend is a
note, not a guard.

This file discovers the modules itself and checks the wiring in both
directions, reading source with ``ast`` so nothing is imported or executed:

1. every command module the main CLI file names is a real file;
2. every file that defines a ``register`` function is named by the main file
   (otherwise it is a command nothing can reach).

What it does not do: it runs when tests run, not at the moment of an edit,
and it does not prove a module's commands work, only that the wiring is
whole. Modules that import fine and register nothing are the older smoke
test's job.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

CLI_DIR = Path(__file__).resolve().parents[1] / "src" / "divineos" / "cli"


def names_in_source(source: str) -> set[str]:
    """Command-module names a source file pulls in from ``divineos.cli``.

    Covers ``from divineos.cli import a, b`` and ``from divineos.cli.x import y``.
    """
    named: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.ImportFrom) or not node.module:
            continue
        if node.module == "divineos.cli":
            named.update(alias.name for alias in node.names)
        elif node.module.startswith("divineos.cli."):
            named.add(node.module.split(".")[2])
    return named


def registering_modules(directory: Path) -> set[str]:
    """Stems of files in ``directory`` that define a ``register*`` function."""
    found: set[str] = set()
    for path in directory.glob("*.py"):
        if path.stem == "__init__":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("register"):
                found.add(path.stem)
                break
    return found


def test_detector_sees_a_bad_import_and_a_good_one():
    """The guard must be able to fail: shown on synthetic source, so a green
    run means the detector can see a problem, not that it is blind."""
    source = (
        "from divineos.cli import real_commands, ghost_commands\n"
        "from divineos.cli.live_commands import register_live\n"
    )
    assert names_in_source(source) == {"real_commands", "ghost_commands", "live_commands"}
    on_disk = {"real_commands", "live_commands"}
    assert names_in_source(source) - on_disk == {"ghost_commands"}


def test_discovery_finds_the_real_folder():
    """Control: the discovery is looking at the folder it should, and sees
    both the command modules and the main file's imports."""
    files = {p.stem for p in CLI_DIR.glob("*.py")}
    assert len(files) > 100, f"expected a large cli folder at {CLI_DIR}, found {len(files)} files"
    named = names_in_source((CLI_DIR / "__init__.py").read_text(encoding="utf-8", errors="replace"))
    assert "live_line_commands" in named
    assert "live_line_commands" in files


def test_guard_never_imports_the_cli_it_guards():
    """If this file imported divineos.cli, a broken cli main file would stop the
    guard from running at all. It reads the cli as text instead; this pins that
    so a later edit cannot quietly create the loop."""
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    assert not any(name == "divineos" or name.startswith("divineos.") for name in imported), (
        f"the guard must not import the package it guards, found: {sorted(imported)}"
    )


def test_every_name_the_cli_imports_is_a_real_file():
    """A name in cli/__init__.py with no file behind it breaks every command."""
    files = {p.stem for p in CLI_DIR.glob("*.py")}
    named = names_in_source((CLI_DIR / "__init__.py").read_text(encoding="utf-8", errors="replace"))
    missing = sorted(named - files)
    assert not missing, (
        f"cli/__init__.py imports module(s) with no file in {CLI_DIR}: {missing}. "
        "Create the module before registering it."
    )


def test_every_registering_file_is_named_by_the_cli():
    """A file that defines register* but is never named is a command nothing reaches."""
    named = names_in_source((CLI_DIR / "__init__.py").read_text(encoding="utf-8", errors="replace"))
    unreached = sorted(registering_modules(CLI_DIR) - named)
    assert not unreached, (
        f"cli file(s) define register* but cli/__init__.py never imports them: {unreached}. "
        "Wire them in or remove them."
    )


@pytest.mark.parametrize(
    "source,expected",
    [
        ("import os\n", set()),
        ("from divineos.core.x import y\n", set()),
        ("from divineos.cli.a import b\nfrom divineos.cli import c\n", {"a", "c"}),
    ],
)
def test_names_in_source_ignores_unrelated_imports(source, expected):
    assert names_in_source(source) == expected
