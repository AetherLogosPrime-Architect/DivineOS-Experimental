"""There is one operator-shape detector: the one under operating_loop (the byte-identical twin was retired 2027-01-01).

A second copy means a fix made to one silently misses the other.
"""

from __future__ import annotations

from pathlib import Path

import divineos.core

CORE = Path(divineos.core.__file__).resolve().parent


def test_the_detector_exists_in_one_place_only():
    found = sorted(
        p.relative_to(CORE).as_posix() for p in CORE.rglob("andrew_operator_shape_detector.py")
    )
    assert found == ["operating_loop/andrew_operator_shape_detector.py"]
