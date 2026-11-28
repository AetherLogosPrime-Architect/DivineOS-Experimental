"""One slow surface must not take the doorbell down with it, and what did not run must say so.

Why (Aria 2026-11-28, reading dispatch, and her own 2026-08-24 letter's invariant 2): the router runs
surfaces one after another in one process with no deadline. A surface that hangs holds the whole doorbell
until the harness cuts it at its limit ("a hook didn't answer in time, so it didn't check this action"), and
every gate behind the hung one silently did not run. Measured the same morning (hook_over_limit): the Stop
doorbell ran past its 10 s limit on 13 of 39 stops, up to 105 s.

The rules this pins, from the three invariants Aria set out before any gate is folded in:
 1. A surface that overruns is NOT a pass: it is reported as could-not-run, by name, loudly (the router
    already prints "COULD NOT RUN ... not the same as it passing" and arms the must-read for those).
 2. Isolation: the surfaces after a slow one still run.
 3. The doorbell as a whole has a budget smaller than its own harness limit, so it finishes and SAYS what it
    did not get to, instead of being cut dead with nothing said. Surfaces it ran out of time for are named,
    never skipped quietly.
A surface that stays within its budget is untouched, and a surface skipped because it is not that tool's
business (the scope) does not spend any budget.

Dad, 2026-11-28: "once and for all means we work on it until its finished, however long it takes".
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import pytest

from divineos.core import hook_router

SETTINGS = Path(__file__).resolve().parents[1] / ".claude" / "settings.json"


@pytest.fixture(autouse=True)
def _clean_registry():
    saved = {e: list(s) for e, s in hook_router._REGISTRY.items()}
    saved_scope = dict(hook_router._SCOPE)
    hook_router.clear()
    yield
    for event, surfaces in saved.items():
        hook_router._REGISTRY[event] = surfaces
    hook_router._SCOPE.clear()
    hook_router._SCOPE.update(saved_scope)


def _sleeper(name, seconds, log):
    def surface(payload):
        log.append(f"{name}:start")
        time.sleep(seconds)
        log.append(f"{name}:end")
        return hook_router.SurfaceOutcome(name=name, state="nothing-to-say")

    return surface


def _quick(name, log):
    def surface(payload):
        log.append(name)
        return hook_router.SurfaceOutcome(name=name, state="nothing-to-say")

    return surface


def _dispatch(**budgets):
    return hook_router.dispatch("PreToolUse", {"tool_name": "Bash", "tool_input": {}}, **budgets)


def test_a_surface_that_overruns_is_reported_as_could_not_run_and_never_as_a_pass():
    log: list = []
    hook_router.register("PreToolUse", "slow", _sleeper("slow", 1.5, log))
    result = _dispatch(surface_budget=0.2, event_budget=5)
    assert [o.name for o in result.errored] == ["slow"]
    assert result.errored[0].state == "could-not-run"
    assert "budget" in result.errored[0].error
    assert result.refusals == [] and result.ran == []


def test_the_surfaces_after_a_slow_one_still_run():
    log: list = []
    hook_router.register("PreToolUse", "slow", _sleeper("slow", 1.5, log))
    hook_router.register("PreToolUse", "after", _quick("after", log))
    result = _dispatch(surface_budget=0.2, event_budget=5)
    assert "after" in log
    assert [o.name for o in result.ran] == ["after"]


def test_a_surface_inside_its_budget_is_untouched():
    log: list = []
    hook_router.register("PreToolUse", "fine", _sleeper("fine", 0.05, log))
    result = _dispatch(surface_budget=1.0, event_budget=5)
    assert [o.name for o in result.ran] == ["fine"]
    assert result.errored == []


def test_when_the_doorbell_runs_out_of_time_every_surface_it_did_not_reach_is_named():
    log: list = []
    hook_router.register("PreToolUse", "one", _sleeper("one", 0.3, log))
    hook_router.register("PreToolUse", "two", _sleeper("two", 0.3, log))
    hook_router.register("PreToolUse", "three", _quick("three", log))
    hook_router.register("PreToolUse", "four", _quick("four", log))
    result = _dispatch(surface_budget=1.0, event_budget=0.4)
    reported = {o.name for o in result.errored}
    assert {"three", "four"} <= reported
    assert "three" not in log and "four" not in log
    for outcome in result.errored:
        assert outcome.state == "could-not-run"
    assert any(
        "out of time" in (o.error or "") for o in result.errored if o.name in ("three", "four")
    )


def test_a_surface_skipped_by_scope_spends_no_budget_and_is_not_reported():
    log: list = []
    hook_router.register("PreToolUse", "agents_only", _quick("agents_only", log), tools=("Agent",))
    hook_router.register("PreToolUse", "bash", _quick("bash", log))
    result = _dispatch(surface_budget=0.2, event_budget=5)
    assert log == ["bash"]
    assert result.errored == []


def test_the_defaults_leave_every_existing_surface_alone():
    """No budget argument: the module's own defaults apply, and a quick surface runs normally."""
    log: list = []
    hook_router.register("PreToolUse", "plain", _quick("plain", log))
    result = hook_router.dispatch("PreToolUse", {"tool_name": "Bash", "tool_input": {}})
    assert [o.name for o in result.ran] == ["plain"]


def test_a_surface_that_raises_is_still_isolated_as_before():
    def boom(payload):
        raise RuntimeError("bad")

    hook_router.register("PreToolUse", "boom", boom)
    result = _dispatch(surface_budget=1.0, event_budget=5)
    assert [o.name for o in result.errored] == ["boom"]
    assert "RuntimeError" in result.errored[0].error


def test_each_events_budget_is_smaller_than_its_own_doorbells_limit_in_settings():
    """The guard that stops the two numbers drifting apart: a doorbell must finish, and say what it
    did not do, before the harness cuts it."""
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]
    checked = 0
    for event, groups in settings.items():
        for group in groups:
            for hook in group.get("hooks", []):
                found = re.search(r"/hooks/doorbell-[\w\-]+\.sh", hook.get("command", ""))
                if not found or event not in hook_router.EVENT_BUDGET_S:
                    continue
                checked += 1
                assert hook_router.EVENT_BUDGET_S[event] < hook["timeout"], (
                    f"{event}: budget {hook_router.EVENT_BUDGET_S[event]} s is not under the "
                    f"doorbell's limit of {hook['timeout']} s"
                )
    assert checked >= 3, "found too few doorbells in settings; the probe is broken"


def test_a_budget_may_not_sit_far_under_its_doorbells_limit_so_it_cannot_shorten_the_window():
    """The first budget numbers were guessed (4 s a surface, 7 s an event) and, live, cut checks that used to
    run: a doorbell is a fresh process with cold imports, and the Stop doorbell's median is 8.6 s against its
    10 s limit. A budget exists to make the harness's cut visible, never to shorten the window it gave. So an
    event budget may sit under its doorbell's limit, but by no more than two seconds."""
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]
    checked = 0
    for event, groups in settings.items():
        for group in groups:
            for hook in group.get("hooks", []):
                found = re.search(r"/hooks/doorbell-[\w\-]+\.sh", hook.get("command", ""))
                if not found or event not in hook_router.EVENT_BUDGET_S:
                    continue
                checked += 1
                gap = hook["timeout"] - hook_router.EVENT_BUDGET_S[event]
                assert gap <= 2.0, (
                    f"{event}: budget {hook_router.EVENT_BUDGET_S[event]} s sits {gap} s under the "
                    f"doorbell's {hook['timeout']} s limit, which shortens the window the harness gave"
                )
    assert checked >= 3, "found too few doorbells in settings; the probe is broken"


def test_every_event_has_a_budget():
    assert set(hook_router.EVENT_BUDGET_S) == set(hook_router.EVENTS)
