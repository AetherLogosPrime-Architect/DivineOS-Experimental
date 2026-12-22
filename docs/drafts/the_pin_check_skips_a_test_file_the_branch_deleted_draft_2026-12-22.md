# The pin check skips a test file the branch deleted (draft, 2026-12-22, Aether)

**What happened.** On the #899 push the "do the changed tests pin anything" check ended in a traceback: `FileNotFoundError` on `tests/test_night_letter_overwrite_check.py`, a test file that branch deletes on purpose (it retires the check that file tested). The check is advisory, so the push went through, but a check that crashes says nothing about whether the new tests pin.

**Why.** `changed_test_files` in `scripts/check_tests_pin.py` documents itself as "test files added or modified" and asked git for `--name-only`, which names deleted files too. The reader that follows, `new_or_changed_tests`, opens every listed path, so one deleted path ended the run.

**The change.** One token: `--diff-filter=ACMR` (added, copied, modified, renamed) on that diff. A deleted test has no new tests to pin, so leaving it out of the list loses nothing.

**Proof.** `tests/test_the_pin_check_skips_a_test_file_the_branch_deleted.py` builds a real small repository whose branch deletes one test file, changes one and adds one, and asserts the deleted one is not listed and that every listed file reads cleanly. Both tests failed on today's code (the deleted file was listed; the read raised) and pass with the change; the existing `tests/test_check_tests_pin.py` still passes (13 together).

**What this does not do.** It does not change what counts as a pin, and it does not look at whether a deleted test's coverage moved somewhere else.

**Limits, named so nobody reads this as more.** (1) A file git calls a type change (turned into a link) is outside the added/copied/modified/renamed filter and is not listed. (2) The lister and the reader look at different places: the list comes from the committed diff and the reader opens the path in the working tree, so a file deleted in the working tree but not yet committed would still be unreadable; the check runs on a pushed head, where the two agree. (3) `changed_test_files` still returns an empty list when git itself fails, which reads the same as "no test files changed"; that is a separate change.

Author: aether
