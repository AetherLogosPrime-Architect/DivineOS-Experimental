"""A job lands only when it works in both running checkouts.

Dad, 2026-12-24, after jobs sat on main that neither window was running: "How
many times must i say this before its enforced?"

Each running checkout records where it is at session start. The check exports
that checkout's committed HEAD to a temporary folder, lays the job's own test
files over it and runs them there. It judges behaviour, not patch identity: a
clash settled by hand changes the patch and the work is still there (Aletheia).

What a pass does not show: a real turn was never watched, and a test that passes
without the change proves nothing. Could-not-look is never a pass.
"""

from __future__ import annotations

import ast
import io
import os
import subprocess
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET  # nosec B405 - reads only the report our own run wrote
from pathlib import Path, PurePosixPath

from divineos.core.sibling_audit_rounds import SIBLING_HOMES, this_seat

_DOCUMENTS = frozenset({".md", ".rst"})  # not .txt: guards read their lists from .txt
_TEST_SECONDS = 900


def _records() -> Path:
    base = os.environ.get("DIVINEOS_SHARED_DIR") or str(Path.home() / ".divineos-shared")
    return Path(base) / "running_checkouts"


def record_house(repo: Path, seat: str | None = None) -> bool:
    """Write down that ``repo`` is this seat's running checkout. A work copy (``.git`` is a
    file) is not a running house, and an unknown seat is never guessed."""
    seat = seat or this_seat()
    if seat is None or not (Path(repo) / ".git").is_dir():
        return False
    _records().mkdir(parents=True, exist_ok=True)
    (_records() / f"{seat}.txt").write_text(str(Path(repo).resolve()), encoding="utf-8")
    return True


def houses() -> dict[str, Path | None]:
    """Every seat by name, with its recorded running checkout or None."""
    found: dict[str, Path | None] = {}
    for seat in sorted(SIBLING_HOMES):
        try:
            path = Path((_records() / f"{seat}.txt").read_text(encoding="utf-8").strip())
        except OSError:
            found[seat] = None
            continue
        found[seat] = path if (path / ".git").is_dir() else None
    return found


def _git(repo: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True).stdout


def _runs_nowhere(name: str) -> bool:
    """A test, or a document outside the program's own folders. A persona or skill
    written in .md under src/ or .claude/ is read while the program runs."""
    if name.startswith("tests/"):
        return True
    if name.startswith(("src/", "scripts/", ".claude/")):
        return False
    return PurePosixPath(name).suffix.lower() in _DOCUMENTS


def job_files(source: Path, ref: str, base: str = "origin/main") -> tuple[list[str], list[str]]:
    """(files the job changes, the test files among them that still exist on it)."""
    # --no-renames: a moved file must show its old path too, or code moved into
    # tests/ (or renamed to .md) would look like nothing that runs.
    names = (
        _git(source, "diff", "--no-renames", "--name-only", f"{base}...{ref}")
        .decode("utf-8")
        .splitlines()
    )
    alive = set(
        _git(source, "diff", "--no-renames", "--name-only", "--diff-filter=d", f"{base}...{ref}")
        .decode("utf-8")
        .splitlines()
    )
    tests = [
        n
        for n in names
        if n in alive
        and n.startswith("tests/")
        and PurePosixPath(n).name.startswith("test_")
        and n.endswith(".py")
    ]
    return names, tests


def _passed(repo: Path, rev: str, source: Path, ref: str, tests: list[str]) -> set[str]:
    """Which of the job's tests pass on ``repo``'s saved ``rev``, run in an export of it."""
    with tempfile.TemporaryDirectory(prefix="divineos-house-", ignore_cleanup_errors=True) as t:
        folder = Path(t)
        with tarfile.open(fileobj=io.BytesIO(_git(repo, "archive", rev))) as tar:
            tar.extractall(folder, filter="data")
        for name in tests:
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(_git(source, "show", f"{ref}:{name}"))
        # A home of its own: that window's tests may be older than ours and write through
        # Path.home() into the live data homes (Aletheia, 2026-12-24).
        home = folder / "_home"
        home.mkdir(exist_ok=True)
        env = dict(
            os.environ,
            PYTHONPATH=str(folder / "src"),
            HOME=str(home),
            USERPROFILE=str(home),
            DIVINEOS_HOME=str(home / ".divineos"),
            DIVINEOS_SHARED_DIR=str(home / ".divineos-shared"),
        )
        report = home / "junit.xml"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "-p",
                "no:cacheprovider",
                f"--junitxml={report}",
                *tests,
            ],
            cwd=folder,
            env=env,
            capture_output=True,
            text=True,
            timeout=_TEST_SECONDS,
            check=False,
        )
        # No report means the run never happened; reading it raises, which is could-not-look.
        # A skip is not a pass (Aria).
        return {
            f"{case.get('classname')}::{case.get('name')}"
            for case in ET.parse(report).getroot().iter("testcase")  # nosec B314 - our own report
            if not {child.tag for child in case} & {"failure", "error", "skipped"}
        }


def _test_bodies(text: str, module: str) -> dict[str, str]:
    """Every test function in ``text``, named the way the run report names it."""
    found: dict[str, str] = {}

    def walk(body: list[ast.stmt], prefix: str) -> None:
        for node in body:
            if isinstance(node, ast.ClassDef):
                walk(node.body, f"{prefix}.{node.name}")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("test_"):
                    found[f"{prefix}::{node.name}"] = ast.dump(node)

    walk(ast.parse(text).body, module)
    return found


def _own_tests(source: Path, ref: str, base: str, tests: list[str]) -> set[str]:
    """The tests the job added or changed. A house-wide census it only added a list line to
    is not one: it fails in any window that differs from main (Aria, 2026-12-24)."""
    fork = _git(source, "merge-base", base, ref).decode("utf-8").strip()
    own: set[str] = set()
    for name in tests:
        module = name[: -len(".py")].replace("/", ".")
        now = _test_bodies(_git(source, "show", f"{ref}:{name}").decode("utf-8"), module)
        try:
            was = _test_bodies(_git(source, "show", f"{fork}:{name}").decode("utf-8"), module)
        except subprocess.CalledProcessError:
            was = {}  # the job adds this file
        own |= {case for case, body in now.items() if was.get(case) != body}
    return own


def check_house(house: Path, source: Path, ref: str, tests: list[str], must: set[str]) -> str:
    """ "" when the job works in ``house``, else one plain sentence about why not."""
    try:
        # Record files that sleep and extract rewrite are documents, not what runs (Aria).
        changed = _git(house, "status", "--porcelain", "--untracked-files=no").decode("utf-8")
        if any(
            PurePosixPath(line[3:].strip().strip('"')).suffix.lower() not in _DOCUMENTS
            for line in changed.splitlines()
        ):
            return (
                "it has unsaved changes to tracked files, so what runs there is not what is saved"
            )
        if not must <= _passed(house, "HEAD", source, ref, tests):
            return "what the job fixes does not work in what that window is running"
    except (OSError, subprocess.SubprocessError, tarfile.TarError, ET.ParseError) as exc:
        return f"could not look ({type(exc).__name__})"
    return ""


def hold(source: Path, ref: str, base: str = "origin/main") -> str:
    """ "" when ``ref`` may land, else why it is held, naming each window.

    Only tests that fail on ``base`` and pass on the job are asked of a window: a test
    that passes anyway shows nothing, and a house-wide test already red for other reasons
    would refuse the job for ever (Aletheia, with 931 as the case).
    """
    try:
        names, tests = job_files(source, ref, base)
        if all(PurePosixPath(n).suffix.lower() in _DOCUMENTS for n in names):
            return ""  # documents only, or nothing new: there is nothing to run
        if all(_runs_nowhere(n) for n in names):
            return ""  # tests and outside documents: nothing here runs in a window
        if not tests:
            return "the job changes code and brings no test, so nothing can show it works"
        found = houses()
        windows = {seat: house for seat, house in found.items() if house is not None}
        absent = [seat for seat in found if seat not in windows]
        if absent:
            return "; ".join(f"{seat}'s window has not recorded where it runs" for seat in absent)
        on_job = _passed(source, ref, source, ref, tests)
        own = _own_tests(source, ref, base, tests)
        must = {
            case
            for case in on_job - _passed(source, base, source, ref, tests)
            if case.split("[")[0] in own
        }
    except (OSError, subprocess.SubprocessError, tarfile.TarError, ET.ParseError) as exc:
        return f"could not look ({type(exc).__name__})"
    if not must:
        return "no test of the job fails without it and passes with it, so nothing can show it"
    reasons = []
    for seat, house in windows.items():
        why = check_house(house, source, ref, tests, must)
        if why:
            reasons.append(f"{seat}'s window: {why}")
    return "; ".join(reasons)


if __name__ == "__main__":
    print("recorded" if record_house(Path.cwd()) else "not a running house")
