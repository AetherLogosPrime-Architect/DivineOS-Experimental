"""The PreToolUse doorbell is the one door for every tool, and each surface declares which tools are its
business, so widening the door changes nothing a surface was already doing.

Why this exists (Aether, 2026-11-28, found moving his-voice-ends-the-turn behind the doorbell): that gate
watches every tool (matcher "*"), and the doorbell watches only eight (Bash, PowerShell, Edit, Write,
NotebookEdit, Read, Glob, Grep). Moving the gate in would have silently stopped it guarding Agent, Task,
Monitor, WebFetch and every connector tool. The same gap holds for each gate that watches MultiEdit, Task or
Agent. A door that misses a tool cannot be the one door.

Widening the doorbell to "*" is only safe if no surface starts acting on tools it never did (the first
attempt showed require_briefing would have begun refusing connector tools). So the scope moves out of
settings.json, where it was a hidden second place that decided, and onto the surface: `register(...,
tools=...)`. The default for PreToolUse is the eight the doorbell always watched, so every existing
surface behaves exactly as before; a surface that wants more says so ("*" or a list).

Dad, 2026-11-28: "I want you and Aria to fix the hook issue today once and for all.. the seven doorbell
consolidation". Plan of record: docs/hook_consolidation_seven_doorbells_2026-08-06.md.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from divineos.core import hook_router

SETTINGS = Path(__file__).resolve().parents[1] / ".claude" / "settings.json"
OLD_EIGHT = {"Bash", "PowerShell", "Edit", "Write", "NotebookEdit", "Read", "Glob", "Grep"}
STRANGERS = (
    "WebFetch",
    "WebSearch",
    "Monitor",
    "TaskStop",
    "ToolSearch",
    "Agent",
    "mcp__server__tool",
)


@pytest.fixture(autouse=True)
def _clean_registry():
    saved = {e: list(s) for e, s in hook_router._REGISTRY.items()}
    saved_scope = dict(hook_router._SCOPE)
    hook_router.clear()
    hook_router._SCOPE.clear()
    yield
    for event, surfaces in saved.items():
        hook_router._REGISTRY[event] = surfaces
    hook_router._SCOPE.clear()
    hook_router._SCOPE.update(saved_scope)


def _spy(calls, name):
    def surface(payload):
        calls.append((name, payload["tool_name"]))
        return None

    return surface


def _dispatch(tool):
    return hook_router.dispatch("PreToolUse", {"tool_name": tool, "tool_input": {}})


def test_the_default_scope_is_the_eight_tools_the_doorbell_always_watched():
    assert hook_router.DEFAULT_PRETOOL_TOOLS == frozenset(OLD_EIGHT)
    hook_router.register("PreToolUse", "a_surface", lambda p: None)
    assert hook_router.scope_of("PreToolUse", "a_surface") == frozenset(OLD_EIGHT)


def test_a_default_surface_runs_on_its_tools_and_skips_the_rest():
    calls: list = []
    hook_router.register("PreToolUse", "plain", _spy(calls, "plain"))
    for tool in sorted(OLD_EIGHT):
        _dispatch(tool)
    assert len(calls) == len(OLD_EIGHT)
    calls.clear()
    for tool in STRANGERS:
        _dispatch(tool)
    assert calls == []


def test_a_surface_that_asks_for_every_tool_gets_every_tool():
    calls: list = []
    hook_router.register("PreToolUse", "wide", _spy(calls, "wide"), tools="*")
    for tool in STRANGERS:
        _dispatch(tool)
    assert [t for _, t in calls] == list(STRANGERS)


def test_a_surface_that_names_its_tools_gets_only_those():
    calls: list = []
    hook_router.register("PreToolUse", "agents", _spy(calls, "agents"), tools=("Agent", "Task"))
    for tool in ("Agent", "Task", "Bash", "WebFetch"):
        _dispatch(tool)
    assert [t for _, t in calls] == ["Agent", "Task"]


def test_a_refusal_from_a_skipped_surface_cannot_happen():
    def refuses(payload):
        return hook_router.SurfaceOutcome(name="strict", refused=True, reason="no", state="spoke")

    hook_router.register("PreToolUse", "strict", refuses)
    assert _dispatch("WebFetch").refusals == []
    assert len(_dispatch("Bash").refusals) == 1


def test_scope_belongs_to_pretooluse_only_and_other_events_are_untouched():
    calls: list = []
    hook_router.register("PostToolUse", "after", _spy(calls, "after"))
    hook_router.dispatch("PostToolUse", {"tool_name": "WebFetch", "tool_input": {}})
    assert calls == [("after", "WebFetch")]


def test_a_scope_that_is_not_a_set_of_tool_names_is_refused_at_registration():
    for bad in ("Bash", [], ("",), 5):
        with pytest.raises(ValueError):
            hook_router.register("PreToolUse", "bad", lambda p: None, tools=bad)


def _doorbell_group():
    groups = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    found = [
        g
        for g in groups
        if any("doorbell-pre-tool-use.sh" in h.get("command", "") for h in g.get("hooks", []))
    ]
    assert len(found) == 1, f"expected exactly one doorbell group, found {len(found)}"
    return found[0]


def test_the_doorbell_watches_every_tool():
    assert _doorbell_group()["matcher"] == "*"


@pytest.mark.parametrize("tool_name", STRANGERS)
def test_every_real_surface_stays_off_a_tool_it_never_acted_on(tool_name, tmp_path, monkeypatch):
    """With the doorbell widened, the surfaces that exist today must still ignore tools outside the
    eight, except the ones that declare they want more."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    from divineos.core import hook_surfaces

    hook_surfaces.install()
    declared_wide = {
        name
        for name in hook_router.registered("PreToolUse")
        if hook_router.scope_of("PreToolUse", name) != frozenset(OLD_EIGHT)
    }
    result = hook_router.dispatch(
        "PreToolUse",
        {
            "tool_name": tool_name,
            "tool_input": {},
            "session_id": "doorbell-coverage-test",
            "transcript_path": str(tmp_path / "no_transcript.jsonl"),
        },
    )
    acted = {o.name for o in result.refusals} - declared_wide
    assert not acted, f"surfaces acted on {tool_name} without declaring it: {sorted(acted)}"
