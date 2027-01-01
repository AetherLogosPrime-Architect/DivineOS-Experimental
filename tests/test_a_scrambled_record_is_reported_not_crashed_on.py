"""The record check reports a scrambled entry and goes on, where it used to stop on it.

Carried from core/event_verifier.py (nothing called it) into the check that runs, ledger_verify.
"""

from __future__ import annotations

import pytest

from divineos.core.ledger import _get_connection, init_db, log_event
from divineos.core.ledger_verify import verify_all_events


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVINEOS_DB", str(tmp_path / "scrambled.db"))
    init_db()


@pytest.mark.parametrize("payload", ["[1, 2]", "5"])
def test_an_entry_that_parses_but_is_not_an_object_is_reported_too(payload):
    """Aletheia's hold, 2027-01-01: valid JSON that is a list or a number crashed the whole run."""
    bad = log_event("TEST", "user", {"content": "first"}, validate=False)
    log_event("TEST", "user", {"content": "second"}, validate=False)
    conn = _get_connection()
    try:
        conn.execute("UPDATE system_events SET payload = ? WHERE event_id = ?", (payload, bad))
        conn.commit()
    finally:
        conn.close()

    result = verify_all_events(skip_types=[])

    assert [f["event_id"] for f in result["failures"]] == [bad]
    assert result["failures"][0]["type"] == "malformed_payload"
    assert result["passed"] == 1


def test_a_scrambled_entry_is_reported_and_the_rest_are_still_checked():
    bad = log_event("TEST", "user", {"content": "first"}, validate=False)
    log_event("TEST", "user", {"content": "second"}, validate=False)
    conn = _get_connection()
    try:
        conn.execute("UPDATE system_events SET payload = ? WHERE event_id = ?", ("{not json", bad))
        conn.commit()
    finally:
        conn.close()

    result = verify_all_events(skip_types=[])

    assert result["integrity"] == "FAIL"
    assert [f["event_id"] for f in result["failures"]] == [bad]
    assert result["failures"][0]["type"] == "malformed_payload"
    assert result["passed"] == 1
