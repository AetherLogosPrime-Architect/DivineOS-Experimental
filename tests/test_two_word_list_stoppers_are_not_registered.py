"""Two end-of-reply gates that decided by word lists are not registered.

Dad, 2026-12-17: no keyword enforcement whatsoever; ones still bugging us may be
disabled until they are fixed. The detectors and their modules stay on disk.
"""

import json
from pathlib import Path

SETTINGS = Path(__file__).resolve().parents[1] / ".claude" / "settings.json"

SWITCHED_OFF = ("shoggoth-gate.sh", "stop-distancing-intercept.sh")


def _registered_commands() -> list[str]:
    hooks = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]
    return [
        hook.get("command", "")
        for entries in hooks.values()
        for entry in entries
        for hook in entry.get("hooks", [])
    ]


def test_neither_word_list_stopper_is_registered():
    commands = _registered_commands()
    assert commands, "read no commands: the reader is broken, not the settings clean"
    still_on = [name for name in SWITCHED_OFF if any(name in c for c in commands)]
    assert still_on == []
