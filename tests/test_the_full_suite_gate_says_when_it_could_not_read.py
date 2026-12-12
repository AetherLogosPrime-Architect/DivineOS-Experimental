"""The full-suite gate says when it could not read a command (draft the_full_suite_gate_says_when_it_could_not_read).

Walk walk-8b1b8119595d. The gate fails CLOSED on a command it cannot place, and that stays. What was wrong is what it
said: every refusal accused me of running the whole suite, including a PowerShell script that only named the runner in
a body it could not parse, which sent me hunting for a run I never made. The set of refused commands must not change
by one command; only the words say which kind of refusal it is.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from divineos.core.full_suite_by_hand import decide

REPO = Path(__file__).resolve().parents[1]

# Commands that name the runner somewhere the gate cannot place: refused, and told so.
COULD_NOT_READ = {
    "a script body naming it": "$t = @'\nthe door names pytest and it's quoted\n'@\n[IO.File]::WriteAllText('a.md', $t)",
    "a string handed to a shell": 'bash -c "pytest tests"',
    "a group": "(cd src; pytest tests/test_x.py)",
    "a pipe into an interpreter": "echo pytest | sh",
    "a command that cannot be split": "python tool.py --note 'pytest",
}

# Commands that plainly run the whole suite: refused, with the original text unchanged.
A_RUN = {
    "a bare run": "pytest",
    "the tests folder": "pytest tests",
    "the tests folder with a slash": "pytest tests/",
}

OLD_CLAIM = "runs every test in the house by hand"


@pytest.mark.parametrize("command", COULD_NOT_READ.values(), ids=COULD_NOT_READ.keys())
def test_every_command_refused_before_is_still_refused(command):
    assert decide(command, REPO) is not None


@pytest.mark.parametrize("command", A_RUN.values(), ids=A_RUN.keys())
def test_a_real_run_is_still_refused_with_the_original_text(command):
    text = decide(command, REPO)
    assert text is not None
    assert "THE FULL SUITE IS THE PUSH'S JOB" in text and OLD_CLAIM in text
    assert "could not read" not in text.lower()


@pytest.mark.parametrize("command", COULD_NOT_READ.values(), ids=COULD_NOT_READ.keys())
def test_an_unplaceable_mention_says_it_could_not_read_and_does_not_accuse_me(command):
    text = decide(command, REPO)
    assert text is not None
    assert "could not read" in text.lower()
    assert OLD_CLAIM not in text  # it did not see a run, so it must not say there was one


@pytest.mark.parametrize("command", COULD_NOT_READ.values(), ids=COULD_NOT_READ.keys())
def test_the_could_not_read_text_gives_both_ways_through(command):
    text = decide(command, REPO).lower()
    assert "only meant to name" in text or "only names" in text  # the mention way
    assert "unwrapped" in text  # the real-run way
    assert (
        "run the tests for what you changed" in text or "no changed file maps" in text
    )  # remedy kept


def test_a_named_test_file_is_not_refused():
    assert decide("pytest tests/test_full_suite_by_hand.py -q", REPO) is None


# Aether's cold read, 2026-12-11: a readable whole-suite run and a hidden mention in the SAME command. Part of it WAS
# read, so the text must be the original, whichever comes first.
MIXED = {
    "hidden mention first, then a real run": 'bash -c "pytest tests/x.py" && pytest tests',
    "a real run first, then a hidden mention": 'pytest tests && bash -c "pytest tests/x.py"',
}


@pytest.mark.parametrize("command", MIXED.values(), ids=MIXED.keys())
def test_a_mixed_command_with_a_readable_run_keeps_the_original_text(command):
    text = decide(command, REPO)
    assert text is not None
    assert OLD_CLAIM in text
    assert "could not read" not in text.lower()
