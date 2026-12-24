"""The wrapper verifies the remote it pushed to, not always origin.

2026-12-05: a push to the Vault landed (read back with git ls-remote vault) and the wrapper
called it PUSH_FAILED_silently, because its after-push check asked `origin` for the ref. The
verdict is the one thing the wrapper exists to get right, and a false failure is read as noise
and ignored (Aria found the same species as the second push url hole: it reads the wrong remote).

Real repositories, real pushes, the real script. The control rebuilds the wrapper with the old
hardcoded `origin` and asserts it reports the failure, so the passing case proves more than
self-agreement; if the control cannot be built the test fails rather than skips.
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


def _git(*args: str, cwd: Path) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, timeout=120)


def _bare(path: Path) -> Path:
    subprocess.run(
        ["git", "init", "--bare", "--initial-branch=main", str(path)],
        check=True,
        capture_output=True,
        timeout=120,
    )
    return path


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    """A local repo with TWO bare remotes: origin (the house) and vault (the other repo)."""
    local = tmp_path / "local"
    subprocess.run(
        ["git", "init", "--initial-branch=main", str(local)],
        check=True,
        capture_output=True,
        timeout=120,
    )
    _git("config", "user.email", "test@test", cwd=local)
    _git("config", "user.name", "test", cwd=local)
    (local / "README.md").write_text("hello\n", encoding="utf-8")
    _git("add", "README.md", cwd=local)
    _git("commit", "-m", "initial", cwd=local)
    _git("remote", "add", "origin", str(_bare(tmp_path / "origin.git")), cwd=local)
    _git("remote", "add", "vault", str(_bare(tmp_path / "vault.git")), cwd=local)
    return local


def _run(repo: Path, args: list[str], script_text: str | None = None):
    assert BASH is not None
    script = WRAPPER
    if script_text is not None:
        script = repo.parent / "old_wrapper.sh"
        script.write_text(script_text, encoding="utf-8", newline="\n")
    env = dict(os.environ)
    env["DIVINEOS_HOME"] = str(repo.parent / "home")
    env["DIVINEOS_SKIP_TESTS"] = "1"
    return subprocess.run(
        [BASH, str(script), *args],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(repo),
        timeout=300,
    )


def _old_wrapper_text() -> str:
    """The wrapper as it was: the after-push check asks origin whatever remote was pushed to."""
    text = WRAPPER.read_text(encoding="utf-8")
    marker = 'git ls-remote "$PUSH_REMOTE" "refs/heads/$TARGET_BRANCH"'
    assert text.count(marker) == 1, (
        "could not rebuild the old wrapper: the remote lookup did not match. The control "
        "cannot be built, so these tests prove nothing about the defect."
    )
    return text.replace(marker, 'git ls-remote origin "refs/heads/$TARGET_BRANCH"')


def test_a_push_to_another_remote_is_verified_on_that_remote(repo: Path):
    result = _run(repo, ["vault", "main"])
    assert "PUSHED+VERIFIED" in result.stdout, result.stdout + result.stderr
    assert result.returncode == 0


def test_the_old_wrapper_calls_the_same_landed_push_a_failure(repo: Path):
    """The control: same push, origin hardcoded."""
    result = _run(repo, ["vault", "main"], _old_wrapper_text())
    assert "new branch" in result.stdout + result.stderr, "the push did not actually land"
    assert "PUSH_FAILED_silently" in result.stdout, result.stdout + result.stderr
    assert result.returncode == 22


def test_a_push_to_origin_is_unchanged(repo: Path):
    result = _run(repo, ["origin", "main"])
    assert "PUSHED+VERIFIED" in result.stdout, result.stdout + result.stderr
    assert result.returncode == 0


def test_flags_and_upstream_are_not_mistaken_for_the_remote(repo: Path):
    result = _run(repo, ["-u", "vault", "main"])
    assert "PUSHED+VERIFIED" in result.stdout, result.stdout + result.stderr
    assert result.returncode == 0
