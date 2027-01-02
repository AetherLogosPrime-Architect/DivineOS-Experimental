"""The wrapper refuses to push while a merge is unfinished.

2026-12-12: on #825 I chained "commit the merge, then push" and the commit step reported nothing, so
the merge sat staged and uncommitted. The wrapper pushed HEAD, which was still the OLD commit, found the
remote already equal to it, and printed PUSHED+VERIFIED. A push of nothing read as success, and I nearly
told Dad the branch had moved. The wrapper cannot know what I meant to push, but it can know that git
itself says a merge is in progress, and a push in that state is never what anyone meant.

Real repositories, the real script. The control is the same repo with the merge finished, which must still
push, so the refusal is shown to be about the unfinished merge and not about this setup.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
WRAPPER = REPO_ROOT / "scripts" / "divineos_push.sh"


def _working_bash() -> str | None:
    candidates = []
    git = shutil.which("git")
    if git:
        candidates.append(str(Path(git).with_name("bash.exe")))
        candidates.append(str(Path(git).parents[1] / "bin" / "bash.exe"))
    found = shutil.which("bash")
    if found:
        candidates.append(found)
    for candidate in candidates:
        if not os.path.exists(candidate):
            continue
        try:
            probe = subprocess.run(
                [candidate, "-c", "echo ok"], capture_output=True, text=True, timeout=20
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if probe.returncode == 0 and probe.stdout.strip() == "ok":
            return candidate
    return None


BASH = _working_bash()

pytestmark = [
    pytest.mark.skipif(not WRAPPER.exists(), reason="wrapper absent from this checkout"),
    pytest.mark.skipif(BASH is None, reason="no working bash on this platform"),
    pytest.mark.skipif(shutil.which("git") is None, reason="no git on this platform"),
]


def _git(*args: str, cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        check=check,
        capture_output=True,
        text=True,
        timeout=120,
    )


def _repo_with_a_merge_in_progress(tmp_path: Path) -> tuple[Path, Path]:
    bare = tmp_path / "remote.git"
    subprocess.run(
        ["git", "init", "--bare", "--initial-branch=main", str(bare)],
        check=True,
        capture_output=True,
        timeout=120,
    )
    work = tmp_path / "work"
    subprocess.run(
        ["git", "clone", str(bare), str(work)], check=True, capture_output=True, timeout=120
    )
    _git("config", "user.email", "t@example.com", cwd=work)
    _git("config", "user.name", "t", cwd=work)
    (work / "list.txt").write_text("one\n", encoding="utf-8")
    _git("add", "list.txt", cwd=work)
    _git("commit", "-m", "base", cwd=work)
    _git("push", "origin", "main", cwd=work)
    _git("checkout", "-b", "side", cwd=work)
    (work / "list.txt").write_text("one\nside\n", encoding="utf-8")
    _git("commit", "-am", "side adds a line", cwd=work)
    _git("checkout", "main", cwd=work)
    (work / "list.txt").write_text("one\nmain\n", encoding="utf-8")
    _git("commit", "-am", "main adds a different line", cwd=work)
    _git("checkout", "side", cwd=work)
    merged = _git("merge", "main", cwd=work, check=False)
    assert merged.returncode != 0, "the setup must leave a real conflict, or this proves nothing"
    return work, bare


def _run_wrapper(work: Path, destination: str = "side-landed") -> subprocess.CompletedProcess:
    """The short destination form is what real pushes use, so it is what the control must use."""
    env = {**os.environ, "DIVINEOS_HOME": str(work.parent / "home")}
    return subprocess.run(
        [BASH, str(WRAPPER), "origin", f"HEAD:{destination}"],
        cwd=str(work),
        capture_output=True,
        text=True,
        timeout=300,
        env=env,
    )


def _remote_has(bare: Path, ref: str) -> bool:
    out = subprocess.run(
        ["git", "ls-remote", str(bare), ref], capture_output=True, text=True, timeout=60
    )
    return bool(out.stdout.strip())


def test_a_push_during_an_unfinished_merge_is_refused_and_nothing_moves(tmp_path):
    work, bare = _repo_with_a_merge_in_progress(tmp_path)
    ran = _run_wrapper(work)
    assert ran.returncode != 0
    assert "unfinished merge" in (ran.stdout + ran.stderr).lower()
    assert not _remote_has(bare, "refs/heads/side-landed")


def test_the_refusal_is_not_printed_as_a_verified_push(tmp_path):
    work, _ = _repo_with_a_merge_in_progress(tmp_path)
    ran = _run_wrapper(work)
    assert "PUSHED+VERIFIED" not in ran.stdout + ran.stderr


def _finish_the_merge(work: Path) -> None:
    (work / "list.txt").write_text("one\nmain\nside\n", encoding="utf-8")
    _git("add", "list.txt", cwd=work)
    _git("commit", "--no-edit", cwd=work)


def test_control_the_same_repo_with_the_merge_finished_still_pushes(tmp_path):
    work, bare = _repo_with_a_merge_in_progress(tmp_path)
    _finish_the_merge(work)
    ran = _run_wrapper(work)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "PUSHED+VERIFIED" in ran.stdout + ran.stderr
    assert _remote_has(bare, "refs/heads/side-landed")


def test_a_destination_written_as_a_full_ref_is_verified_against_that_branch(tmp_path):
    """Found 2026-12-12 by this file's own control: HEAD:refs/heads/x pushed fine and the wrapper then asked the
    remote for refs/heads/refs/heads/x, found nothing and reported a clean push as PUSH_FAILED_silently."""
    work, bare = _repo_with_a_merge_in_progress(tmp_path)
    _finish_the_merge(work)
    ran = _run_wrapper(work, destination="refs/heads/side-landed")
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "PUSHED+VERIFIED" in ran.stdout + ran.stderr
    assert _remote_has(bare, "refs/heads/side-landed")


def test_the_refusal_also_holds_in_a_linked_work_copy_which_is_where_pushes_really_run(tmp_path):
    """Godel's blind spot (walk-75eb2de19e96): every push of mine goes out from a linked work copy, where
    MERGE_HEAD lives in that copy's own git directory. The refusal must fire there, and it must also leave
    the verdict file saying REFUSED, so the reader at the end of a reply is not told a push succeeded."""
    work, bare = _repo_with_a_merge_in_progress(tmp_path)
    _git("merge", "--abort", cwd=work)
    linked = tmp_path / "linked"
    _git("worktree", "add", "-b", "linked-side", str(linked), "main", cwd=work)
    (linked / "list.txt").write_text("one\nlinked\n", encoding="utf-8")
    _git("commit", "-am", "linked adds a line", cwd=linked)
    merged = _git("merge", "side", cwd=linked, check=False)
    assert merged.returncode != 0, "the setup must leave a real conflict in the linked copy"
    assert (linked / ".git").is_file(), "this must be a linked work copy, whose .git is a file"

    ran = _run_wrapper(linked)

    assert ran.returncode != 0
    assert "unfinished merge" in (ran.stdout + ran.stderr).lower()
    assert not _remote_has(bare, "refs/heads/side-landed")
    verdict = (tmp_path / "home" / "push_verdict.txt").read_text(encoding="utf-8")
    assert "REFUSED" in verdict and "PUSHED+VERIFIED" not in verdict
