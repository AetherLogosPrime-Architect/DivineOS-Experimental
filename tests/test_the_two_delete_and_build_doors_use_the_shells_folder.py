"""The two real doors hand the shell's folder to the judge.

Aletheia, 2026-12-24: take ``cwd`` out of the delete surface, or out of the
build gate's call, and every other test still passed. Those two doors are where
the hole was.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from divineos.core.hook_surfaces import deletion_discipline_surface

REPO = Path(__file__).resolve().parents[1]
HOOK = REPO / ".claude" / "hooks" / "check-council-required.sh"


def test_the_delete_door_frees_what_is_missing_where_the_shell_stands(tmp_path: Path) -> None:
    payload = {"tool_name": "Bash", "tool_input": {"command": "rm -rf already_gone_folder"}}
    held = deletion_discipline_surface(dict(payload))
    assert held.refused, "without the folder this is not proven missing"
    assert not deletion_discipline_surface({**payload, "cwd": str(tmp_path)}).refused


def _run_the_build_gate(stands_in: Path, payload: dict) -> int:
    """The hook's real program, extracted and fed the way the harness feeds it."""
    text = HOOK.read_text(encoding="utf-8")
    opener = 'echo "$INPUT" | "$PYTHON_BIN" -c "\n'
    start = text.index(opener) + len(opener)
    program = text[start : text.index('\n"\n', start)]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src")
    return subprocess.run(
        [sys.executable, "-c", program],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=stands_in,
        env=env,
    ).returncode


def test_the_build_gate_judges_a_redirect_from_the_shells_folder() -> None:
    # Outside any repository: pytest's own temporary folder sits inside this one.
    outside = Path(tempfile.mkdtemp())
    deep = outside / "a" / "b"
    deep.mkdir(parents=True)
    command = "echo x > ../../.claude/hooks/check-council-required.sh"
    payload = {"tool_name": "Bash", "tool_input": {"command": command}}
    in_the_house = {**payload, "cwd": str(REPO / "src" / "divineos")}
    assert _run_the_build_gate(outside, in_the_house) == 2
    assert _run_the_build_gate(outside, {**payload, "cwd": str(deep)}) == 0
