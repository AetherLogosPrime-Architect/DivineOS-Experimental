# The running copy brings main in by itself (draft, 2026-12-24, not walked, not built)

**Why.** Dad asked why structure is not built for what I cannot hold. The case in
front of us: `core/checkout_behind_main.py` measures how far the running checkout
is behind and prints "bring main in now". It printed 104 today and I worked all
day past it. It warns; nothing acts.

**What exists (do not rebuild).** `checkout_behind_main.measure()` and
`session-start-behind-main.sh`, on the session-start roster.

**The piece to add.** When behind, the house does the bringing-in itself:
on a scratch copy of the running branch first; if the merge is clean and its
checks pass there, the running checkout takes that result. If it is not clean,
new building is held until it is brought in, and the files in conflict are named.

**Hard parts the walk has to settle.**
- A merge commit runs the merge checks, many minutes and several GB, one heavy
  run at a time across both seats. It cannot run inside session start.
- The running checkout has untracked and local work that must never be lost.
- A hold on building needs its own way through, or it locks us in.
- Picks (as Aria did today) read as not carried by `git cherry`.

**Pairs with** `no_yes_is_asked_until_both_houses_run_it_draft_2026-12-24.md`:
that one stops us saying a job is in when it is not; this one puts it in.
