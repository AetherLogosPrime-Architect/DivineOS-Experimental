"""A tracker store that has been used, for tests that need a real seat's store with nothing on his shelf.

A store that is missing, or was only just created empty by some earlier read, is not a shelf (the shelf reader
raises for it), so a test that wants "a seat whose shelf is simply empty" needs a store that holds a row. The
row is closed (INTEGRATED), so it never shows in the open list and never changes what a lane counts.
"""

from __future__ import annotations


def make_a_used_store() -> None:
    from divineos.core import andrew_correction_tracker as act

    conn = act._conn()
    try:
        conn.execute(
            "INSERT INTO andrew_corrections (timestamp, correction_text, status) "
            "VALUES (1.0, 'a seed row so this store counts as used', 'INTEGRATED')"
        )
        conn.commit()
    finally:
        conn.close()
