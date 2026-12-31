"""The knowledge health check must not wait on a write it is itself holding open.

Found 2026-12-03 when the sleep cycle's pruning phase failed with "database is locked" and then failed again, in the same
place, on a quiet machine with no other writer. The cause was inside one process. The retroactive noise sweep opened a
connection, marked a weak noise entry superseded on it (an open, uncommitted write), and then, for a stronger noise
entry in the same loop, called a helper that opens a SECOND connection and writes through it. The second connection
waited for the first to finish, the first was waiting for the loop, and the five-second busy timeout ended it. A lock
that is free whenever anyone else looks is the signature: nothing outside was holding it.

The entries are walked newest first, so the failing case is a weak noise entry that is newer than a strong one.
"""

import os
import time

import pytest

from divineos.core.knowledge import (
    _get_connection,
    health_check,
    init_knowledge_table,
    store_knowledge,
)
from divineos.core.ledger import init_db

NOISE = "I decided: yes lets do it"  # a phrase the extraction noise filter flags (see test_extraction_noise.py)


@pytest.fixture
def knowledge_db(tmp_path):
    # Put back what was there before, not just remove ours: popping unsets the variable even when something set it
    # first (Aria's nit on #903), and a test must leave the environment as it found it.
    before = os.environ.get("DIVINEOS_DB")
    os.environ["DIVINEOS_DB"] = str(tmp_path / "test.db")
    try:
        init_db()
        init_knowledge_table()
        yield
    finally:
        if before is None:
            os.environ.pop("DIVINEOS_DB", None)
        else:
            os.environ["DIVINEOS_DB"] = before


def _noise_entry(seed: str, confidence: float, updated_at: float) -> str:
    """Store an ordinary entry, then rewrite it into a noise entry with the given strength and recency."""
    kid = store_knowledge(knowledge_type="PRINCIPLE", content=seed, confidence=confidence)
    conn = _get_connection()
    conn.execute(
        "UPDATE knowledge SET content = ?, confidence = ?, updated_at = ? WHERE knowledge_id = ?",
        (NOISE, confidence, updated_at, kid),
    )
    conn.commit()
    conn.close()
    return kid


def _row(kid: str):
    conn = _get_connection()
    row = conn.execute(
        "SELECT confidence, superseded_by FROM knowledge WHERE knowledge_id = ?", (kid,)
    ).fetchone()
    conn.close()
    return row


def test_a_sweep_that_retires_one_noise_entry_and_penalises_another_finishes(knowledge_db):
    now = time.time()
    # The weak entry is the newest, so the sweep walks it first.
    weak = _noise_entry("A weak noisy entry the sweep should retire", 0.15, now)
    strong = _noise_entry("A strong noisy entry the sweep should only penalise", 0.9, now - 100)

    started = time.time()
    # Before the fix this waited out the busy timeout and raised "database is locked".
    result = health_check()
    assert time.time() - started < 4.0, "the sweep waited on itself"

    assert result["noise_superseded"] == 1
    assert result["noise_penalized"] == 1
    assert _row(weak)[1] == "noise-sweep"
    assert _row(strong)[0] < 0.9 and _row(strong)[1] is None


def test_the_order_of_the_two_kinds_of_entry_does_not_matter(knowledge_db):
    now = time.time()
    strong = _noise_entry("A strong noisy entry walked first this time", 0.9, now)
    weak = _noise_entry("A weak noisy entry walked second this time", 0.15, now - 100)

    result = health_check()

    assert result["noise_superseded"] == 1 and result["noise_penalized"] == 1
    assert _row(weak)[1] == "noise-sweep"
    assert _row(strong)[0] < 0.9
