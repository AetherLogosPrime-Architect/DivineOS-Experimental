# One copy of the shape detector (2027-01-01)

**Found.** `core/andrew_operator_shape_detector.py` is byte-identical to `core/operating_loop/andrew_operator_shape_detector.py` (cmp, on main). Every import names the second; nothing names the first.

**Change.** Move the first to `archive/superseded/andrew_operator_shape_detector_2027-01-01/` with a receipt, and drop its line from ARCHITECTURE. The live one is not touched.

**Not decided here.** Whether the live detector, which judges by word patterns, should exist at all.

**Wrong if.** Anything imports the moved path.
