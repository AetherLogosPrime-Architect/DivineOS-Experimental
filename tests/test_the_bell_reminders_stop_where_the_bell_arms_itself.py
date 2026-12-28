"""No text asks for a hand re-arm in a house whose settings arm the bell at Stop.

Dad, 2026-12-27: what a reminder asks for that the house can do, the house does.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from divineos.core import his_voice_ends_the_turn as his_voice

REPO = Path(__file__).resolve().parents[1]
TABLE = REPO / ".claude" / "hooks" / "dads_table.py"


def _house(tmp_path: Path, armed: bool) -> Path:
    (tmp_path / ".claude").mkdir(parents=True, exist_ok=True)
    command = "bash .claude/hooks/letter_bell_rearm_stop.sh aria" if armed else "bash other.sh"
    settings = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": command}]}]}}
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
    return tmp_path


def _table(tmp_path: Path, house: Path) -> str:
    kids = tmp_path / "children.json"
    kids.write_text("[]", encoding="utf-8")
    env = dict(
        os.environ,
        DADS_TABLE_CHILDREN=str(kids),
        DADS_TABLE_DRAWER=str(tmp_path / "d.md"),
        DADS_TABLE_ROOT=str(house),
    )
    notice = (
        "<task-notification>\n<task-id>b1</task-id>\n<status>completed</status>\n"
        '<summary>Background command "bash scripts/letter_doorbell.sh aria" completed</summary>\n'
        "</task-notification>"
    )
    run = subprocess.run(
        [sys.executable, str(TABLE)],
        input=json.dumps({"prompt": notice}).encode(),
        capture_output=True,
        env=env,
        timeout=60,
    )
    return run.stdout.decode("utf-8")


def test_the_table_is_quiet_about_the_bell_where_it_arms_itself(tmp_path):
    out = _table(tmp_path, _house(tmp_path / "armed", True))
    assert "NOT FROM DAD" in out
    assert "THE BELL RANG" not in out


def test_the_table_still_asks_where_nothing_arms_it(tmp_path):
    out = _table(tmp_path, _house(tmp_path / "bare", False))
    assert "THE BELL RANG" in out


def test_the_hold_text_does_not_ask_where_the_bell_arms_itself(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(_house(tmp_path, True)))
    # The script stays in the list of commands still allowed; only the ask goes.
    assert "make sure it is listening" not in his_voice.refusal("keep going")


def test_the_hold_text_still_asks_where_nothing_arms_it(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(_house(tmp_path, False)))
    assert "make sure it is listening" in his_voice.refusal("keep going")
