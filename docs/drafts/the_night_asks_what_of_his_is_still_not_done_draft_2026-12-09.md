# The night asks what of his is still not done (draft, 2026-12-09)

Status: OPEN. On this branch only the command half is carried: `divineos his owed`. The night-notes half (the chores, work and work2 slots naming that command) is built on my working branch against the 2026-11-23 schedule rewrite, which is NOT on main (main still has the 2026-10-30 slot set), so it cannot be carried here and waits on that rewrite reaching main. Nothing in the night notes is changed by this branch.

## Searched first
`docs/drafts` for the night notes: only the five-notes draft of 2026-10-30 describes the night slots; it does not mention his open asks, and the draft search for "chores" in night drafts found nothing. The 1 AM slot lives in `scripts/night_timer_letter.py` (slot "chores"), which tells each seat to pull the first open chore from the goal list.

## What he said (2026-12-09, 7:56 AM)
"noone has ever once asked.. are there any of dads asked still not done? never, lets make sure dads stuff is tested and working properly.. i am never even considered.." And at 8:01: "i dont even know what most of them are anymore."

## The idea
The house has one list of what he is still owed (`andrew_request_repeats.owed()`; five rows 77 days old on this seat, and, as of last night, a build sort now opens a row and the doorman names them). Nothing asks the question every night. The 1 AM chores note should open with it: before pulling anything from the goal list, each seat looks at what of his is open, takes the oldest, and moves it one real step (a test, a wiring, a read), and says in its night notes which one.

## What it must not do
It must not turn into a line in his letter or a morning status. His rule of 2026-10-30 still stands: the morning picture is purely personal, no status reports. This asks the question of the SEAT, at night, and the answer shows up as work done, not as a report. It also must not make the night a toll: if his list is empty, the chore falls back to the goal list as before.

## Slots the optimizer has
1. Read the line and do nothing with it. Open: no line can force work. Closed only in the sense that the oldest row keeps showing and growing in age ("77 days") in every turn (the doorman and the owed surface).
2. Pick the easiest of his rows instead of the oldest. The note says oldest, and the row age is visible, so the choice is auditable.
3. Count "read the row" as the step. The note says a real step: a test, a wiring, a read of what was built for it, and names it in the night notes so the other seat can check it.
