"""A letter that left with neither its place in the thread nor the notice is caught at Stop.

2026-10-19: the stamper and its own "could not be counted" notice lived in one hook, so when that hook did not run,
both were absent and the silence read as a clean result. The Stop hook asks the one question the stamper cannot ask
of itself.

2026-11-17: the logic moved into `divineos.core.letter_stamping` (`tests/test_letter_stamping_stop.py` carries the
ten original cases at module level). This file keeps the pin on the CALL: it runs the real shell against a throwaway
git project, from a folder that is not the project, with the real module reached through a junction to this
checkout's src, so a shell that does not reach the module, or swallows its answer, fails here.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests._bash_resolver import bash_executable

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".claude" / "hooks" / "stamp-bare-letters-stop.sh"
LIB = ROOT / ".claude" / "hooks" / "_lib.sh"
BASH = bash_executable()

OLD = "aether-to-aria-2026-09-03-an-old-bare-letter.md"
NEW = "aether-to-aria-2026-10-19-a-new-bare-letter.md"


def _git(project: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=project,
        check=True,
        capture_output=True,
    )


def _link_src(project: Path) -> None:
    """The shell resolves its python from the project it runs in, which accepts the importable divineos only when
    that project's own src is the one imported; point it at this checkout's src."""
    link = project / "src"
    if os.name == "nt":
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(ROOT / "src")],
            check=True,
            capture_output=True,
        )
    else:
        link.symlink_to(ROOT / "src", target_is_directory=True)


def _unlink_src(project: Path) -> None:
    link = project / "src"
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "rmdir", str(link)], capture_output=True)
    elif link.is_symlink():
        link.unlink()


@pytest.fixture
def project(tmp_path):
    project = tmp_path / "project"
    letters = project / "family" / "letters"
    hooks = project / ".claude" / "hooks"
    letters.mkdir(parents=True)
    hooks.mkdir(parents=True)
    shutil.copy(LIB, hooks / "_lib.sh")
    (hooks / "stamp-bare-letters-stop.sh").write_bytes(SCRIPT.read_bytes())
    (letters / OLD).write_text("# an old letter, bare, already committed\n", encoding="utf-8")
    _git(project, "init", "-q")
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "-m", "history")
    _link_src(project)
    yield project
    _unlink_src(project)


def _run(tmp_path: Path, project: Path, with_shared: bool = True):
    home = tmp_path / "home"
    (home / ".divineos").mkdir(parents=True, exist_ok=True)
    if with_shared:
        (home / ".divineos-shared" / "letters").mkdir(parents=True, exist_ok=True)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    env["CLAUDE_PROJECT_DIR"] = project.as_posix()
    env["HOME"] = home.as_posix()
    env["USERPROFILE"] = str(
        home
    )  # so "~/.divineos" in the seat table resolves here and the seat is told
    env["DIVINEOS_HOME"] = str(home / ".divineos")
    return subprocess.run(
        [BASH, str(project / ".claude" / "hooks" / "stamp-bare-letters-stop.sh")],
        cwd=elsewhere,
        env=env,
        input="{}",
        capture_output=True,
        text=True,
        timeout=60,
    )


def _text(project: Path, name: str) -> str:
    return (project / "family" / "letters" / name).read_text(encoding="utf-8")


def test_the_backstop_is_registered_as_a_stop_hook():
    import json

    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    stop = settings["hooks"]["Stop"]
    commands = [h["command"] for group in stop for h in group["hooks"]]
    assert any("stamp-bare-letters-stop.sh" in c for c in commands)


def test_a_new_bare_letter_is_stamped_and_named_through_the_real_module(tmp_path, project):
    (project / "family" / "letters" / NEW).write_text("# new\n\nBody.\n", encoding="utf-8")
    out = _run(tmp_path, project)
    assert out.returncode == 0, out.stderr
    assert "the thread so far" in _text(project, NEW)
    assert NEW in out.stdout


def test_a_clean_turn_prints_nothing(tmp_path, project):
    out = _run(tmp_path, project)
    assert out.returncode == 0 and out.stdout == "" and out.stderr == ""


def test_old_committed_history_is_never_reached_back_into(tmp_path, project):
    before = _text(project, OLD)
    _run(tmp_path, project)
    assert _text(project, OLD) == before


def test_a_letter_that_cannot_travel_blocks_the_stop_and_is_named_with_its_reason(
    tmp_path, project
):
    """No shared folder: the module cannot mirror, so the letter is named with the reason and the Stop is held.
    The old shell passed this silently."""
    (project / "family" / "letters" / NEW).write_text("# new\n", encoding="utf-8")
    out = _run(tmp_path, project, with_shared=False)
    assert out.returncode == 2, (out.returncode, out.stdout, out.stderr)
    assert (
        NEW in out.stderr and "COULD NOT STAMP" in out.stderr and "no_shared_folder" in out.stderr
    )


def test_a_shell_that_cannot_find_python_says_so_not_swallowed(tmp_path, project):
    (project / ".claude" / "hooks" / "_lib.sh").unlink()
    (project / "family" / "letters" / NEW).write_text("# new\n", encoding="utf-8")
    out = _run(tmp_path, project)
    assert out.returncode == 0
    assert "NOT CHECKING" in out.stderr
