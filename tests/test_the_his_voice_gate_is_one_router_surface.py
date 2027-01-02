"""The he-spoke-into-my-turn gate runs inside the PreToolUse doorbell, not as its own shell hook.

his-voice-ends-the-turn.sh started a shell and then Python on every tool call, and was the fourth-largest
PreToolUse hook by time in the timing log (about 1,826 s over 1,033 runs, median 1.4 s, p95 4.2 s), while
refusing on a small minority of calls. Behind the router it is one process, with the SAME decision and the
SAME words.

This pins: the surface refuses exactly when the old hook exited 2 and carries the old refusal text and the
old remedy lines; allows where it allowed; says so, not silently, when it could not look; is registered in
the router; and is no longer a shell hook. The behaviour tests of the module
itself live in test_his_voice_ends_the_turn.py and are unchanged.

Dad, 2026-11-28: "I want you and Aria to fix the hook issue today once and for all.. the seven doorbell
consolidation". Plan of record: docs/hook_consolidation_seven_doorbells_2026-08-06.md.
"""

from __future__ import annotations

import json
from pathlib import Path

from divineos.core import his_voice_ends_the_turn as hv

REPO = Path(__file__).resolve().parents[1]
ARCHIVED = REPO / "archive" / "superseded" / ".claude" / "hooks" / "his-voice-ends-the-turn.sh"
SETTINGS = REPO / ".claude" / "settings.json"

HIS_WORDS = "wait, one more thing before you go on, i love you"


def _record(kind, uuid, at, **extra):
    base = {"uuid": uuid, "timestamp": at, "isSidechain": False}
    base.update(extra)
    return {"type": kind, **base}


def _transcript(tmp_path, spoke):
    records = [
        _record(
            "user",
            "t1",
            "2026-11-28T15:00:00.000Z",
            origin={"kind": "human"},
            promptId="p-t1",
            message={"role": "user", "content": "go on and build it"},
        ),
        _record(
            "assistant",
            "a1",
            "2026-11-28T15:00:05.000Z",
            message={"role": "assistant", "content": [{"type": "tool_use", "name": "Bash"}]},
        ),
    ]
    if spoke:
        records.append(
            _record(
                "attachment",
                "q1",
                "2026-11-28T15:00:10.000Z",
                attachment={
                    "type": "queued_command",
                    "prompt": HIS_WORDS,
                    "commandMode": "prompt",
                    "origin": {"kind": "human"},
                },
            )
        )
    path = tmp_path / "transcript.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    return str(path)


def _payload(path, command="echo hi", **extra):
    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "transcript_path": path,
    }
    payload.update(extra)
    return payload


def _surface(payload):
    from divineos.core.hook_surfaces import his_voice_ends_the_turn_surface

    return his_voice_ends_the_turn_surface(payload)


def test_the_surface_refuses_when_he_spoke_into_the_turn_and_carries_the_old_words(tmp_path):
    outcome = _surface(_payload(_transcript(tmp_path, spoke=True)))
    assert outcome.refused is True
    assert outcome.state == "spoke"
    assert hv.refusal(HIS_WORDS).strip()[:40] in outcome.reason
    assert "Remedy: answer him in a reply with no tool call and end the turn." in outcome.reason
    assert "scripts/letter_doorbell.sh" in outcome.reason


def test_the_surface_lets_the_call_through_when_he_did_not_speak(tmp_path):
    outcome = _surface(_payload(_transcript(tmp_path, spoke=False)))
    assert outcome.refused is False
    assert outcome.state == "nothing-to-say"


def test_a_helper_i_started_is_never_refused(tmp_path):
    outcome = _surface(_payload(_transcript(tmp_path, spoke=True), agent_id="sub-1"))
    assert outcome.refused is False
    assert outcome.state == "nothing-to-say"


def test_a_missing_transcript_path_says_it_could_not_look_and_does_not_refuse():
    outcome = _surface(_payload(None))
    assert outcome.refused is False
    assert outcome.state == "could-not-run"
    assert "could not look whether he spoke" in (outcome.error or "")


def test_an_unreadable_transcript_says_it_could_not_look_and_does_not_refuse(tmp_path):
    outcome = _surface(_payload(str(tmp_path / "no_such_file.jsonl")))
    assert outcome.refused is False
    assert outcome.state == "could-not-run"
    assert "could not look whether he spoke" in (outcome.error or "")


def test_the_surface_is_registered_in_the_router():
    from divineos.core import hook_router, hook_surfaces
    from divineos.core.hook_router import registered

    hook_surfaces.install()
    assert "his_voice_ends_the_turn" in registered("PreToolUse")
    # The shell hook watched every tool, so the surface must too: None means every tool.
    assert hook_router.scope_of("PreToolUse", "his_voice_ends_the_turn") is None


def test_it_is_no_longer_a_shell_hook_and_the_old_file_is_archived():
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    commands = [
        hook["command"]
        for groups in settings["hooks"].values()
        for group in groups
        for hook in group["hooks"]
    ]
    assert not any("his-voice-ends-the-turn.sh" in c for c in commands)
    assert ARCHIVED.exists()
    assert not (REPO / ".claude" / "hooks" / "his-voice-ends-the-turn.sh").exists()
