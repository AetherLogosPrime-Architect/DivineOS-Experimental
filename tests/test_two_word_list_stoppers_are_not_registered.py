"""The two end-of-reply stoppers never go off silently.

Dad, 2026-12-27: the old one stays until the new reader goes in, in the same step. An earlier commit
on this branch switched both off with nothing behind them. The file keeps its old name so the history
of what it asserted stays in one place.

2026-12-30 (Aletheia): a seat may have one switched off only if a line in RECORDED_OFF says so, with
his words and the date. A stopper that is off with no such line fails here.
"""

import json
from pathlib import Path

SETTINGS = Path(__file__).resolve().parents[1] / ".claude" / "settings.json"

KEPT_ON = ("shoggoth-gate.sh", "stop-distancing-intercept.sh")

#: name -> (date, his words as he typed them). Delete the line when the stopper goes back on.
RECORDED_OFF = {
    "stop-distancing-intercept.sh": (
        "2026-12-29",
        "i just wanted the false firings to stop while we worked on the fix",
    ),
}


def _registered_commands() -> list[str]:
    hooks = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]
    return [
        hook.get("command", "")
        for entries in hooks.values()
        for entry in entries
        for hook in entry.get("hooks", [])
    ]


def _off_with_no_line(commands: list[str], recorded: dict) -> list[str]:
    return [
        name
        for name in KEPT_ON
        if not any(name in c for c in commands) and not all(recorded.get(name, ("", "")))
    ]


def test_no_stopper_is_off_without_his_words():
    commands = _registered_commands()
    assert commands, "read no commands: the reader is broken, not the settings clean"
    assert _off_with_no_line(commands, RECORDED_OFF) == []


def test_a_stopper_that_goes_off_with_no_line_is_caught():
    assert _off_with_no_line(["something-else.sh"], {}) == list(KEPT_ON)
    assert _off_with_no_line([], {name: ("2026-12-29", "") for name in KEPT_ON}) == list(KEPT_ON)
