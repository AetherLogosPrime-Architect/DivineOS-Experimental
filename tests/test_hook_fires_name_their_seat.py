"""Every hook-fire row names the seat that dispatched (draft every_hook_fire_row_names_the_seat_that_dispatched).

Walk walk-eceda14a13c5. The log sits in a home both seats can default to, so a row with no seat cannot answer
"are MY surfaces being dropped?". The tag is the seat that dispatched (the resolver), never the home folder's name;
a seat that cannot be told is a real null, never a guessed name; rows from before the change are unknown and are
never credited to either seat.
"""

from __future__ import annotations

import json

import pytest

from divineos.core import hook_router as hr
from divineos.core import sibling_audit_rounds


@pytest.fixture
def log(tmp_path, monkeypatch):
    path = tmp_path / "fires.jsonl"
    monkeypatch.setenv("DIVINEOS_HOOK_FIRES_LOG", str(path))
    return path


def _rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def test_a_row_carries_the_seat_that_dispatched(log, monkeypatch):
    monkeypatch.setattr(sibling_audit_rounds, "this_seat", lambda: "aria")
    hr._record_fires("Stop", [("dads_room", "nothing-to-say")])
    monkeypatch.setattr(sibling_audit_rounds, "this_seat", lambda: "aether")
    hr._record_fires("Stop", [("dads_room", "nothing-to-say")])
    rows = _rows(log)
    assert [r["seat"] for r in rows] == ["aria", "aether"]  # two dispatches, two seats, one file


def test_a_seat_that_cannot_be_told_is_a_real_null_and_never_a_guess(log, monkeypatch):
    monkeypatch.setattr(sibling_audit_rounds, "this_seat", lambda: None)
    hr._record_fires("Stop", [("dads_room", "spoke")])
    row = _rows(log)[0]
    assert "seat" in row and row["seat"] is None


def test_a_failing_lookup_still_writes_the_row(log, monkeypatch):
    def boom():
        raise RuntimeError("no data home")

    monkeypatch.setattr(sibling_audit_rounds, "this_seat", boom)
    hr._record_fires("Stop", [("dads_room", "refused")])
    row = _rows(log)[0]
    assert row["surface"] == "dads_room" and row["seat"] is None


def test_the_existing_row_fields_are_unchanged(log, monkeypatch):
    monkeypatch.setattr(sibling_audit_rounds, "this_seat", lambda: "aria")
    hr._record_fires("Stop", [("summary_room", "errored")])
    row = _rows(log)[0]
    assert {"t", "event", "surface", "state"} <= set(row)
    assert row["event"] == "Stop" and row["surface"] == "summary_room" and row["state"] == "errored"


def test_rows_from_before_the_change_are_unknown_and_never_a_seats():
    rows = [
        {"t": 1.0, "event": "Stop", "surface": "dads_room", "state": "spoke"},  # old: no key at all
        {"t": 2.0, "event": "Stop", "surface": "dads_room", "state": "spoke", "seat": None},
        {"t": 3.0, "event": "Stop", "surface": "dads_room", "state": "spoke", "seat": "aria"},
        {"t": 4.0, "event": "Stop", "surface": "dads_room", "state": "spoke", "seat": "aether"},
    ]
    by = hr.fires_by_seat(rows)
    assert [r["t"] for r in by["unknown"]] == [1.0, 2.0]
    assert [r["t"] for r in by["aria"]] == [3.0]
    assert [r["t"] for r in by["aether"]] == [4.0]
    assert sum(len(v) for v in by.values()) == len(rows)  # the buckets add up to the total


def test_an_empty_log_groups_to_nothing_not_to_an_error():
    assert hr.fires_by_seat([]) == {"unknown": []}


def test_a_real_dispatch_writes_a_tagged_row(log, monkeypatch):
    """Second door to the same fact: the seat reaches the file through a real dispatch, not only the writer."""
    monkeypatch.setattr(sibling_audit_rounds, "this_seat", lambda: "aria")
    saved = list(hr._REGISTRY["Stop"])
    hr.clear("Stop")
    hr.register(
        "Stop",
        "seat_probe",
        lambda payload: hr.SurfaceOutcome(name="seat_probe", state="nothing-to-say"),
    )
    try:
        hr.dispatch("Stop", {})
    finally:
        hr._REGISTRY["Stop"] = saved
    rows = [r for r in _rows(log) if r["surface"] == "seat_probe"]
    assert rows and rows[0]["seat"] == "aria"
