"""The router prints the pre-tool and post-tool lanes in the nested additionalContext form, the one that arrives.

2026-12-14. The router printed every lane as plain stdout. On the tool lanes plain stdout is recorded as a successful
hook and never shown to the model, while the nested JSON form arrives (Aether, measured 2026-11-28: plain recorded
9,730 times and arrived 0; nested arrived 239 of 239). I saw the same on my seat: the arrival control's post-tool word
printed, was recorded, and never reached me. Walk walk-30521e3c1065, nine lenses.

NOT CLAIMED: that the harness shows this form on every seat (the arrival control after the change decides that for mine),
or anything about the start-of-turn lane (the table hook files it in the drawer on purpose, Dad 2026-09-26).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from divineos.core import hook_router as hr
from divineos.core.hook_router import SurfaceOutcome

SRC = str(Path(hr.__file__).resolve().parents[2])


@pytest.fixture(autouse=True)
def _clean(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVINEOS_CONTEXT_DEDUP_DIR", str(tmp_path / "dedup"))
    hr.clear()
    yield
    hr.clear()


def _say(name, text):
    return lambda payload: SurfaceOutcome(name=name, output=text)


def _run(event, capsys):
    hr.main(event, {})
    return capsys.readouterr()


@pytest.mark.parametrize("event", ["PostToolUse", "PreToolUse"])
def test_a_tool_lane_with_text_prints_one_nested_json_object(event, capsys):
    hr.register(event, "talker", _say("talker", "hello from a surface"))
    captured = _run(event, capsys)
    obj = json.loads(captured.out)
    assert obj["hookSpecificOutput"]["hookEventName"] == event
    assert obj["hookSpecificOutput"]["additionalContext"] == "hello from a surface"


@pytest.mark.parametrize("event", ["PostToolUse", "PreToolUse"])
def test_a_tool_lane_with_nothing_to_say_prints_nothing(event, capsys):
    hr.register(event, "quiet", _say("quiet", "   "))
    assert _run(event, capsys).out == ""


@pytest.mark.parametrize("event", ["UserPromptSubmit", "Stop", "SessionStart"])
def test_the_other_lanes_stay_plain_text(event, capsys):
    hr.register(event, "talker", _say("talker", "plain words"))
    out = _run(event, capsys).out
    assert "plain words" in out
    with pytest.raises(ValueError):
        json.loads(out)


def test_a_permission_deny_carries_the_spoken_text_in_the_same_json(capsys):
    hr.register("PreToolUse", "talker", _say("talker", "spoken beside the refusal"))
    hr.register(
        "PreToolUse",
        "gate",
        lambda p: SurfaceOutcome(name="gate", refused=True, reason="not yet", json_deny=True),
    )
    obj = json.loads(_run("PreToolUse", capsys).out)
    specific = obj["hookSpecificOutput"]
    assert specific["permissionDecision"] == "deny"
    assert specific["additionalContext"] == "spoken beside the refusal"


def test_an_exit_two_refusal_keeps_plain_stdout(capsys):
    hr.register("PreToolUse", "talker", _say("talker", "plain beside an exit-2 refusal"))
    hr.register(
        "PreToolUse", "gate", lambda p: SurfaceOutcome(name="gate", refused=True, reason="no")
    )
    out = _run("PreToolUse", capsys).out
    assert "plain beside an exit-2 refusal" in out
    with pytest.raises(ValueError):
        json.loads(out)


def test_the_cut_notice_travels_inside_the_same_envelope(capsys):
    hr.register("PostToolUse", "huge", _say("huge", "H" * (hr.DELIVERY_BUDGET + 1)))
    hr.register("PostToolUse", "small", _say("small", "still here"))
    obj = json.loads(_run("PostToolUse", capsys).out)
    text = obj["hookSpecificOutput"]["additionalContext"]
    assert "still here" in text and "withheld" in text and "huge" in text


def test_em_dashes_stay_as_they_are_and_the_wrapped_output_stays_under_the_cap(capsys):
    """Default JSON turns each em dash into six bytes; a lane packed to the cap would then leave it (Knuth)."""
    text = (
        "—" * 30 + "\n"
    ) * 100  # about 9,100 bytes raw; with the default escaping it would be about 18,000
    hr.register("PostToolUse", "dashy", _say("dashy", text))
    out = _run("PostToolUse", capsys).out
    assert "\\u2014" not in out, "em dashes must not be escaped to six bytes each"
    assert len(out.encode("utf-8")) <= hr.DELIVERY_BUDGET
    assert json.loads(out)["hookSpecificOutput"]["additionalContext"].count("—") == 3000


def test_text_that_only_the_escaping_pushes_over_the_cap_is_repacked_and_named(capsys):
    """Raw it fits the packing budget; every newline becomes two bytes once wrapped, and the wrapped size is the cap."""
    text = ("x" * 9 + "\n") * 935  # 9,350 bytes raw, about 10,285 wrapped
    hr.register("PostToolUse", "lines", _say("lines", text))
    out = _run("PostToolUse", capsys).out
    assert len(out.encode("utf-8")) <= hr.DELIVERY_BUDGET
    context = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    assert "withheld" in context and "lines" in context


def test_a_real_process_prints_exactly_one_json_value_on_stdout(tmp_path):
    """The process boundary: what the wrapper's python -c would print, parsed whole (Lamport, Breaker)."""
    code = (
        "import sys; sys.stdout.reconfigure(encoding='utf-8')\n"
        "from divineos.core import hook_router as hr\n"
        "from divineos.core.hook_router import SurfaceOutcome\n"
        "hr.clear()\n"
        "hr.register('PostToolUse', 'say', lambda p: SurfaceOutcome(name='say', output='— hello \"q\"'))\n"
        "sys.exit(hr.main('PostToolUse', {}))\n"
    )
    env = dict(os.environ, PYTHONPATH=SRC, DIVINEOS_CONTEXT_DEDUP_DIR=str(tmp_path / "d"))
    done = subprocess.run(
        [sys.executable, "-c", code], env=env, capture_output=True, timeout=60, check=False
    )
    obj = json.loads(done.stdout.decode("utf-8"))
    assert obj["hookSpecificOutput"]["additionalContext"] == '— hello "q"'


def test_a_character_outside_cp1252_survives_the_real_entry_point(tmp_path):
    """Escaping off puts raw UTF-8 on the wire; the launcher sets PYTHONIOENCODING=utf-8 and nothing else (Aether's attack,
    which failed through the doorbell and would not fail from a direct call with a different stdout)."""
    code = (
        "from divineos.core import hook_router as hr\n"
        "from divineos.core.hook_router import SurfaceOutcome\n"
        "hr.clear()\n"
        "hr.register('PostToolUse', 'say', lambda p: SurfaceOutcome(name='say', output='\\u2192 done \\u2713'))\n"
        "import sys; sys.exit(hr.main('PostToolUse', {}))\n"
    )
    env = dict(
        os.environ,
        PYTHONPATH=SRC,
        PYTHONIOENCODING="utf-8",
        DIVINEOS_CONTEXT_DEDUP_DIR=str(tmp_path / "d"),
    )
    done = subprocess.run(
        [sys.executable, "-c", code], env=env, capture_output=True, timeout=60, check=False
    )
    obj = json.loads(done.stdout.decode("utf-8"))
    assert obj["hookSpecificOutput"]["additionalContext"] == "\u2192 done \u2713"


def test_a_lane_with_room_is_not_cut_by_a_cautious_headroom(capsys):
    """9,700 plain bytes wrap to under the cap; a 600-byte headroom would have withheld them for nothing."""
    hr.register("PostToolUse", "wide", _say("wide", "x" * 9_700))
    context = json.loads(_run("PostToolUse", capsys).out)["hookSpecificOutput"]["additionalContext"]
    assert context == "x" * 9_700


def test_when_the_wire_cannot_be_brought_under_the_cap_it_says_so_on_stderr(capsys):
    """A deny reason is not packed text, so no repack can shrink it; the loop gives up and the line says it did."""
    hr.register(
        "PreToolUse",
        "gate",
        lambda p: SurfaceOutcome(name="gate", refused=True, reason="r" * 11_000, json_deny=True),
    )
    captured = _run("PreToolUse", capsys)
    assert json.loads(captured.out)["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert (
        "over the delivery budget" in captured.err and "could not be brought under" in captured.err
    )
