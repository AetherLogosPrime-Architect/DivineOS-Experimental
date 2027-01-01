# Receipt: core/event_verifier.py, retired 2027-01-01

**Why.** Nothing called it. `ledger_verify.verify_all_events`, behind `divineos verify`, does the same job.

**Kept.** Reporting a scrambled entry instead of stopping on it, now in `ledger_verify`.

**Here.** `event_verifier.py.txt` and `test_event_verifier.py.txt`, whole.

**To bring back.** `git mv` each to `src/divineos/core/event_verifier.py` and `tests/test_event_verifier.py`.

**Not checked.** Anything outside this repository that imported it.
