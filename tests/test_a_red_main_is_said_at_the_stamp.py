"""The stamp says when the main house is failing its own checks, and says when it could not look."""

from __future__ import annotations

import inspect
import json
import subprocess

from divineos.cli import stamp_ready_command
from divineos.core import main_state


def _runner(rows=None, fail=False):
    def run(*_args, **_kwargs):
        if fail:
            raise FileNotFoundError("gh")
        return subprocess.CompletedProcess([], 0, stdout=json.dumps(rows or []), stderr="")

    return run


def _row(conclusion, title="a merge", status="completed"):
    return {"status": status, "conclusion": conclusion, "displayTitle": title}


def test_a_failed_latest_run_is_said_with_its_title():
    said = main_state.red_line(_runner([_row("failure", "The night letter")]))
    assert "MAIN IS RED" in said and "The night letter" in said


def test_a_passing_latest_run_says_nothing():
    assert main_state.red_line(_runner([_row("success"), _row("failure")])) == ""


def test_a_run_still_going_is_skipped_for_the_last_finished_one():
    rows = [_row("", status="in_progress"), _row("failure")]
    assert "MAIN IS RED" in main_state.red_line(_runner(rows))


def test_a_cancelled_run_is_not_called_red():
    assert main_state.red_line(_runner([_row("cancelled"), _row("success")])) == ""


def test_could_not_look_is_said_and_is_not_green():
    assert "could not read" in main_state.red_line(_runner(fail=True))
    assert "could not read" in main_state.red_line(_runner([]))


def test_the_stamp_command_asks():
    assert "main_state.red_line" in inspect.getsource(stamp_ready_command)
