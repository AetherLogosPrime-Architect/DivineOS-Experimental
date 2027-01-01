# One checker for the permanent record (2027-01-01)

**Ask.** He said there are tons of things built and never plugged in, and that Aria and I should work on them together. First of the map's parts that nothing calls.

**Found.** `core/event_verifier.py` is called by nothing (checked by hand over src, scripts, hooks; only its own test). `ledger_verify.verify_all_events`, behind `divineos verify`, does the same job.

**The one thing the old one did better.** It listed a scrambled entry. The live one raises on the first and checks nothing after it.

**Change.** Carry that into `ledger_verify` (type `malformed_payload`), then move the old module and its test to `archive/superseded/event_verifier_2027-01-01/` with a receipt.

**Not carried.** Its markdown report and single-event lookup (no caller asks for either; `export_to_markdown` exists), and its separate "missing hash" label (an empty hash already fails as a mismatch).

**Wrong if.** Anything imports the old module, or a scrambled entry still stops the check.
