"""The two end-of-reply stoppers stay registered until their replacements are in place.

Dad, 2026-12-27: the old one stays until the new reader goes in, in the same step. An earlier commit
on this branch switched both off with nothing behind them. The file keeps its old name so the history
of what it asserted stays in one place.
"""

import json
from pathlib import Path

SETTINGS = Path(__file__).resolve().parents[1] / ".claude" / "settings.json"

KEPT_ON = ("shoggoth-gate.sh", "stop-distancing-intercept.sh")


def _registered_commands() -> list[str]:
    hooks = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]
    return [
        hook.get("command", "")
        for entries in hooks.values()
        for entry in entries
        for hook in entry.get("hooks", [])
    ]


def test_both_stoppers_are_still_registered():
    commands = _registered_commands()
    assert commands, "read no commands: the reader is broken, not the settings clean"
    missing = [name for name in KEPT_ON if not any(name in c for c in commands)]
    assert missing == []
