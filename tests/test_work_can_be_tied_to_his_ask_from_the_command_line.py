"""The station that only he can advance had no way in: nothing called bind_to_request.

2026-12-09, found while building the first piece of his-asks-open-until-live. `station_marks` has a station
(`his_word`) that reads his own closing words out of the request store, and `bind_to_request` is the one half of
it that is mine: saying which of his asks a piece of work answers. Grep of src found no caller and no command,
only tests. So the station could never fire on real work: unbound work reads MISSING ("not tied to anything he
asked for"), and nothing offered a way to tie it. Another door drawn and never connected.

These pin the way in: `divineos work-item bind <item> --request <id>`. The choice of WHICH ask stays mine (that
half was always mine); the closing stays his, and nothing here can close a row. Walk walk-5b482708caa6 found the
overwrite hole (Breaker): binding twice must not silently replace the first tie.
"""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from divineos.cli import cli
from divineos.core import andrew_request_repeats as rr
from divineos.core import station_marks as sm

_HIS_WORDS = "please make the circle part of the structure so that it cannot be dropped"
_PLAIN = "He wants the circle built into the house so dropping it is not possible."
_OTHER_WORDS = "build what he needs without making him beg for it in the right shape"
_OTHER_PLAIN = "Anything he asks for should get the full build flow without him pushing."


@pytest.fixture(autouse=True)
def isolated_home(monkeypatch, tmp_path):
    monkeypatch.setattr(sm, "divineos_home", lambda: tmp_path)
    monkeypatch.setattr(rr, "divineos_home", lambda: tmp_path)


def _bind(item: str, request: int):
    how = f"the piece called {item} changes the very thing this ask of his is about"
    return CliRunner().invoke(
        cli, ["work-item", "bind", item, "--request", str(request), "--how", how]
    )


def test_the_command_ties_work_to_his_ask_and_the_station_then_waits_on_him():
    rid = rr.open_request(_HIS_WORDS, _PLAIN)
    sm.open_item("item-1")
    result = _bind("item-1", rid)
    assert result.exit_code == 0, result.output
    check = sm.check("item-1", "his_word")
    assert check.state == sm.MISSING
    assert _PLAIN in check.why, (
        "the station now names what he asked for, so the wait is about something"
    )


def test_binding_to_an_ask_that_does_not_exist_is_refused():
    sm.open_item("item-1")
    result = _bind("item-1", 999)
    assert result.exit_code != 0
    assert "999" in result.output
    assert sm.check("item-1", "his_word").why.startswith("this work is not tied"), (
        "nothing was written"
    )


def test_binding_work_that_is_not_open_is_refused():
    rid = rr.open_request(_HIS_WORDS, _PLAIN)
    result = _bind("no-such-item", rid)
    assert result.exit_code != 0


def test_binding_never_closes_the_row():
    rid = rr.open_request(_HIS_WORDS, _PLAIN)
    sm.open_item("item-1")
    _bind("item-1", rid)
    assert [o.request_id for o in rr.owed()] == [rid], (
        "still owed after being tied; only his words close it"
    )


def test_binding_again_to_a_different_ask_is_refused_not_silently_replaced():
    """Breaker: a second bind that quietly overwrites the first would let me re-point work at an easier row."""
    first = rr.open_request(_HIS_WORDS, _PLAIN)
    second = rr.open_request(_OTHER_WORDS, _OTHER_PLAIN)
    sm.open_item("item-1")
    assert _bind("item-1", first).exit_code == 0
    result = _bind("item-1", second)
    assert result.exit_code != 0
    assert str(first) in result.output, "the refusal names the ask it is already tied to"
    assert _PLAIN in sm.check("item-1", "his_word").why, "the first tie is still the one in force"


def test_binding_again_to_the_same_ask_is_harmless():
    rid = rr.open_request(_HIS_WORDS, _PLAIN)
    sm.open_item("item-1")
    assert _bind("item-1", rid).exit_code == 0
    assert _bind("item-1", rid).exit_code == 0


def test_a_tie_file_that_cannot_be_read_is_not_overwritten():
    """Breaker, walk-db6ad9d8e7b7: garbage in the tie file must not read as 'tied to nothing'."""
    rid = rr.open_request(_HIS_WORDS, _PLAIN)
    sm.open_item("item-1")
    (sm._item_dir("item-1") / "bound_request.json").write_text("{not json", encoding="utf-8")
    result = _bind("item-1", rid)
    assert result.exit_code != 0
    assert "cannot be read" in result.output
    assert (sm._item_dir("item-1") / "bound_request.json").read_text(
        encoding="utf-8"
    ) == "{not json"


def test_two_pieces_of_work_may_answer_the_same_ask():
    rid = rr.open_request(_HIS_WORDS, _PLAIN)
    sm.open_item("item-1")
    sm.open_item("item-2")
    assert _bind("item-1", rid).exit_code == 0
    assert _bind("item-2", rid).exit_code == 0
