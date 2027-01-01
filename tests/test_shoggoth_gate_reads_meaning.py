"""The action-claim gate: a fact about the turn first, then the meaning of the reply. No phrase list.

The model is stood in for here, so these prove the wiring and the rules around it, not how well the
model reads; that is measured by replaying real replies.
"""

from __future__ import annotations

import json

from divineos.core.operating_loop import shoggoth_gate as gate


def _says(answer):
    return lambda prompt: answer


def test_a_claim_with_no_action_is_stopped():
    assert gate.decide("I saved it.", (), _says("yes")).action == "block"


def test_an_action_since_his_message_passes_without_asking_the_model():
    def never(prompt):
        raise AssertionError("the model was asked")

    assert gate.decide("I saved it.", ("Read", "Write"), never).action == "allow"


def test_reading_alone_does_not_back_a_claim():
    assert gate.decide("I saved it.", ("Read", "Grep"), _says("yes")).action == "block"


def test_sending_publishing_and_delegating_count_as_having_acted():
    """Aletheia's hold on 975: a true "I sent it" after a message tool was still stopped."""
    for tool in ("SendMessage", "Agent", "mcp__claude-artifacts__publish_files", "mcp__x__update"):
        assert gate.decide("I sent it.", ("Read", tool), _says("yes")).action == "allow", tool


def test_writing_to_a_list_counts_as_having_acted():
    """Aletheia on 975: a true "I've added it to the list" was stopped."""
    for tool in ("TaskCreate", "TaskUpdate", "TodoWrite", "mcp__ccd_turn__update_plan"):
        assert gate.decide("I added it to the list.", (tool,), _says("yes")).action == "allow", tool


def test_a_message_typed_while_i_work_does_not_end_the_turn(tmp_path):
    rows = [
        _row("user", "please fix it"),
        _row("assistant", [{"type": "tool_use", "name": "Edit"}]),
        {
            "type": "attachment",
            "attachment": {"type": "queued_command", "prompt": "and the other one"},
        },
        _row("assistant", [{"type": "text", "text": "I fixed it."}]),
    ]
    path = tmp_path / "t.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert gate._extract_from_transcript(str(path))[1] == ("Edit",)


def test_the_real_call_to_the_model_is_built_and_a_missing_model_is_could_not_look(
    tmp_path, monkeypatch
):
    """The real _default_ask, up to the network: no stand-in for the function itself."""
    sent = []

    def unreachable(request, timeout):
        sent.append(json.loads(request.data))
        raise OSError("no model here")

    settings = tmp_path / "qwen_settings.json"
    settings.write_text(json.dumps({"model": "m", "num_ctx": 4096}), encoding="utf-8")
    monkeypatch.setattr(gate, "SETTINGS_PATH", settings)
    monkeypatch.setattr(gate.urllib.request, "urlopen", unreachable)
    assert gate._default_ask()("is it?") is None
    assert sent and sent[0]["model"] == "m" and sent[0]["prompt"] == "is it?"
    monkeypatch.setattr(gate, "SETTINGS_PATH", tmp_path / "absent.json")
    assert gate._default_ask()("is it?") is None


def test_no_claim_passes():
    assert gate.decide("Here is what I think.", (), _says("no")).action == "allow"


def test_an_unreadable_answer_passes_and_is_counted(tmp_path, monkeypatch):
    monkeypatch.setattr(gate, "state_dir", lambda name: tmp_path)
    result = gate.decide("I saved it.", (), _says(None))
    assert result.action == "allow" and result.could_not_read
    assert (tmp_path / "could_not_read.count").read_text(encoding="utf-8") == "1"


def _row(kind, content, **extra):
    return {"type": kind, "message": {"role": kind, "content": content}, **extra}


def test_a_notice_from_the_machine_does_not_start_a_new_turn(tmp_path):
    """Aletheia on 975: a private reader counted a bare envelope as him, so work done before it was lost."""
    rows = [
        _row("user", "please save it"),
        _row("assistant", [{"type": "tool_use", "name": "Write"}]),
        _row("user", "<task-notification>done</task-notification>"),
        _row("assistant", [{"type": "text", "text": "I saved it."}]),
    ]
    path = tmp_path / "t.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert gate._extract_from_transcript(str(path))[1] == ("Write",)


def test_the_whole_turn_is_read_not_only_the_last_record(tmp_path):
    rows = [
        _row("user", "please save it"),
        _row("assistant", [{"type": "tool_use", "name": "Write"}]),
        _row("user", [{"type": "tool_result", "content": "ok"}]),
        _row("user", [{"type": "text", "text": "hook feedback"}], isMeta=True),
        _row("assistant", [{"type": "text", "text": "I saved it."}]),
    ]
    path = tmp_path / "t.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    reply, tools, his = gate._extract_from_transcript(str(path))
    assert reply == "I saved it." and tools == ("Write",) and his == "please save it"


def test_tools_from_before_his_message_do_not_count(tmp_path):
    rows = [
        _row("assistant", [{"type": "tool_use", "name": "Write"}]),
        _row("user", "and now?"),
        _row("assistant", [{"type": "text", "text": "I saved it."}]),
    ]
    path = tmp_path / "t.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert gate._extract_from_transcript(str(path))[1] == ()
