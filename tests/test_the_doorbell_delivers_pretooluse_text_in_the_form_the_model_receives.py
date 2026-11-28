"""Text a PreToolUse surface speaks must reach the model, so the doorbell speaks it the documented way.

Measured 2026-11-28 in my own session transcript (522 MB), by record kind: the commit-time WWND prime, which
rides the router as a surface returning `output`, was recorded 1,062 times as a hook that SUCCEEDED and 0 times as
`hook_additional_context`; the state-block gate, which prints `hookSpecificOutput.additionalContext` JSON, was
recorded 239 times as both. The prime ran every time and never arrived.

The hooks reference documents `hookSpecificOutput.additionalContext` as the PreToolUse route to context, states
that plain stdout reaches the model on UserPromptSubmit and SessionStart, and says nothing for PreToolUse either
way. The measurement says plain stdout does not arrive there. So the doorbell wraps a PreToolUse surface's text in
that JSON, and leaves the events where plain stdout is documented to arrive exactly as they were.

Registered is not live, and live is not arriving (test_the_context_hook_must_actually_emit.py).
"""

from __future__ import annotations

import json

import pytest

from divineos.core import hook_router

PAYLOAD = {"tool_name": "Bash", "tool_input": {"command": "echo hi"}}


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


def _speaker(name, text):
    def surface(payload):
        return hook_router.SurfaceOutcome(name=name, output=text, state="spoke")

    return surface


def _refuser(name, reason, json_deny=False):
    def surface(payload):
        return hook_router.SurfaceOutcome(
            name=name, refused=True, reason=reason, state="spoke", json_deny=json_deny
        )

    return surface


def test_pretooluse_text_is_delivered_as_additional_context_json(capsys):
    hook_router.register("PreToolUse", "prime", _speaker("prime", "REMEMBER THE FENCE"))
    code = hook_router.main("PreToolUse", PAYLOAD)
    out = capsys.readouterr().out
    assert code == 0
    shape = json.loads(out)["hookSpecificOutput"]
    assert shape["hookEventName"] == "PreToolUse"
    assert "REMEMBER THE FENCE" in shape["additionalContext"]
    assert "permissionDecision" not in shape


def test_posttooluse_text_is_delivered_as_additional_context_json_too(capsys):
    """Measured 2026-11-28: the refusal-stretch page a PostToolUse surface speaks (meant for me) was recorded
    as a hook that succeeded 9,730 times and handed to the model 0 times when it went out as plain stdout.
    The hooks reference documents the nested additionalContext form for PostToolUse as well."""
    hook_router.register("PostToolUse", "page", _speaker("page", "A PAGE FOR ME"))
    code = hook_router.main("PostToolUse", PAYLOAD)
    shape = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert code == 0
    assert shape["hookEventName"] == "PostToolUse"
    assert "A PAGE FOR ME" in shape["additionalContext"]


def test_a_pretooluse_surface_with_nothing_to_say_prints_nothing(capsys):
    hook_router.register("PreToolUse", "quiet", lambda p: None)
    assert hook_router.main("PreToolUse", PAYLOAD) == 0
    assert capsys.readouterr().out == ""


def test_user_prompt_submit_keeps_its_plain_stdout_because_that_is_where_it_is_documented(capsys):
    hook_router.register("UserPromptSubmit", "prime", _speaker("prime", "PLAIN TEXT"))
    hook_router.main("UserPromptSubmit", {})
    assert capsys.readouterr().out.strip() == "PLAIN TEXT"


def test_session_start_keeps_its_plain_stdout(capsys):
    hook_router.register("SessionStart", "prime", _speaker("prime", "PLAIN TEXT"))
    hook_router.main("SessionStart", {})
    assert capsys.readouterr().out.strip() == "PLAIN TEXT"


def test_a_json_refusal_carries_the_spoken_text_in_the_same_json_and_loses_neither(capsys):
    hook_router.register("PreToolUse", "prime", _speaker("prime", "ALSO REMEMBER THIS"))
    hook_router.register("PreToolUse", "deny", _refuser("deny", "NOT THIS ONE", json_deny=True))
    hook_router.main("PreToolUse", PAYLOAD)
    shape = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert shape["permissionDecision"] == "deny"
    assert "NOT THIS ONE" in shape["permissionDecisionReason"]
    assert "ALSO REMEMBER THIS" in shape["additionalContext"]


def test_an_exit_two_refusal_still_blocks_and_its_reason_is_on_stderr(capsys):
    hook_router.register("PreToolUse", "prime", _speaker("prime", "SPOKEN"))
    hook_router.register("PreToolUse", "deny", _refuser("deny", "BLOCKED FOR THIS"))
    code = hook_router.main("PreToolUse", PAYLOAD)
    captured = capsys.readouterr()
    assert code == 2
    assert "BLOCKED FOR THIS" in captured.err


def test_text_that_would_be_withheld_over_the_budget_is_still_named_not_lost(capsys):
    big = "x" * (hook_router.DELIVERY_BUDGET + 500)
    hook_router.register("PreToolUse", "huge", _speaker("huge", big))
    hook_router.main("PreToolUse", PAYLOAD)
    captured = capsys.readouterr()
    assert "huge" in captured.err and "withheld" in captured.err
