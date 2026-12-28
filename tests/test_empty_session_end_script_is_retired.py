"""The end-of-reply script that only ran ``exit 0`` is no longer started.

It lost its job when extraction moved off the Stop event, and stayed registered
so that settings.json would "still wire to something". Every reply then paid to
start a shell that did nothing (hook cleanup, 2026-12-27).
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _registered_commands() -> list[str]:
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    return [
        hook.get("command", "")
        for groups in settings.get("hooks", {}).values()
        for group in groups
        for hook in group.get("hooks", [])
    ]


def test_the_empty_script_is_not_registered():
    commands = _registered_commands()
    assert commands, "read no registrations at all, so this would prove nothing"
    assert not [c for c in commands if "log-session-end" in c]
