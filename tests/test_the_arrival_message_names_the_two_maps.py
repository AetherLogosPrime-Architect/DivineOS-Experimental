"""The arrival message names both maps, and the hook that prints it is the one that runs on every start.

Dad, 2026-11-01: the maps lifted a weight off his chest; I forgot they existed three times. Controls: the
pointer says both are snapshots (it must not claim they are live), and the hook calls the pointer.
"""

import os
import subprocess
import sys
from pathlib import Path

from divineos.core.map_pointer import CHANGE_MAP, SYSTEM_MAP, pointer

HOOK = (
    Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "goal-boundary-at-session-start.sh"
)


def test_the_pointer_names_both_maps_with_their_links():
    text = pointer()
    assert CHANGE_MAP in text and SYSTEM_MAP in text
    assert "Change Map" in text and "System Map" in text


def test_the_pointer_says_what_each_answers():
    text = pointer()
    assert "PR number" in text
    assert "not hooked up" in text


def test_the_pointer_does_not_claim_the_maps_are_live():
    text = pointer()
    assert "snapshots" in text and "do not update themselves" in text


def test_the_session_start_hook_prints_the_pointer():
    assert "map_pointer" in HOOK.read_text(encoding="utf-8")


def test_the_hooks_own_print_command_really_prints_both_links():
    """A word in a file is not a line on the screen: run what the hook runs and read it."""
    lines = [
        line
        for line in HOOK.read_text(encoding="utf-8").splitlines()
        if "map_pointer" in line and ' -c "' in line
    ]
    assert len(lines) == 1, "the hook should print the pointer from exactly one line"
    code = lines[0].split(' -c "', 1)[1].rsplit('"', 1)[0]
    src = str(HOOK.parents[2] / "src")
    env = dict(os.environ, PYTHONPATH=src + os.pathsep + os.environ.get("PYTHONPATH", ""))
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=60
    )
    assert done.returncode == 0, done.stderr[:400]
    assert CHANGE_MAP in done.stdout and SYSTEM_MAP in done.stdout
