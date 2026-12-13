# The push-side freshness check looks at files, not at a commit count

**Written:** 2026-12-13, morning. **Branch:** `aria/the-push-freshness-check-looks-at-files`. Built by Aria with Aether, on Dad's word the same morning ("you and Aether can work on and build that now if you want as it effects the rest of the merges so its relevant"), as the one exception to no new pieces until the pile is gone.

## Why this exists

`scripts/check_branch_freshness.sh` refuses to push a branch when main has any commit the branch lacks. Its reason (claim d3baec5a, 2026-04-24) is the silent revert: a branch cut before another PR merged can show that PR's work as deletions. But that can only happen to a file the branch itself changes: a merge is a three-way merge against the point where the two parted, so main's change to a file the branch never touched is kept, and a branch cannot undo it. The script asked the wrong question (how many commits apart) and so refused branches that had nothing to revert.

Measured the night before, on my own pieces: of five pieces 15 to 26 commits behind main, four (#916, #914, #921, #924) shared no file with what main had changed, and #915 shared one. Each was made to wait for a join and then a ten-to-fourteen-minute test run that found nothing. Aether's merge-side rule (`core/merge_freshness.py`, already on his seat) already asks the file question for `gh pr merge`; this is the same question at push time.

## What it does now

After the existing "is main an ancestor of HEAD" check fails (the branch is behind), the script lists the files the branch changed since the merge-base and the files main changed since the merge-base, with `--no-renames` so a rename counts under BOTH names. If the two lists share no file it exits 0 and says so on stderr (a pass is spoken, never silent). If they share a file it exits 1 as before and now NAMES the shared files (up to twenty) above the old merge/rebase advice. Nothing else in the script moved: the bypass variable, the offline skip, the detached-HEAD and main-itself skips, and all exit codes are unchanged.

## What it refuses to guess

An unreadable question is never a pass. If there is no merge-base (unrelated histories) or either `git diff` fails, the script falls through to the old refusal and says why ("Could not compare ... so the old rule applies"). Pinned by a test that builds an orphan branch.

## What this does NOT claim

- It does not remove the merge-time test gate (`scripts/check_merge_resolution_tested.sh`), which still runs the whole suite on a merge commit. A branch that is behind with no shared file now pushes without a join, so the gate is not reached for it; a branch that does need a join still pays it. Whether that gate should also be narrowed is a separate question, raised for the walk and not decided here.
- File overlap is the shape of the silent revert, not of every conflict between two changes: two PRs touching different files can still break each other's behaviour. That was already true of the old rule (a join does not prove the result works) and is what CI on the PR is for.
- It looks at main as it was when the script fetched it. Main can move between that fetch and the push landing, so "clear" is a statement about that instant; the old rule had the same gap and this does not widen it. The required checks and review at merge are the later events that see a later main.
- Names are folded to lower case in ASCII only; an accented capital that differs from its lower-case twin is not folded.
- The script runs inside the pre-push hook of each seat's checkout; a seat running an older copy keeps the old rule until it has this commit.

## Where the tests are

`tests/test_check_branch_freshness.py` (16 tests, all green). Two old tests moved main in a different file and expected a block, which pinned the blunt rule; they now make both sides touch the same file, with a docstring saying why. Nine new tests: no shared file passes and speaks; a shared file blocks and is named; a rename counts under the old name; main deleting a file the branch edits blocks; unrelated histories stay blocked; a branch that changes nothing passes; a file name with spaces and an accent still matches on both sides (git quotes odd names, identically on both); a branch that already joined an older main is compared from that join, not from the beginning; two thousand changed files on each side are compared and the one shared file is found (the lists travel through pipes, not command-line arguments). Red first: six failed against the old script for the right reasons, then all passed after the change. Neighbours (`test_check_similar`, `test_error_registry`, `test_check_push_readiness_failure_surface`, `test_push_gate_draft_path`) pass: 51 passed, 3 skipped.

## Aether's cold read (2026-12-13), two hardenings and one answered question

Verdict: sound, clean to go to Aletheia after two hardenings, both toward showing an overlap and never hiding one.

1. **Every merge base, not one.** Crossed merges give git several best common ancestors and `git merge-base` names only one; a shared file can show against one base and not another. The check now takes `merge-base --all` and passes only if NO base shows a shared file. Built a real criss-cross history in a test (asserts it has two bases, so it cannot pass for the wrong reason); against the previous script it was allowed through, which is the hole Aether named and the walk had flagged as unbuilt.
2. **Names compared in lower case.** On a case-insensitive checkout `docs/a.md` and `Docs/A.md` are one file. Lower-casing both lists only adds overlaps. The message still prints the branch's own spelling. Accented capitals are not folded (ASCII only): a named limit. The first version of this test proved nothing, because on Windows git's index folds the two spellings into one entry and the fixture never held both; it now runs git case-sensitively and asserts the two names exist before it asks the script anything.
3. **His question, answered from the code:** does the review's `diff-hash` drift when main moves? `check_multi_party_review.py` takes it from the commit's own staged diff (`_staged_diff_hash`), not from a comparison with main, and the CI side blanks the tree hash for a PR body. I read the function names and the comparison, not every path through that file, so this is "reasoned from the code", not run.

Instrument note: `grep -i -F` core-dumps in this Git Bash (exit 134), so a first message line came out blank and looked like an empty answer. Replaced by `awk tolower()`; the tests print the shared name and would catch a blank line again.

Tests now 18 (two more than before: case-only, criss-cross), all green; each red against the previous script.

## One more place that taught the old rule

`src/divineos/core/branch_health.py` described this script in its docstring as "HEAD must include origin/main, or the push is rejected". That sentence now says the new rule and the date it changed, so a reader of the sibling module is not handed the retired behaviour.

## NOT YET RUN LIVE

Written and tested here; the real pre-push hook calls this script by path in each checkout, so it goes live in a checkout only when its copy of the script is this one. The first real push from a joined checkout that shows the "allowed" line (or names a shared file) is the live run; a refusal of a branch with no shared file after that is a defect to report.

## How we would know it failed

A push is allowed and the PR later shows main's recent work as deletions (the thing this exists to stop), or a branch with a real overlap is allowed through, or a clean branch is still refused. The first two mean the file lists are wrong; the third means this change is not live on that seat.
