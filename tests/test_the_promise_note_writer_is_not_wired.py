"""The promise note-writer and the surface that shows its notes are not wired (2026-12-27).

Dad, 2026-11-18, set the promise idea aside until there is a better design. The detector
module and its tests stay.
"""

import json
from pathlib import Path

CLAUDE = Path(__file__).resolve().parents[1] / ".claude"


def _commands() -> list[str]:
    settings = json.loads((CLAUDE / "settings.json").read_text(encoding="utf-8"))["hooks"]
    out = [h.get("command", "") for es in settings.values() for e in es for h in e.get("hooks", [])]
    children = json.loads(
        (CLAUDE / "hooks" / "dads_table_children.json").read_text(encoding="utf-8")
    )
    out.append(json.dumps(children))
    assert len(out) > 10, "read almost nothing: the reader is blind, not the wiring clean"
    return out


def test_neither_half_of_the_promise_notes_is_wired():
    for name in ("promise-reach-detector.sh", "promise-anchor-surface.sh"):
        assert not [c for c in _commands() if name in c], name
