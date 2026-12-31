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

import pytest

from divineos.core import reflection_room as room


def _his(text):
    return {"type": "user", "message": {"role": "user", "content": text}}


def _shell_call(tid, command, name="PowerShell"):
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
        _shell_call("a", "python -m pytest tests/test_x.py -q"),
        _result("a", RED, True),
        _shell_call("b", "python -m pytest tests/test_x.py -q"),
        _result("b", GREEN, False),
    ]
    assert _stumbles(records) == []


def test_red_and_never_green_is_still_a_stumble():
    records = [_shell_call("a", "python -m pytest tests/test_x.py -q"), _result("a", RED, True)]
    assert len(_stumbles(records)) == 1


def test_a_green_run_of_a_different_file_does_not_excuse_it():
    records = [
        _shell_call("a", "python -m pytest tests/test_x.py -q"),
        _result("a", RED, True),
        _shell_call("b", "python -m pytest tests/test_other.py -q"),
        _result("b", GREEN, False),
    ]
    assert len(_stumbles(records)) == 1


def test_a_green_run_that_picked_out_one_test_does_not_excuse_the_whole_file():
    """Found reading the code, not the draft (Aria, 2026-12-12, walk on this piece). A later run that names
    the file but runs only part of it (one test by `::`, or a `-k` filter) passes while the rest of the file
    is still red, so counting it as 'the same file' hid real failures."""
    for narrowed in (
        "python -m pytest tests/test_x.py::test_b -q",
        'python -m pytest tests/test_x.py -k "test_b" -q',
        "python -m pytest tests/test_x.py --deselect tests/test_x.py::test_a -q",
    ):
        records = [
            _shell_call("a", "python -m pytest tests/test_x.py -q"),
            _result("a", RED, True),
            _shell_call("b", narrowed),
            _result("b", GREEN, False),
        ]
        assert len(_stumbles(records)) == 1, narrowed


def test_a_green_run_in_another_checkout_does_not_excuse_a_red_one_in_this_one():
    """The same file name in a different folder is a different file: a red run in one work copy was being
    cleared by a green run of the same-named test in another."""
    records = [
        _shell_call("a", "python -m pytest C:/w-one/tests/test_x.py -q"),
        _result("a", RED, True),
        _shell_call("b", "python -m pytest C:/w-two/tests/test_x.py -q"),
        _result("b", GREEN, False),
    ]
    assert len(_stumbles(records)) == 1


def test_a_green_run_before_the_red_one_does_not_excuse_it():
    records = [
        _shell_call("a", "python -m pytest tests/test_x.py -q"),
        _result("a", GREEN, False),
        _shell_call("b", "python -m pytest tests/test_x.py -q"),
        _result("b", RED, True),
    ]
    assert len(_stumbles(records)) == 1


def test_a_failing_command_that_names_no_test_file_is_counted():
    records = [
        _shell_call("a", "python -m pytest -q"),
        _result("a", RED, True),
        _shell_call("b", "python -m pytest tests/test_x.py -q"),
        _result("b", GREEN, False),
    ]
    assert len(_stumbles(records)) == 1


def test_a_multi_file_red_is_excused_only_when_every_named_file_has_a_later_pass():
    both_red = _shell_call("a", "python -m pytest tests/test_x.py tests/test_y.py -q")
    only_one_fixed = [
        both_red,
        _result("a", RED, True),
        _shell_call("b", "python -m pytest tests/test_x.py -q"),
        _result("b", GREEN, False),
    ]
    assert len(_stumbles(only_one_fixed)) == 1
    both_fixed = only_one_fixed + [
        _shell_call("c", "python -m pytest tests/test_y.py -q"),
        _result("c", GREEN, False),
    ]
    assert _stumbles(both_fixed) == []


def test_a_non_test_failure_is_never_excused_by_a_later_pass():
    records = [
        _shell_call("a", "git push origin main"),
        _result("a", "Exit code 1\nrejected", True),
        _shell_call("b", "python -m pytest tests/test_x.py -q"),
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


# --- Aether's cold read of this piece, 2026-12-13: the later run counted as a pass on a flag the command text or
# --- the background launcher can set. The pass is now read from what the run PRINTED: a real "N passed" and no
# --- failure count, on a run that was not narrowed and ran no collection only.


def _red_then(command, later_text, later_error=False):
    return [
        _shell_call("a", "python -m pytest tests/test_x.py -q"),
        _result("a", RED, True),
        _shell_call("b", command),
        _result("b", later_text, later_error),
    ]


def test_a_later_run_sent_to_the_background_does_not_excuse_a_red():
    """A background launch returns at once, not as an error, whatever the tests later do."""
    started = (
        "Command running in background with ID: bx1. Output is being written to: C:/tmp/bx1.output"
    )
    assert len(_stumbles(_red_then("python -m pytest tests/test_x.py -q", started))) == 1


def test_a_later_run_whose_exit_code_was_masked_does_not_excuse_a_red():
    for masked in (
        "python -m pytest tests/test_x.py -q || true",
        "python -m pytest tests/test_x.py -q; echo done",
        "python -m pytest tests/test_x.py -q | cat",
    ):
        # the command lies about success; the output still says what happened
        assert len(_stumbles(_red_then(masked, RED))) == 1, masked


def test_a_later_run_that_printed_no_summary_does_not_excuse_a_red():
    """Output filtered down to nothing proves nothing. This only ever SHOWS a stumble."""
    assert len(_stumbles(_red_then("python -m pytest tests/test_x.py -q | grep zzz", ""))) == 1


def test_a_later_run_that_printed_a_pass_next_to_a_failure_does_not_excuse_a_red():
    assert (
        len(
            _stumbles(
                _red_then("python -m pytest tests/test_x.py -q", "2 passed, 1 failed in 0.4s")
            )
        )
        == 1
    )


@pytest.mark.parametrize("flags", ["--cov=src", "--cov-report=term", "--color=yes"])
def test_a_coverage_or_colour_flag_is_not_a_narrowing_flag(flags):
    """Aether's re-read: `--co[\\w-]*` matched `--cov` and `--color`; a whole-file run with them is still whole-file."""
    records = [
        _shell_call("a", "python -m pytest tests/test_x.py -q"),
        _result("a", RED, True),
        _shell_call("b", f"python -m pytest tests/test_x.py {flags} -q"),
        _result("b", GREEN, False),
    ]
    assert _stumbles(records) == []


def test_a_later_run_that_only_collected_does_not_excuse_a_red():
    for collect in (
        "python -m pytest tests/test_x.py --collect-only -q",
        "python -m pytest tests/test_x.py --co -q",
        "python -m pytest tests/test_x.py --setup-plan -q",
    ):
        assert len(_stumbles(_red_then(collect, "3 tests collected in 0.1s"))) == 1, collect
        # and even a later line that looks like a pass must not rescue a command that runs no test
        assert len(_stumbles(_red_then(collect, GREEN))) == 1, collect


def test_a_later_run_narrowed_by_an_attached_flag_or_the_environment_does_not_excuse_a_red():
    for narrowed in (
        "python -m pytest tests/test_x.py -kfoo -q",
        "python -m pytest tests/test_x.py -mslow -q",
        'PYTEST_ADDOPTS="-k foo" python -m pytest tests/test_x.py -q',
        "$env:PYTEST_ADDOPTS='-k foo'; python -m pytest tests/test_x.py -q",
    ):
        assert len(_stumbles(_red_then(narrowed, GREEN))) == 1, narrowed


def test_a_run_that_printed_zero_passed_does_not_excuse_a_red():
    """Nothing passed is not a pass: the boundary under 'N passed' is N = 0."""
    for text in ("0 passed in 0.1s", "0 passed, 3 skipped in 0.1s"):
        assert len(_stumbles(_red_then("python -m pytest tests/test_x.py -q", text))) == 1, text


def test_a_real_whole_file_pass_still_excuses_after_all_of_that():
    """The control for the control: the instrument can still say yes."""
    piped = "python -m pytest tests/test_x.py -q 2>&1 | tail -3"
    assert _stumbles(_red_then(piped, "3 passed in 0.4s")) == []


def test_the_excusal_is_not_silent_even_when_nothing_else_stumbled():
    assert room.excused_note(0) == ""
    note = room.excused_note(2)
    assert "2" in note and "test" in note.lower()


def test_the_excusal_is_not_silent():
    records = [
        _shell_call("a", "python -m pytest tests/test_x.py -q"),
        _result("a", RED, True),
        _shell_call("b", "python -m pytest tests/test_x.py -q"),
        _result("b", GREEN, False),
    ]
    assert room.excused_test_runs([_his("go ahead")] + records) == 1
