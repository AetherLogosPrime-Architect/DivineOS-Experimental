"""The briefing's family queue and the emergency lane's actor follow the seat that is acting.

Aletheia's #877 hold (2026-12-21): the default I added to ``format_for_briefing`` fixed the function and not its
one caller, which still passed the typed name "aether", so the briefing showed Aether's queue on Aria's seat.
The scan test pins typed names in default positions and cannot see one passed as an argument; these run the
real paths from each seat's home.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from divineos.core import family_queue_surface as surface
from divineos.core.sibling_corrections import SIBLING_HOMES

_SRC = Path(__file__).resolve().parents[1] / "src" / "divineos"


def _home_is(monkeypatch, seat: str) -> None:
    target = Path(SIBLING_HOMES[seat]).expanduser()
    monkeypatch.setattr("divineos.core.paths.divineos_home", lambda: target)


@pytest.mark.parametrize("seat", sorted(SIBLING_HOMES))
def test_the_briefing_reads_the_queue_of_the_seat_it_runs_on(monkeypatch, seat):
    asked: list[str] = []

    def _for_recipient(recipient, include_held=False):
        asked.append(recipient)
        return [
            {
                "id": 1,
                "timestamp": 0.0,
                "content": f"for {recipient}",
                "sender": "x",
                "status": "unseen",
            }
        ]

    monkeypatch.setattr(surface.queue, "for_recipient", _for_recipient)
    _home_is(monkeypatch, seat)
    shown = surface.format_for_briefing(None)
    assert asked == [seat]
    assert f"for {seat}" in shown


def test_the_briefings_real_call_passes_no_typed_seat_name():
    """The caller, not just the function: the one briefing call must not hand the surface a literal name."""
    tree = ast.parse((_SRC / "cli" / "knowledge_commands.py").read_text(encoding="utf-8"))
    calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "_fmt_family_queue"
    ]
    assert calls, "the briefing no longer calls the family-queue surface under this name"
    for call in calls:
        literals = [a.value for a in call.args if isinstance(a, ast.Constant)]
        literals += [k.value.value for k in call.keywords if isinstance(k.value, ast.Constant)]
        assert literals == [], f"a seat name is typed into the briefing call: {literals}"


@pytest.mark.parametrize("seat", sorted(SIBLING_HOMES))
def test_the_emergency_lanes_actor_is_the_acting_seat_unless_one_is_named(monkeypatch, seat):
    from divineos.core import emergency_completion as ec

    _home_is(monkeypatch, seat)
    assert ec._actor(None) == seat
    assert ec._actor("someone-named") == "someone-named"
