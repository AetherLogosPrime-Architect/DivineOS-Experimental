"""Before a tool call, the gates whose silence cannot be undone run first, and a gate that cannot check refuses.

Aletheia, 2026-12-08, holding #905: folded into one nine-second doorbell, the merge, freshness and create gates
sat at the back of the PreToolUse line, so a busy machine dropped them first, and a dropped gate let the call
through. For most checks a miss costs a missed catch. For these three it costs main: a merge that went through
unchecked cannot be taken back, and "I could not check this merge, run it again" costs one retry.

THE CONTROL (the same layout without the guarded name proves the budget is really tight): a slow ordinary gate
registered the same way is only reported could-not-run, never refused.
"""

from __future__ import annotations

import time

import pytest

from divineos.core import hook_router as router
from divineos.core.hook_router import SurfaceOutcome

MERGE_GATES = ("pr_merge_gate", "pr_merge_freshness", "pr_create_gate")
_PAYLOAD = {"tool_name": "Bash", "tool_input": {"command": "echo hello"}}


@pytest.fixture(autouse=True)
def _empty_pretool_registry():
    router.clear("PreToolUse")
    yield
    router.clear("PreToolUse")


def _quiet(name: str):
    def surface(payload: dict) -> SurfaceOutcome:
        return SurfaceOutcome(name=name, state="nothing-to-say")

    return surface


def _slow(name: str, seconds: float):
    def surface(payload: dict) -> SurfaceOutcome:
        time.sleep(seconds)
        return SurfaceOutcome(name=name, state="nothing-to-say")

    return surface


def _breaks(name: str):
    def surface(payload: dict) -> SurfaceOutcome:
        raise RuntimeError("the gate itself broke")

    return surface


def test_after_a_real_install_the_gates_that_cannot_be_undone_are_first():
    from divineos.core import hook_surfaces

    hook_surfaces.install()
    order = router.registered("PreToolUse")
    assert order[:4] == ["his_voice_ends_the_turn", *MERGE_GATES], order


def test_every_name_on_the_deny_list_is_a_gate_that_really_exists_after_install():
    """The list names gates by string. A gate renamed later would leave its name here guarding nothing, and the
    protection would vanish without a sound; this fails the day that happens (found in the walk, Schneier)."""
    from divineos.core import hook_surfaces

    hook_surfaces.install()
    registered = set(router.registered("PreToolUse"))
    missing = router.DENY_IF_NOT_REACHED["PreToolUse"] - registered
    assert not missing, f"named on the deny list but not registered: {sorted(missing)}"
    first = set(router.RUN_FIRST["PreToolUse"])
    assert first <= registered, (
        f"named in run-first but not registered: {sorted(first - registered)}"
    )


def test_the_list_of_gates_that_deny_when_not_reached_is_short_and_named():
    assert router.DENY_IF_NOT_REACHED["PreToolUse"] == frozenset(MERGE_GATES)


def test_a_merge_gate_that_runs_past_its_budget_refuses_the_call_with_a_reason():
    router.register("PreToolUse", "pr_merge_gate", _slow("pr_merge_gate", 0.5))
    result = router.dispatch("PreToolUse", _PAYLOAD, surface_budget=0.05, event_budget=2.0)
    refused = {o.name: o for o in result.refusals}
    assert "pr_merge_gate" in refused
    assert "could not check this call" in refused["pr_merge_gate"].reason
    assert "Run the same command again" in refused["pr_merge_gate"].reason
    assert not result.errored


def test_the_control_an_ordinary_slow_gate_is_reported_and_never_refused():
    router.register("PreToolUse", "some_ordinary_gate", _slow("some_ordinary_gate", 0.5))
    result = router.dispatch("PreToolUse", _PAYLOAD, surface_budget=0.05, event_budget=2.0)
    assert [o.name for o in result.errored] == ["some_ordinary_gate"]
    assert result.refusals == []


def test_a_merge_gate_that_breaks_refuses_where_an_ordinary_gate_only_reports():
    router.register("PreToolUse", "pr_merge_freshness", _breaks("pr_merge_freshness"))
    router.register("PreToolUse", "some_ordinary_gate", _breaks("some_ordinary_gate"))
    result = router.dispatch("PreToolUse", _PAYLOAD, surface_budget=1.0, event_budget=2.0)
    assert [o.name for o in result.refusals] == ["pr_merge_freshness"]
    assert [o.name for o in result.errored] == ["some_ordinary_gate"]


def test_a_merge_gate_the_doorbell_ran_out_of_time_for_refuses():
    # The first check (his-voice, first by RUN_FIRST) eats the whole event budget; the merge gate behind it is
    # then never reached, and because it guards something irreversible that is a refusal, not a pass.
    router.register(
        "PreToolUse", "his_voice_ends_the_turn", _slow("his_voice_ends_the_turn", 0.6), tools="*"
    )
    router.register("PreToolUse", "pr_merge_gate", _quiet("pr_merge_gate"))
    result = router.dispatch("PreToolUse", _PAYLOAD, surface_budget=0.5, event_budget=0.2)
    assert [o.name for o in result.refusals] == ["pr_merge_gate"]
    assert "his_voice_ends_the_turn" in {o.name for o in result.errored}


def test_a_slow_early_check_cannot_starve_the_merge_gate():
    for n in range(5):
        router.register("PreToolUse", f"slow_{n}", _slow(f"slow_{n}", 0.3))
    router.register("PreToolUse", "pr_merge_gate", _quiet("pr_merge_gate"))
    assert router.registered("PreToolUse")[0] == "pr_merge_gate"
    result = router.dispatch("PreToolUse", _PAYLOAD, surface_budget=0.1, event_budget=0.35)
    assert "pr_merge_gate" in {o.name for o in result.ran}
    assert "pr_merge_gate" not in {o.name for o in result.refusals}


def test_a_refusal_from_not_reached_travels_the_same_road_as_any_other_refusal(monkeypatch, capsys):
    """Aria's point on #905: a deny has to reach the model the way a refusal does, or it is silent in a new way.

    Run through the real entry point: the call is held (exit code 2) and the reason is what the harness is handed."""
    monkeypatch.setitem(router.SURFACE_BUDGET_S, "PreToolUse", 0.05)
    router.register("PreToolUse", "pr_merge_gate", _slow("pr_merge_gate", 0.5))
    code = router.main("PreToolUse", _PAYLOAD)
    seen = capsys.readouterr()
    assert code == 2
    assert "pr_merge_gate" in seen.err + seen.out
    assert "Run the same command again" in seen.err + seen.out
