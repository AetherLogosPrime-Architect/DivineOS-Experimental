"""The seed-applied notice goes to standard error, so a --json command's standard output is the document.

2027-01-01: the first command a process runs against a fresh home applies the seed and used to print
"[+] Seed v.. applied" on standard output, in front of the JSON. Four test_science_lab tests read the command's
output as JSON and failed in the push gate whenever a worker's first command was theirs, and
`divineos lab run-slice LC --json | jq` failed the same way for a person on a fresh home. The notice still
reaches a person at a terminal; only the stream changed.
"""

import json

from click.testing import CliRunner

import divineos.cli._wrappers as wrappers


def test_the_first_command_on_a_fresh_home_keeps_standard_output_clean():
    from divineos.cli import cli

    wrappers._db_ready = (
        False  # the first command this process runs, on the fresh home the fixture made
    )
    result = CliRunner().invoke(cli, ["lab", "run-slice", "LC", "--iterations", "20", "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["term"] == "LC"


def test_the_notice_is_still_said_and_is_said_on_standard_error():
    from divineos.cli import cli

    wrappers._db_ready = False
    result = CliRunner().invoke(cli, ["lab", "list"])
    assert result.exit_code == 0, result.output
    assert "Seed v" not in result.stdout
    assert "Seed v" in result.stderr
