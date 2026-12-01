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


def patches_missing(repo: Path, branch: str, live: str, base: str = "origin/main") -> list[str]:
    # The limit keeps main's own commits out of the count: a head cut from a newer main than my live branch would
    # otherwise be charged with work that is not its own (found by the council walk, 2026-12-01).
    out = _git(repo, "cherry", live, branch, base)
    return [line[2:].strip() for line in out.splitlines() if line.startswith("+")]


#: The closed set of board states. A new state needs a phrase in house_note_for and a test.
HOUSE_KINDS = ("docs-only", "nothing-new", "all-carried", "not-carried", "could-not-look")


@dataclass(frozen=True)
class HouseState:
    """The cheap part of the check, for a board: how many of a branch's changes are in my live tree.

    "Carried" means one concrete thing: every commit of the branch after ``base`` shows with a minus in
    ``git cherry <live> <branch> <base>``, that is, its patch is already in my live branch (a cherry-pick counts).
    It does not mean the change ran or is plugged in: no test is run and the dark-surface list is not read.
    The count is commits, not size, and "docs only" is a fact about file types. This is me reading my own tree
    (self-audit); it is not evidence to offer the auditor, who reads from origin. The push door reuses the kind
    and the counts and never parses the note's wording.
    """

    kind: str
    not_carried: int = 0
    total: int = 0
    missing: tuple[str, ...] = ()


def house_state(repo: Path, ref: str, live: str = "HEAD", base: str = "origin/main") -> HouseState:
    """Read git for one branch or commit; anything git cannot read is could-not-look, never carried."""
    try:
        files = changed_files(repo, ref, base)
        if not files:
            return HouseState("nothing-new")
        if all(is_document(f) for f in files):
            return HouseState("docs-only")
        lines = [ln for ln in _git(repo, "cherry", live, ref, base).splitlines() if ln.strip()]
    except (subprocess.CalledProcessError, OSError):
        return HouseState("could-not-look")
    missing = tuple(ln[2:].strip() for ln in lines if ln.startswith("+"))
    kind = "not-carried" if missing else "all-carried"
    return HouseState(kind, len(missing), len(lines), missing)


def house_note_for(state: HouseState) -> str:
    """One plain phrase for the board. Information only: no total, no score."""
    if state.kind == "docs-only":
        return "docs only, nothing to run"
    if state.kind == "nothing-new":
        return "nothing new on this branch"
    if state.kind == "could-not-look":
        return "could not look"
    noun = "change" if state.total == 1 else "changes"
    if state.kind == "all-carried":
        if state.total == 1:
            return "the 1 change is carried in my tree"
        return f"all {state.total} {noun} carried in my tree"
    return f"{state.not_carried} of {state.total} {noun} not in my tree"


def house_note(repo: Path, ref: str, live: str = "HEAD", base: str = "origin/main") -> str:
    return house_note_for(house_state(repo, ref, live, base))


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
        missing = patches_missing(repo, branch, live, base)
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
