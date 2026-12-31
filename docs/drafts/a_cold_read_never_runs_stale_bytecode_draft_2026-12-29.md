# A cold read never runs stale bytecode

2026-12-29, just after midnight. Main's checks have failed since #886 landed: one test,
`test_the_test_passes_with_the_change_and_fails_with_it_removed`. Every open request fails with it.

## What is wrong

The starter runs the changed tests, checks out the old source, and runs them again in the same folder. Python keeps
compiled copies and trusts them when the file's time (to the second) and size match. `return 2` to `return 1` inside
one second matches both, so the second run uses the new code and reports that the tests "cannot catch the change".

## Change

`_run_tests` runs with `PYTHONDONTWRITEBYTECODE=1`, so there is no compiled copy to go stale.

## Proof owed

A test that rewrites a module with the same size and the same time between two runs, and expects the second to fail.
Red without the line, green with it.
