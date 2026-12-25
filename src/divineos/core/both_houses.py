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

import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

from divineos.core.sibling_audit_rounds import SIBLING_HOMES, this_seat

_DOCUMENTS = frozenset({".md", ".txt", ".rst"})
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


def job_files(source: Path, ref: str, base: str = "origin/main") -> tuple[list[str], list[str]]:
    """(files the job changes, the test files among them that still exist on it)."""
    names = _git(source, "diff", "--name-only", f"{base}...{ref}").decode("utf-8").splitlines()
    alive = set(
        _git(source, "diff", "--name-only", "--diff-filter=d", f"{base}...{ref}")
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


def _run_in(folder: Path, tests: list[str]) -> bool:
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
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *tests],
        cwd=folder,
        env=env,
        capture_output=True,
        text=True,
        timeout=_TEST_SECONDS,
        check=False,
    )
    # A run where everything skipped also exits 0 and shows nothing (Aria).
    return done.returncode == 0 and re.search(r"\b[1-9]\d* passed\b", done.stdout) is not None


def check_house(house: Path, source: Path, ref: str, tests: list[str]) -> str:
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
        with tempfile.TemporaryDirectory(prefix="divineos-house-", ignore_cleanup_errors=True) as t:
            folder = Path(t)
            with tarfile.open(fileobj=io.BytesIO(_git(house, "archive", "HEAD"))) as tar:
                tar.extractall(folder, filter="data")
            for name in tests:
                target = folder / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(_git(source, "show", f"{ref}:{name}"))
            if not _run_in(folder, tests):
                return "the job's own tests do not pass on what that window is running"
    except (OSError, subprocess.SubprocessError, tarfile.TarError) as exc:
        return f"could not look ({type(exc).__name__})"
    return ""


def hold(source: Path, ref: str, base: str = "origin/main") -> str:
    """ "" when ``ref`` may land, else why it is held, naming each window."""
    try:
        names, tests = job_files(source, ref, base)
    except (OSError, subprocess.SubprocessError) as exc:
        return f"could not read the job from git ({type(exc).__name__})"
    if all(PurePosixPath(n).suffix.lower() in _DOCUMENTS for n in names):
        return ""  # documents only, or nothing new: there is nothing to run
    if not tests:
        return "the job changes code and brings no test, so nothing can show it works in a window"
    reasons = []
    for seat, house in houses().items():
        if house is None:
            reasons.append(f"{seat}'s window has not recorded where it runs")
            continue
        why = check_house(house, source, ref, tests)
        if why:
            reasons.append(f"{seat}'s window: {why}")
    return "; ".join(reasons)


if __name__ == "__main__":
    print("recorded" if record_house(Path.cwd()) else "not a running house")
