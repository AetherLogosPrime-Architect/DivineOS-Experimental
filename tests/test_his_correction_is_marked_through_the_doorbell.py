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
    assert "MAY be a correction" in done.stdout and CORRECTION in done.stdout


def _gate_says(tmp_path: Path, monkeypatch, *sources: str) -> str:
    """What the whole tool gate answers with those markers set, correction text or none."""
    from divineos.core import briefing_id, correction_marker, hud_handoff, session_briefing_gate
    from divineos.hooks import pre_tool_use_gate

    # The briefing walls stand in front of this gate; without these both tests
    # would be answered by them and the first would pass while proving nothing.
    monkeypatch.setattr(hud_handoff, "was_briefing_loaded", lambda: True)
    monkeypatch.setattr(session_briefing_gate, "briefing_loaded_this_session", lambda: True)
    monkeypatch.setattr(briefing_id, "is_fresh", lambda *a, **k: True)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("DIVINEOS_HOME", str(tmp_path / ".divineos"))
    for source in sources:
        correction_marker.set_marker(CORRECTION, source=source)
    return json.dumps(pre_tool_use_gate._check_gates())


def test_a_mark_from_his_message_alone_denies_nothing(tmp_path: Path, monkeypatch) -> None:
    said = _gate_says(tmp_path, monkeypatch, "his-message")
    assert "correction detected" not in said and "briefing" not in said.lower()
    assert not list(tmp_path.rglob("compass_required*.json"))


def test_a_gate_firing_on_top_of_his_mark_still_denies(tmp_path: Path, monkeypatch) -> None:
    said = _gate_says(tmp_path, monkeypatch, "his-message", "stop-gate")
    assert "correction detected" in said


def test_his_mark_landing_on_a_live_block_does_not_release_it(tmp_path: Path, monkeypatch) -> None:
    said = _gate_says(tmp_path, monkeypatch, "stop-gate", "his-message", "his-message")
    assert "correction detected" in said


def test_no_surface_calls_a_stdin_reader_with_nothing() -> None:
    surfaces = (REPO / "src/divineos/core/hook_surfaces.py").read_text(encoding="utf-8")
    assert not re.findall(r"\bhook_main\(\s*\)", surfaces)
