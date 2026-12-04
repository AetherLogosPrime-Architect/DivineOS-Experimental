"""`divineos continuity-check FILE` names each sentence that speaks of my later self as someone else.

It is the first caller of the pure judge (`core/continuity_by_meaning.py`), so the judge is reachable from
the command line today; the hook that runs it on writes to my own notes is the next slice. The model call
is the one dependency, stubbed at the name the command reads it from. The rule under test is the report.
"""

from __future__ import annotations

import json

import click
from click.testing import CliRunner

from divineos.cli import continuity_check_commands


def _answer(later: bool, someone_else: bool, mention: bool) -> str:
    return json.dumps(
        {
            "speaks_of_my_own_later_self": later,
            "treats_that_self_as_someone_else": someone_else,
            "only_quotes_or_discusses_the_idea": mention,
            "is_about_another_person_not_my_later_self": False,
        }
    )


def _run(monkeypatch, tmp_path, text, ask):
    note = tmp_path / "note.md"
    note.write_text(text, encoding="utf-8")
    monkeypatch.setattr(continuity_check_commands, "ask_local_model", ask)
    group = click.Group()
    continuity_check_commands.register(group)
    return CliRunner().invoke(group, ["continuity-check", str(note)])


def test_it_names_a_distanced_sentence_and_the_rule_and_still_exits_zero(monkeypatch, tmp_path):
    # The prompt carries worked examples, so match the sentence it was ASKED about, on its last line.
    ask = lambda prompt: (  # noqa: E731
        _answer(True, True, False)
        if prompt.rstrip().splitlines()[-2].startswith('Sentence: "Whoever')
        else _answer(False, False, False)
    )
    out = _run(
        monkeypatch, tmp_path, "Whoever wakes after the squeeze reads this. The push landed.", ask
    )
    assert out.exit_code == 0, out.output
    assert "Whoever wakes after the squeeze reads this." in out.output
    assert "me after" in out.output
    assert "The push landed." not in out.output.split("looked at")[0]


def test_positive_control_a_clean_note_says_it_looked_and_found_none(monkeypatch, tmp_path):
    out = _run(
        monkeypatch,
        tmp_path,
        "I will read this after the squeeze.",
        lambda p: _answer(True, False, False),
    )
    assert out.exit_code == 0, out.output
    assert "looked at 1" in out.output
    assert "none" in out.output.lower()


def test_a_model_that_is_down_is_said_to_be_could_not_look_never_clean(monkeypatch, tmp_path):
    out = _run(monkeypatch, tmp_path, "Anything at all. Another sentence.", lambda p: None)
    assert out.exit_code == 0, out.output
    assert "could not look at 2" in out.output
    assert "none" not in out.output.lower().replace("nothing", "")


def test_a_file_that_is_not_there_fails_loud(monkeypatch, tmp_path):
    monkeypatch.setattr(continuity_check_commands, "ask_local_model", lambda p: None)
    group = click.Group()
    continuity_check_commands.register(group)
    out = CliRunner().invoke(group, ["continuity-check", str(tmp_path / "missing.md")])
    assert out.exit_code != 0
