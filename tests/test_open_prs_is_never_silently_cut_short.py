"""The open-request list says so when it may have been cut, instead of handing back a short list.

2026-12-08, Aether's cold read of #822: the list is asked for with a ceiling, and a request that falls
past the ceiling is simply missing, and now also dateless (the date rides on that list). A list that
comes back exactly as long as the ceiling may be the whole pile or may be a cut one, and nothing in it
says which, so it is reported as unreadable, the same answer the house already gives for a list it
cannot read. Unreadable is never mistaken for an empty pile.
"""

from __future__ import annotations

import json
import subprocess

from divineos.core import landing_status


def _answers_with(monkeypatch, rows: list[dict]) -> None:
    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(args[0], 0, stdout=json.dumps(rows), stderr="")

    monkeypatch.setattr(landing_status.subprocess, "run", fake_run)


def _rows(count: int) -> list[dict]:
    return [
        {"number": n, "headRefName": f"b{n}", "headRefOid": "x", "title": "t", "createdAt": ""}
        for n in range(count)
    ]


def test_a_pile_under_the_ceiling_comes_back_whole(monkeypatch):
    _answers_with(monkeypatch, _rows(82))
    assert len(landing_status.open_prs() or []) == 82


def test_a_list_as_long_as_the_ceiling_may_be_cut_so_it_is_not_trusted(monkeypatch):
    _answers_with(monkeypatch, _rows(landing_status.OPEN_PRS_CEILING))
    assert landing_status.open_prs() is None


def test_an_empty_pile_is_still_an_empty_pile_and_not_unreadable(monkeypatch):
    _answers_with(monkeypatch, [])
    assert landing_status.open_prs() == []
