"""The hook clean-up story is a command a person can run, and every run leaves a record the house wrote.

WHY THIS EXISTS. `core/hook_story.py` renders where the hook clean-up has got to, in plain words, counted fresh
from the settings file and the hooks folder (Andrew 2026-09-08: "im trying to follow along but its still hard"). It
was built and nothing called it, so he had no place to look. 2026-11-19: it was plugged into the existing
`hook-layer` command group as `story`, and each run appends one row to a log the house keeps.

WHAT IS PINNED, through the real CLI (not a copy of its body):
  * the command prints the page, with its numbers equal to the inventory counted at the same moment;
  * one run appends exactly one row, naming how many hooks were registered when it ran;
  * a second run appends a second row (the record is a count of runs, not a flag);
  * the row is written under the per-user home, so tests that isolate the home never touch the real log.
"""

from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner

from divineos.cli import cli
from divineos.core.hook_layer import inventory
from divineos.core.paths import divineos_home


def _rows() -> list[dict]:
    log = divineos_home() / "hook_story_runs.jsonl"
    if not log.exists():
        return []
    return [
        json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def test_the_command_prints_the_page_with_counted_numbers() -> None:
    result = CliRunner().invoke(cli, ["hook-layer", "story"])
    assert result.exit_code == 0, result.output
    assert "WHERE THE HOOK CLEAN-UP HAS GOT TO" in result.output
    total = inventory(".").total
    assert f"{total} are wired in." in result.output


def test_one_run_leaves_one_row_naming_the_count() -> None:
    assert _rows() == []
    CliRunner().invoke(cli, ["hook-layer", "story"])
    rows = _rows()
    assert len(rows) == 1
    assert rows[0]["registered"] == inventory(".").total
    assert rows[0]["ts"] > 0


def test_a_second_run_leaves_a_second_row() -> None:
    CliRunner().invoke(cli, ["hook-layer", "story"])
    CliRunner().invoke(cli, ["hook-layer", "story"])
    assert len(_rows()) == 2


def test_the_log_lives_under_the_isolated_home_not_the_real_one() -> None:
    CliRunner().invoke(cli, ["hook-layer", "story"])
    log = divineos_home() / "hook_story_runs.jsonl"
    assert log.exists()
    assert Path.home() / ".divineos-aria" not in log.parents
