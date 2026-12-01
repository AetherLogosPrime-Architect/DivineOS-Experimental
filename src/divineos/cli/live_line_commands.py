"""`divineos live-line check BRANCH`: print the live-line verdict for a branch in plain words.

The first caller of core/live_line.py. Exit code 0 only for exempt and ready, 1 for missing, 2 for
could-not-check, so a door can use it later without parsing the words.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import click

from divineos.core import live_line

BASELINE = "scripts/dark_surfaces_baseline.txt"
EXIT_CODES = {"exempt": 0, "ready": 0, "missing": 1, "could-not-check": 2}


def baseline_names(repo: Path, base: str) -> set[str]:
    """The tolerated dark surfaces, read from the BASE ref so a branch cannot edit the list to hide its own."""
    done = subprocess.run(
        ["git", "show", f"{base}:{BASELINE}"], cwd=repo, capture_output=True, text=True
    )
    if done.returncode != 0:
        return set()
    names = set()
    for line in done.stdout.splitlines():
        name = line.split("#", 1)[0].strip()
        if name:
            names.add(name)
    return names


def new_dark_surfaces(repo: Path, base: str) -> list[str]:
    from divineos.core import surface_registry

    return sorted(set(surface_registry.dark_surfaces()) - baseline_names(repo, base))


def _primary_tree(repo: Path) -> Path | None:
    """The primary working tree of the clone this repo belongs to, found through git's common directory."""
    done = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=repo,
        capture_output=True,
        text=True,
    )
    if done.returncode != 0 or not done.stdout.strip():
        return None
    return Path(done.stdout.strip()).parent


def test_python(repo: Path) -> str:
    """The interpreter that runs the diff's tests: a venv in this repo, else the primary tree's, else the one running.

    Found 2026-12-01 by running the real command: under the divineos shim the running interpreter has no test
    runner installed, so every branch read 'the tests did not pass here'. The first piece's own tests could not
    see it because they run inside the test runner, which is the right interpreter by accident. A second work copy
    has no venv of its own, so the primary tree's is looked for too.
    """
    roots = [repo]
    primary = _primary_tree(repo)
    if primary is not None and primary != repo:
        roots.append(primary)
    for root in roots:
        for rel in (".venv/Scripts/python.exe", ".venv/bin/python"):
            candidate = root / rel
            if candidate.exists():
                return str(candidate)
    return sys.executable


def run_tests_here(paths: list[str]) -> bool:
    python = test_python(Path.cwd())
    has_runner = (
        subprocess.run([python, "-c", "import pytest"], capture_output=True).returncode == 0
    )
    if not has_runner:
        # The bool below cannot tell 'tests failed' from 'no tests could run'; say which, on one stderr line.
        print(
            f"[live-line] the test runner is not installed in {python}: no test was run.",
            file=sys.stderr,
        )
        return False
    print(f"[live-line] running the tests with {python}", file=sys.stderr)
    done = subprocess.run([python, "-m", "pytest", "-q", "-x", *paths])
    return done.returncode == 0


def register_live_line_commands(cli: click.Group) -> None:
    @cli.group("live-line")
    def live_line_group() -> None:
        """Is a branch's work already running in my own tree?"""

    @live_line_group.command("check")
    @click.argument("branch")
    @click.option("--base", default="origin/main", show_default=True)
    @click.option(
        "--live", default="HEAD", show_default=True, help="The tree the work should already be in."
    )
    def check(branch: str, base: str, live: str) -> None:
        verdict = live_line.assess(
            Path.cwd(),
            branch,
            live=live,
            base=base,
            run_tests=run_tests_here,
            new_dark=lambda repo: new_dark_surfaces(repo, base),
        )
        click.echo(verdict.describe())
        raise SystemExit(EXIT_CODES[verdict.kind])
