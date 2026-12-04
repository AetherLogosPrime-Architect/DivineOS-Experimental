"""Aletheia is the last stop before merging, so the clerk refuses to send her anything early.

Dad, 2026-12-03: "Aletheia should be the LAST stop before merging.. she's not just a step she is
the last step so all of this should have been done before it was ever sent to her."

Two doors send her work: the `landing --request` letter and the first step of `file-confirm`.
Both must refuse while any station before hers is unproven, while the board cannot be read, and
while a request is missing from the board. Her own station (8-audit) and the two nobody clears by
hand (7-draft, 9-merge) never block.

Dependencies that need GitHub or the letter folder are stubbed at the names the commands read
them from. The rule under test is real.
"""

from __future__ import annotations

import click
from click.testing import CliRunner

from divineos.cli import landing_commands
from divineos.core import sibling_audit_rounds
from divineos.core.landing_status import blockers_before_her

_HEAD = "a" * 40


def _pr(number: int) -> dict:
    return {
        "number": number,
        "headRefName": f"aria/x{number}",
        "headRefOid": _HEAD,
        "title": f"Fix {number}",
    }


# --- the rule itself -------------------------------------------------------------------------


def test_positive_control_only_her_own_station_held_means_ready_to_ask():
    assert blockers_before_her([("8-audit", "no round yet"), ("9-merge", "restates")]) == ()


def test_a_station_before_hers_blocks():
    held = [("2-council", "no walk"), ("8-audit", "no round yet")]
    assert blockers_before_her(held) == ("2-council",)


def test_a_station_that_cannot_be_checked_blocks_like_a_missing_one():
    # collect() reports CANNOT_CHECK as not satisfied, so it arrives here as held.
    assert blockers_before_her([("4-cold-read", "cannot check: no owner")]) == ("4-cold-read",)


def test_an_unreadable_board_is_not_a_pass():
    assert blockers_before_her(None) is None


def test_the_draft_flag_and_the_merge_restatement_never_block():
    assert blockers_before_her([("7-draft", "still draft"), ("9-merge", "held by 2-council")]) == ()


# --- the request letter ----------------------------------------------------------------------


def _request(monkeypatch, held, prs):
    monkeypatch.setattr(landing_commands, "open_prs", lambda: prs)
    monkeypatch.setattr(landing_commands, "_held_by_pr", lambda: held)
    monkeypatch.setattr(landing_commands, "read_letters", lambda: {})
    monkeypatch.setattr(sibling_audit_rounds, "this_seat", lambda: "aether")
    group = click.Group()
    landing_commands.register(group)
    return CliRunner().invoke(group, ["landing", "--request"])


def _the_letter(output: str) -> str:
    """Only the letter itself: from its greeting to its signature, not the held-back notice."""
    return output.split("Aletheia —", 1)[1].split("— Aether", 1)[0]


def test_the_letter_names_only_fixes_with_nothing_held_before_her(monkeypatch):
    out = _request(
        monkeypatch,
        {901: ("2-council",), 902: ("8-audit",)},
        [_pr(901), _pr(902)],
    )
    assert out.exit_code == 0, out.output
    letter = _the_letter(out.output)
    assert "#902" in letter
    assert "#901" not in letter


def test_a_held_back_fix_is_named_with_its_station_so_it_is_not_silent(monkeypatch):
    out = _request(
        monkeypatch,
        {901: ("2-council", "5-test"), 902: ("8-audit",)},
        [_pr(901), _pr(902)],
    )
    assert "held back from her" in out.output
    assert "#901" in out.output.split("held back from her", 1)[1]
    assert "2-council" in out.output.split("held back from her", 1)[1]


def test_nothing_is_ready_means_no_letter_and_says_why(monkeypatch):
    out = _request(monkeypatch, {901: ("2-council",)}, [_pr(901)])
    assert out.exit_code == 0, out.output
    assert "CONFIRMS: #N" not in out.output
    assert "nothing needs her confirm" in out.output


def test_an_unreadable_board_prints_no_letter(monkeypatch):
    out = _request(monkeypatch, None, [_pr(901)])
    assert "CONFIRMS: #N" not in out.output


def test_a_request_missing_from_the_board_is_held_back_not_assumed_clear(monkeypatch):
    out = _request(monkeypatch, {902: ("8-audit",)}, [_pr(901), _pr(902)])
    letter = _the_letter(out.output)
    assert "#901" not in letter
    assert "#902" in letter


# --- the filing door -------------------------------------------------------------------------


def _file_confirm(monkeypatch, held):
    calls: list[list[str]] = []
    monkeypatch.setattr(
        landing_commands,
        "_pr_facts",
        lambda pr: {"headRefName": "aria/x", "headRefOid": _HEAD, "title": "Fix"},
    )
    monkeypatch.setattr(landing_commands, "_held_stations", lambda pr: held)
    monkeypatch.setattr(landing_commands, "read_letters", lambda: {})

    def _no_audit(argv):
        calls.append(argv)
        return ""

    monkeypatch.setattr(landing_commands, "_run_audit", _no_audit)
    group = click.Group()
    landing_commands.register(group)
    out = CliRunner().invoke(group, ["landing", "file-confirm", "901"])
    return out, calls


def test_filing_refuses_while_a_station_before_hers_is_held(monkeypatch):
    out, calls = _file_confirm(monkeypatch, [("2-council", "no walk"), ("8-audit", "x")])
    assert out.exit_code != 0
    assert "2-council" in out.output
    assert "before hers" in out.output
    assert calls == []


def test_filing_refuses_when_the_board_cannot_be_read(monkeypatch):
    out, calls = _file_confirm(monkeypatch, None)
    assert out.exit_code != 0
    assert "could not be read" in out.output
    assert calls == []


def test_positive_control_filing_gets_past_the_station_check_when_only_hers_is_held(monkeypatch):
    out, _calls = _file_confirm(monkeypatch, [("8-audit", "no round yet")])
    # It still stops, on the next honest refusal (no letter of hers names this head),
    # which proves the station check was passed and the door is not simply always shut.
    assert "no letter of hers names the live head" in out.output
    assert "before hers" not in out.output


# --- Aria's cold read, 2026-12-03 evening -----------------------------------------------------


def test_the_stations_come_back_in_the_order_to_clear_them():
    held = [("6-more-council", ""), ("2-council", ""), ("5-test", ""), ("4-aria", "")]
    assert blockers_before_her(held) == ("2-council", "4-aria", "5-test", "6-more-council")


def test_an_unreadable_board_is_said_once_and_never_printed_as_a_station(monkeypatch):
    out = _request(monkeypatch, None, [_pr(901), _pr(902)])
    assert "#901  board" not in out.output
    assert "#902  board" not in out.output
    assert "could not be read" in out.output


def test_a_request_the_board_does_not_list_says_not_on_the_board(monkeypatch):
    out = _request(monkeypatch, {902: ("8-audit",)}, [_pr(901), _pr(902)])
    held_section = out.output.split("held back from her", 1)[1]
    assert "#901" in held_section
    assert "not on the board" in held_section


def test_filing_says_not_on_the_board_when_the_board_is_readable_without_it(monkeypatch):
    from divineos.cli import build_flow_commands

    monkeypatch.setattr(build_flow_commands, "collect", lambda: ([], "", []))
    try:
        landing_commands._held_stations(901)
    except landing_commands.ClerkRefused as exc:
        assert "not on the readiness board" in str(exc)
    else:
        raise AssertionError("a request the board does not list must refuse in its own words")
