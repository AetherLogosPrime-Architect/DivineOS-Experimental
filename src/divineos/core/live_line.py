"""The live-line check: are a branch's changes already running in the author's own tree?

Dad, 2026-11-30: nothing should be pushed without us already using it in our workspace.
Draft: docs/drafts/the_live_line_check_first_piece_draft_2026-12-01.md

It reads facts about the diff, never a claim by the author. It refuses nothing by itself; the push door and
the board call it. "ready" means: patches present in the live tree, the diff's own tests pass there, and the
dark-surface check found nothing new unplugged. It does not mean the thing fires by itself in a real turn.
"""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

DOCUMENT_SUFFIXES = frozenset({".md", ".txt", ".rst"})


@dataclass
class Verdict:
    kind: str  # exempt | ready | missing | could-not-check
    reasons: list[str] = field(default_factory=list)
    patches_missing: list[str] = field(default_factory=list)
    tests: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)

    def describe(self) -> str:
        if self.kind == "exempt":
            return "Only documents changed, so nothing here needs to have run first."
        if self.kind == "could-not-check":
            return "Could not check this branch: " + " ".join(self.reasons)
        if self.kind == "ready":
            return (
                "Ran here: the changes are in your own tree, "
                f"{len(self.tests)} test file(s) passed, and nothing new was left unconnected."
            )
        return "Not ready yet: " + " ".join(self.reasons)


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)
    return done.stdout


def is_document(path: str) -> bool:
    return PurePosixPath(path).suffix.lower() in DOCUMENT_SUFFIXES


def is_test(path: str) -> bool:
    p = PurePosixPath(path)
    return p.suffix == ".py" and p.name.startswith("test_") and "tests" in p.parts


def changed_files(repo: Path, branch: str, base: str) -> list[str]:
    out = _git(repo, "diff", "--name-only", f"{base}...{branch}")
    return [line for line in out.splitlines() if line.strip()]


def patches_missing(repo: Path, branch: str, live: str) -> list[str]:
    out = _git(repo, "cherry", live, branch)
    return [line[2:].strip() for line in out.splitlines() if line.startswith("+")]


def assess(
    repo: Path,
    branch: str,
    live: str = "HEAD",
    base: str = "origin/main",
    run_tests: Callable[[list[str]], bool] | None = None,
    new_dark: Callable[[Path], list[str]] | None = None,
) -> Verdict:
    try:
        files = changed_files(repo, branch, base)
        if not files or all(is_document(f) for f in files):
            return Verdict("exempt", files=files)
        missing = patches_missing(repo, branch, live)
    except (subprocess.CalledProcessError, OSError) as err:
        detail = getattr(err, "stderr", "") or str(err)
        return Verdict("could-not-check", [f"git could not read the branch ({detail.strip()})."])

    tests = [f for f in files if is_test(f)]
    reasons: list[str] = []
    if missing:
        reasons.append(f"{len(missing)} change(s) are not in your own tree yet: carry it in.")
    if not tests:
        reasons.append("The change has no test: add a test.")
    elif not missing:
        if run_tests is None:
            reasons.append("The tests were not run: run them here.")
        elif not run_tests(tests):
            reasons.append("The tests did not pass here: fix them.")
    if new_dark is None:
        reasons.append("The dark-surface check was not run: run the check.")
    else:
        dark = new_dark(repo)
        if dark:
            reasons.append("Left unplugged: " + ", ".join(dark) + ". Connect them.")
    return Verdict("missing" if reasons else "ready", reasons, missing, tests, files)
