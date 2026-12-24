"""His correction is marked when it comes in by the door he actually uses.

The doorbell script empties stdin before the router runs, and the correction
reader went on to read stdin itself: nothing arrived, nothing was marked, and
every test that called the reader directly stayed green (Aletheia, 2026-12-24).
So this one goes in through the script.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DOORBELL = ".claude/hooks/doorbell-user-prompt-submit.sh"
CORRECTION = "no, that is wrong, you did not fix it at all"


def _bash() -> str:
    if sys.platform == "win32":
        git = shutil.which("git")
        if git:
            beside = Path(git).resolve().parents[1] / "bin" / "bash.exe"
            if beside.is_file():
                return str(beside)
    return shutil.which("bash") or "bash"


def _transcript(tmp_path: Path) -> Path:
    path = tmp_path / "session.jsonl"
    records = [
        {"type": "user", "message": {"role": "user", "content": "please fix the gate"}},
        {
            "type": "assistant",
            "message": {
                "role": "assistant",
                "content": [
                    {"type": "tool_use", "id": "t1", "name": "Edit", "input": {}},
                    {"type": "text", "text": "Done, I fixed it."},
                ],
            },
        },
    ]
    path.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
    return path


def test_a_correction_through_the_doorbell_sets_the_marker(tmp_path: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()
    env = {
        **os.environ,
        "HOME": str(home),
        "USERPROFILE": str(home),
        "DIVINEOS_HOME": str(home / ".divineos"),
        "PYTHONPATH": str(REPO / "src"),
    }
    payload = {"prompt": CORRECTION, "transcript_path": str(_transcript(tmp_path))}
    done = subprocess.run(
        [_bash(), DOORBELL],
        input=json.dumps(payload),
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
    )
    marked = list(home.rglob("correction_unlogged.json"))
    assert marked, f"no marker; the door said:\n{done.stderr[-2000:]}"


def test_no_surface_calls_a_stdin_reader_with_nothing() -> None:
    surfaces = (REPO / "src/divineos/core/hook_surfaces.py").read_text(encoding="utf-8")
    assert not re.findall(r"\bhook_main\(\s*\)", surfaces)
