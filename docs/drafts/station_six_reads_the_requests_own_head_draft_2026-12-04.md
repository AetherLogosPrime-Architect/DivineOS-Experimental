# Station six reads the request's own head, not a local copy of its branch (draft, found 2026-12-04, note added 2026-12-21)

**The failure.** Station six of the landing paperwork asks "did the walk that covers this branch close after its last commit?" The function `_walk_postdates_build` in `src/divineos/cli/build_flow_commands.py` answered by running `git log origin/main..<branch name>`. A bare branch name only resolves if someone made a local copy of that branch. On 2026-12-04 I made one for #862 for no other reason than to make the station stop refusing: a trap, because a stale local copy would have been read as if it were the request, with the wrong commit times.

**The change.** The board already knows each request's exact head commit from GitHub, so the function now takes it (`head`) and reads that. If the local repository lacks that commit it is fetched by id first. If the fetch fails, the answer is `None` (could not look), never an empty read taken as "no commits", and the diff identity check reads the same exact head. A caller that passes no head keeps the old branch-name reading, unchanged.

**The tests.** A new test file builds a real repository where the branch name resolves to nothing but the request's head does, and pins four things: the head is what is read, a head the local copy lacks is fetched, a head GitHub gave and git cannot get comes back `None` and not an empty read, and a missing head falls back to the old reading. With `ref = head or branch` changed back to `ref = branch`, two of the four fail.

**Stacked on #900.** This branch contains #900's change (`is_dir` in `target_dir`); when #900 merges, this request needs retargeting to main before it merges.

**What this does not do.** It does not change what station six judges, only which commit it reads it from. It does not create or remove any local branch copy.

Reviewed by Aletheia (confirm at d3cec90c3) and read cold by Aria (the same head). Dad's confirmation was filed on 2026-12-21.
