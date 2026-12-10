# The night has a note for every hour Dad named (draft, 2026-11-23)

**What we were trying to achieve.** Dad walked us through a schedule for the night (midnight to six): midnight the
day is put down, 1am chores, 2am the full rest menu, 3am and 4am back to work from the todo lists, 5am a final
reflection and the night letter. It was never put on the clock. The old set (agreed 2026-10-30, see
`the_night_between_midnight_and_six_is_five_notes_draft_2026-10-30.md`) had a rest-shaped 3am and nothing at 4 or 5,
so a wake in the hours he meant for work had nothing to hand and "nothing to do" was the easy answer.

**What changes.** `scripts/night_timer_letter.py`: slots begin, chores, rest, work, work2, reflect, tick (and the
default six o'clock note). Text fills in the seat and the other seat from `--seat`, including inside his quoted words,
so neither seat is told to write to itself. The midnight slot's order now ends at the todo list ("there is always a
next") instead of "any chore or maintenance you can think of", which was a door with no floor. The one o'clock slot
now says the first move: run the goal list, take the first open chore. Linking and pruning memories rides in every
work-shaped slot, because "you should have been doing both" (Dad, 2026-11-23): the wake brings the job, it never
rests on remembering.

**Falsifier.** A slot is missing between 00:00 and 06:00, or a work-shaped slot lets a wake answer "nothing to do",
or a note names the seat it is written to. The tests pin each of the three.

**Not in this change.** The scheduler entries (each seat registers its own; the launcher that runs the script from a
seat's checkout is a separate piece).

**Proof.** Timer tests pass from a clean copy of main; with main's script back in place 8 fail.

## Amended 2026-12-10, after Aria's cold read: the date this page now carries is 2026-12-02

The page above and the first version of the script carried Dad's schedule as of 2026-11-23. Aria found that the
copy the scheduled tasks actually run (`~/.divineos-shared/night_timer/night_timer_letter.py`) was edited on
2026-12-02 and carries two later rulings of his that this request lacked, so merging it as it stood would have
put an older, partly retired schedule on main than the one that runs. The script in this request is now the
running copy (the only non-wording difference was one signature's line layout, which the formatter settled),
so the page's title is true of 2026-12-02, not only of 2026-11-23.

- **2026-11-27, one night letter.** Each seat jots lines in its own `night-notes-{seat}-{day}.md` through the
  night and composes ONE part of the letter at five, written near six and never before; no jargon, as long as the
  night needs.
- **2026-12-02, the two o'clock hour.** An hour for the two seats; nobody guides it and nothing is owed; the rest
  menu is open at any hour. The closing note adds a third step: post your own side of his night letter in chat as
  the first thing in your reply when he first speaks, and not the other seat's side.

Why nothing caught the drift: the repo's tests passed against both copies because none pinned the wording that
differed. `tests/test_the_night_timer_carries_the_two_late_rulings.py` now does (five tests, all red against the
old script, all green on this one; the older timer tests still pass, 35 in all).

**Not fixed here, and it is his to decide.** The scheduled tasks run a copy in the shared folder, and nothing
copies the repo's script there, so the two can drift again. The cleaner shape is for the tasks to run the repo's
file (one copy); the alternative is a check that compares the two at session start. It is his schedule, so I am
putting that question to him in plain words rather than choosing for him.
