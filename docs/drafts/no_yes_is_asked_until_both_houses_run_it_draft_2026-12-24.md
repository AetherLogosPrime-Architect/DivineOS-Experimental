# Nothing lands until it works in both houses (draft, 2026-12-24)

As built: only the landing (stamp-ready) is held. He can still be asked for a yes on a job neither
window runs; his yes is recorded and the job waits (Aletheia, 2026-12-24).

**Why.** Dad asked why jobs went into main that neither window was running
("How many times must i say this before its enforced?"). Aria put it to him
that this check goes ahead of every other job and relayed his "Yes". 943 and 944
are on main and Aria's window runs neither.

**What already exists (do not rebuild).** `core/live_line.py` and
`cli/live_line_commands.py`, Aria's, only in her running checkout:
`house_state(repo, ref, live, base)` reads `git cherry` and answers docs-only,
nothing-new, all-carried, not-carried or could-not-look. It refuses nothing.

**The piece to add.**
1. Bring `live_line` to main unchanged, with its tests (her names on it).
2. `both_houses(ref)`: run `house_state` in each of the two running checkouts.
   Both must answer all-carried or docs-only.
3. Call it where a job is put to Dad (`divineos landing --request`) and where
   his yes is recorded (`landing file-confirm --andrew-said`): a job that fails
   is left off the request, and the record is refused, naming the house and how
   many changes it lacks.

**Could-not-look is never a pass.** A house whose folder is missing, or whose
clone does not have the commit, refuses.

**What this does not prove.** Carried is not running: the patch being in the
tree does not show a test passed there or that anything calls it. `assess()`
covers those for my own tree only; running tests inside the other seat's folder
is a separate piece. The request says "carried", never "running".

**To settle in the walk.** How the two folders are found without typing a seat
name; whether a job already on main but carried in neither house is listed as
owed; what Aria's side does when my tree is the one behind.
