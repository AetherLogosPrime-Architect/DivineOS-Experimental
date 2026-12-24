# One test run keeps to its fair share of the machine (draft, 2026-12-21, Aether)

Status: written to carry PR #922 through the build flow. The change was made and signed first; this note, an owner declaration, an author line and a fresh walk came after, because the board asked for them.

## What happened

A lone push claimed 20.9 GB of a 31 GB machine on a quiet afternoon. A second seat starting ten minutes later could not start, because a test run cannot shrink once it is going.

## What changes

One full test run plans to use at most about 40 percent of the machine's total memory (`FAIR_SHARE_FRACTION`, overridable by an environment variable), however much is free. It means fewer workers only, never an operating-system limit. With only one run present the ceiling still applies; "solo" is a later, declared piece and is never inferred from the other seat looking quiet. The reason printed says "fair share" when the ceiling is what limited the run. Files: `system_load_check.py` (`recommended_workers`, `flag_for_available`, now taking the machine total) and `suite_slot.py` (`try_claim` reads the total and hands it across).

## Proof

Tests first: a lone run gets its share; two runs each at or under it fit together; a small machine still gets one worker and is never refused; the real memory-reading path; an unknown total applies no ceiling. With the ceiling off, five fail. 95 tests pass across the slot, sizing and load-check files. The branch's own push printed "8 worker(s) instead of 16" and ran with `-n 8`.

## Known limits, named

The ceiling bounds the claim (workers times a 1.5 GB guess), not the real process tree. Aletheia's read (2026-12-21) found one more edge: `DIVINEOS_FAIR_SHARE_FRACTION=40` (someone meaning forty percent) silently switches the ceiling off, and a non-number crashes the module at import. A clamp or a refusal above 1, and no crash on a non-number, are filed for one follow-up PR with the small additions to #887, #904 and #913, so none of the four signed heads moves.

## Falsifier

If a lone run on an idle machine plans more than the share without an override, or two runs that each keep to their share cannot start together, the ceiling is wrong.
