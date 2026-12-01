# The push refuses a branch that never ran in my house (draft, Aria, 2026-12-01)

Files this build touches: `scripts/check_push_readiness.sh`, `tests/test_push_gate_refuses_a_branch_that_never_ran_here.py` (new). Nothing else.

This is piece three of the push door from `nothing_leaves_my_house_until_it_runs_in_my_house_draft_2026-11-30.md`. Piece one (the check, `divineos live-line check`) and piece two (the board note) are committed. This is the door that uses the check. Dad, 2026-11-30: nothing should be pushed without us already using it in our own workspace; 2026-12-01 12:11 AM: plain written plans and docs may be pushed as drafts because they are not code.

## What I found (reach-36003c28b395, hits disposed)
`scripts/check_push_readiness.sh` is the one place every push passes, a bare `git push` included. It already has cheap checks placed before the ~10 minute suite on purpose (0: branch scope, exit 24; 0b: a hook this push adds that nothing calls, exit 25), each with a synthetic-repo test beside it (`test_push_gate_refuses_a_hook_nothing_calls.py` is the model). Nothing asks whether a branch has ever run in my own house.

## The change
A step 0c, after 0b and before the suite. For each branch being pushed (not main, not a deletion, not a tag), run `divineos live-line check <pushed sha> --base origin/main --live <HEAD of my primary working tree>`. The check's exit codes were built for this: 0 passes (documents only, or ready), 1 refuses (changes missing from my tree, no test, tests fail, new dark surface), 2 could not check.
- **Live is the primary working tree's HEAD, not the current HEAD.** Pushing from a second worktree, the current HEAD is the branch itself, and "is it in HEAD" would be true by definition.
- Exit 26 for a refusal, 27 for could-not-check. A refusal prints the check's own plain words, the one thing to do (carry the branch into my primary tree, add a test, connect what is dark), and the hazard Aether named: the suite behind this takes about 16 minutes and writing to the repo's git config from another work copy during it trips the config tripwire.
- Skipped for main, deletions and tags. A `divineos` that cannot be found at all says could-not-check loudly and is never a pass.
- One documented escape, counted in bypass telemetry: it needs a written reason and is for the door's own first push and a real emergency. A bare switch with no reason does nothing.

## Tests first (synthetic repos, like the sibling tests)
A code branch not in my primary tree is refused and the missing change is named; a documents-only branch is not refused by this door; a push of main is skipped; a deletion is skipped; an unreadable sha is could-not-check, refused; the escape with no reason does nothing, and with a reason it gets through and says it did.

## What it does not do
It proves the changes are in my tree and the diff's own tests pass there with nothing new left dark. It cannot prove the thing fires by itself in a real turn, or that the test was a good one. A vacuous passing test still clears "tests pass" (the open leak from piece one, measured at its review).

## What would change my mind
After ten pushes under the door: any pushed branch whose change is not in my tree, or a refusal that was wrong. One such case and the door has a hole or is too tight.
