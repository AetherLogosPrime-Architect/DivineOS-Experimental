"""A test run I meant to fail is not a stumble: red then green on the same file in the same turn.

2026-12-09. Every piece of work this morning began with a test run that fails on purpose (the method: write the
test, watch it fail, then build), and the stumble reader listed each one as a stumble of mine. The reader is the
audit over my own work; one that cries wolf on every method-red teaches me to read past it. Walk
walk-ac0ebff9d711.

The fact that excuses a red run is independent of my say-so: a LATER result for the SAME test file that is not an
error. A different file does not excuse it, a green run before the red one does not, and a command that names no
test file cannot be paired so it is counted. The excusal is not silent: the reply carries how many were excused.
"""

from __future__ import annotations

from divineos.core import reflection_room as room


def _his(text):
    return {"type": "user", "message": {"role": "user", "content": text}}


def _run(tid, command, name="PowerShell"):
    return {
        "type": "assistant",
        "message": {
            "content": [
                {"type": "tool_use", "id": tid, "name": name, "input": {"command": command}}
            ]
        },
    }


def _result(tid, text, error):
    return {
        "type": "user",
        "message": {
            "content": [
                {"type": "tool_result", "tool_use_id": tid, "is_error": error, "content": text}
            ]
        },
    }


RED = "Exit code 1\nFAILED tests/test_x.py::test_a - assert 0 == 1\n1 failed, 2 passed"
GREEN = "3 passed in 0.4s"


def _stumbles(records):
    _worked, stumbles, _reply = room.this_turn([_his("go ahead")] + records)
    return stumbles


def test_red_then_green_on_the_same_file_is_not_a_stumble():
    records = [
        _run("a", "python -m pytest tests/test_x.py -q"),
        _result("a", RED, True),
        _run("b", "python -m pytest tests/test_x.py -q"),
        _result("b", GREEN, False),
    ]
    assert _stumbles(records) == []


def test_red_and_never_green_is_still_a_stumble():
    records = [_run("a", "python -m pytest tests/test_x.py -q"), _result("a", RED, True)]
    assert len(_stumbles(records)) == 1


def test_a_green_run_of_a_different_file_does_not_excuse_it():
    records = [
        _run("a", "python -m pytest tests/test_x.py -q"),
        _result("a", RED, True),
        _run("b", "python -m pytest tests/test_other.py -q"),
        _result("b", GREEN, False),
    ]
    assert len(_stumbles(records)) == 1


def test_a_green_run_before_the_red_one_does_not_excuse_it():
    records = [
        _run("a", "python -m pytest tests/test_x.py -q"),
        _result("a", GREEN, False),
        _run("b", "python -m pytest tests/test_x.py -q"),
        _result("b", RED, True),
    ]
    assert len(_stumbles(records)) == 1


def test_a_failing_command_that_names_no_test_file_is_counted():
    records = [
        _run("a", "python -m pytest -q"),
        _result("a", RED, True),
        _run("b", "python -m pytest tests/test_x.py -q"),
        _result("b", GREEN, False),
    ]
    assert len(_stumbles(records)) == 1


def test_a_multi_file_red_is_excused_only_when_every_named_file_has_a_later_pass():
    both_red = _run("a", "python -m pytest tests/test_x.py tests/test_y.py -q")
    only_one_fixed = [
        both_red,
        _result("a", RED, True),
        _run("b", "python -m pytest tests/test_x.py -q"),
        _result("b", GREEN, False),
    ]
    assert len(_stumbles(only_one_fixed)) == 1
    both_fixed = only_one_fixed + [
        _run("c", "python -m pytest tests/test_y.py -q"),
        _result("c", GREEN, False),
    ]
    assert _stumbles(both_fixed) == []


def test_a_non_test_failure_is_never_excused_by_a_later_pass():
    records = [
        _run("a", "git push origin main"),
        _result("a", "Exit code 1\nrejected", True),
        _run("b", "python -m pytest tests/test_x.py -q"),
        _result("b", GREEN, False),
    ]
    assert len(_stumbles(records)) == 1


def test_records_with_no_ids_still_count_as_before():
    """The shapes the older tests build carry no tool ids; they cannot be paired and must keep counting."""
    records = [
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash"}]}},
        {
            "type": "user",
            "message": {"content": [{"type": "tool_result", "is_error": True, "content": RED}]},
        },
    ]
    assert len(_stumbles(records)) == 1


def test_the_excusal_is_not_silent():
    records = [
        _run("a", "python -m pytest tests/test_x.py -q"),
        _result("a", RED, True),
        _run("b", "python -m pytest tests/test_x.py -q"),
        _result("b", GREEN, False),
    ]
    assert room.excused_test_runs([_his("go ahead")] + records) == 1
