# A refused auto-commit unstages what it staged (draft, 2026-12-03, Aether)

**Status:** fix built with its test, in its own clean worktree off main. To be read cold by Aria, then audited.

## What was seen

In the 14 hours before this, the live tree made zero auto-commit commits, though its work was dirty and the checkpoints fired. The checkpoint refuses with "staged index (mid-commit)" whenever the index already holds staged files, because staged files normally mean the occupant is composing a commit by hand.

## The cause, reproduced

`_commit_work_in_progress` runs `git add` on its paths and then `git commit`. If the commit is refused (a pre-commit gate says no), the `git add` stays. The next checkpoint sees a staged index and refuses. Every checkpoint after that refuses too, so one refusal becomes permanent until a person unstages by hand.

Reproduced in a throwaway git repo with a pre-commit hook that always exits 1. Before the fix, `work.txt` stayed staged and `_detect_staged_index` read True.

## The fix

On a refused commit, unstage exactly the paths this call staged, through the same stdin-pathspec helper (`reset -q`), and log how many were unstaged and git's own words. Contents on disk are never touched, and anything the occupant staged themselves stays staged.

## Tests

`tests/test_a_failed_auto_commit_does_not_leave_its_files_staged.py`: a positive control (a passing commit leaves a clean index), the refused commit leaves a clean index with the file still on disk, and the occupant's own staged file survives a refusal. The last two failed before the fix and pass after. The three neighbouring auto-commit test files still pass (59 in all).

## Not claimed

This explains the stall only if the refusals were real pre-commit refusals. I have not yet read the live refusal's own message from the log, so the hypothesis fits the evidence and is not proved as the cause of those 14 hours. A second look through a different door (the hook-timing log for the auto-commit call) is owed.
