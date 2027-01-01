# A red main is said at the stamp

2026-12-29, night. Main's `Tests & Lint` failed from #886 on, across three merges, and nothing told either seat. It
was found only when a fourth request sat unmerged.

## Looked first

`scripts/recount_system_map.py` on the live branch already asks `gh run list --branch main` for the map page. Nothing
carries that answer to a seat. No draft or test on main speaks of a red main at the stamp.

## Change

`stamp-ready` is the one step every merge passes through, so the answer is said there: one plain line when main's
latest finished test run failed, or when it could not be read. It refuses nothing: the mend for a red main has to be
stamped too.

## What it does not do

It does not watch main between stamps. A red that arrives when nobody is stamping waits for the next stamp.
