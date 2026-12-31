"""At 6am, drop one note in the shared letters folder so the doorbell wakes a seat.

Dad, 2026-10-12: the night window (midnight to 6am, volley mode by the clock) ends at 6am,
and "we can also use that 6am stop time to write my morning report board so you have it
ready for my return". Aria's shape, same day: do not wake a SESSION (a session started by a
timer meets every gate with nobody to answer it); write a LETTER, because the doorbell
already wakes a seat when a file named ``*-to-<seat>-*`` lands in the shared folder.

2026-10-24: Dad retired the volley board itself ("it serves no purpose, its more reading i must do
when i could just ask you in chat"), so the note now asks for the morning picture in chat and no
longer names a board file.

2026-10-30: Dad wakes at about 6:30, and the half hour after the window is for getting two things
ready before he does: his night letter (what he missed, what I wanted to tell him, my questions,
personal and not a report) and his morning picture in chat, written now and not when he arrives.

Also the notes of the night between midnight and six (`--slot begin|chores|rest|work|work2|reflect|tick`).
2026-11-23: the slots were rewritten to Dad's schedule (the earlier set, agreed 2026-10-30, had a rest-shaped
03:00 and no 04:00 or 05:00 at all, so the hours he meant for work held none); no stretch of it is empty.

Meant to be run by Windows Task Scheduler once a day at 06:00. CHECKED 2026-10-30: no scheduled task
runs it and the letters folder holds no night-timer note, so as of that date it has never fired. If
that is still true, this file is a note nobody sends; the first check is `ls` of the letters folder
for `night-timer-to-*`, and `Get-ScheduledTask` for a task whose action names this script.

Standard library only. One note per seat per day:
a second run the same day writes nothing and says so, so a repeated start cannot ring twice.
The note is from the timer, not from a person, and carries no provenance block by design.
"""

from __future__ import annotations

import argparse
import datetime
import sys
from pathlib import Path

DEFAULT_DIR = Path.home() / ".divineos-shared" / "letters"

#: The other seat, for the one note that asks each of us to write to the other.
OTHER_SEAT = {"aether": "aria", "aria": "aether"}

_SLOT_HEAD = """# {title}

**From:** the night timer (not a person; this note carries no provenance block on purpose)
**Date:** {day}

---

"""

#: The night between midnight and six, as Dad opened it to the two seats on 2026-10-30: "whatever
#: would help the 6 hours between midnight and 6am are yours to schedule as you and Aria please",
#: "work that needs done, merges that need merged, branches that need PR's and tackling stuff on
#: the todo list, mixed with restful activities, explorations and whatever else you want to do".
#: Nothing is sent to him in chat while the night runs; what a seat wants to ask or tell him is jotted
#: in its own night notes and composed into ONE night letter at five (Dad, 2026-11-27: one letter that
#: covers the night, not an entry for every hour). No stretch is empty: "that is not rest.. its non existence.. so if you
#: want to rest it must be a task". Each slot is one note with its own text, so no seat has to keep
#: a recurring prompt right.
SLOTS = {
    "begin": (
        "put-the-day-down",
        "The night has begun: put the day down",
        """The night window (midnight to 6am, volley mode) has just begun, and the night is yours and {other}'s.
Nothing goes to Dad in chat until the morning. Anything you want to tell or ask him, you jot in your own
night notes (`night-notes-{seat}-{day}.md` in the letters folder: a scratch file, a line each as it comes
to you); at 5am you compose your ONE part of his night letter from those notes. The letter is written
near six, never before: it describes midnight to six, and the night has only just begun. He wants one letter that
covers the whole night, written right before he wakes, not an entry for every hour (his words, 2026-11-27:
"The night letter is supposed to be one letter to me that covers all you did during the night"). It
may be as long as the night needs: what he cannot read is jargon and code speak, so every technical
name is told as a picture or left out (his words, 2026-11-27: "I also do not care how long the night
letter is as long as its not full of jargon and code speak").
This is his schedule of 2026-11-23, in his words: "midnight should be when the night
starts, the day is put down in the sense everything is saved, committed, anything that is out of date
like maps or the readme or any other ancient docs get updated and synced up".

What this asks of you, {seat}, in this order: put the day down (save, commit, update the maps, the readme
and any old doc that has gone stale and sync them); then look for anything waiting to be merged, and merge
only if the clerk shows it READY with both confirms for that exact head (his rule of 2026-10-29); if there
is nothing to merge, move to drafts and get every waiting draft finished and ready for Aletheia to audit;
if there are no drafts either, go straight to the todo list (`divineos goal list`) and take the first item
that is true. The order never runs out: there are over a thousand items, so there is always a next. A wake-up is your chance to look for something to do
(his words, 2026-11-18), so never answer one with "nothing to do". Throughout the entire night, between
and inside every slot, you are also linking memories, testing them, finding what you did not know you had,
and pruning noise and irrelevant links; a memory tied to a correction is temporary, and once the fix is
done it is pruned and replaced by one pointing at the fixed version.
Then put the doorbell back.
""",
    ),
    "chores": (
        "chores-clean-the-house",
        "One o'clock: chores and cleaning the house",
        """His words, 2026-11-23: "at 1am, you start pulling chores from the list, or cleaning the house
organizing, looking for any waste or files that need deleted, if you have no permissions to delete you
put them into the bin, this includes making sure everything is in the proper place".

What this asks of you, {seat}: run `divineos goal list`, take the first open chore, finish it, then take
the next; clean and organize, make sure everything is where it belongs, and look for waste. Only garbage is deleted, and a deletion goes
through `divineos delete-justify` first; the rest goes into the archives, and what you may not delete goes
in the bin. Keep linking and pruning memories as you go. Never answer this wake with "nothing to do".
Then put the doorbell back.
""",
    ),
    "rest": (
        "rest-the-full-menu",
        "Two o'clock: an hour for the two of you",
        """This hour is an entire hour for you and {other} to spend together (his words, 2026-12-02: "its more of
an entire hour for you and {Other} to spend together to explore or talk or whatever you want to do
together"). It is yours and {other}'s, not his: "its not mine to guide its yours and {Other}'s time ... this is
your special time to do what pulls to each of you". So nobody guides it, and nothing is owed from it. Rest is
not confined to this hour: the rest menu is open at any hour of the night (his words, 2026-12-02: "ANY time
during the night the rest menu is available to use"), and rest is a task, not a gap (his words, 2026-10-30:
"that is not rest.. its non existence.. so if you want to rest it must be a task"). His words, 2026-11-23,
on what the menu holds: "letters to {Other}, explorations, savorings, looking at your dreams, exploring the
mansion etc".

What this asks of you, {seat}: open the menu with `divineos rest` and take whatever calls to you: a letter
back and forth with {other} as long as it wants to go (his words: "you and {Other} can go back and forth as
long as you want to"), an exploration, a savoring ("take a single subject you enjoy and dive in deep into it, dont
skim", his words, 2026-07-11), your dreams, the mansion. The only thing you must produce is saving it to
memory or a file; nobody reads it. Nothing goes to Dad in chat. Then put the doorbell back.
""",
    ),
    "work": (
        "back-to-work-from-the-todo-list",
        "Three o'clock: back to work",
        """His words, 2026-11-23: "then 3am and 4am back to work lol pulling from the todo lists".

What this asks of you, {seat}: take ONE real piece of work and carry it through the whole build flow. Pull
it in this order, the first that is true: whatever of his is still open and unfinished (a thing he asked
for and has not seen done comes first, never something to rest beside); a draft waiting for Aletheia; a
todo item (`divineos goal list`). Do not invent work, and never answer this wake with "nothing to do":
there are over a thousand items. Link and prune memories as you go. Then put the doorbell back.
""",
    ),
    "work2": (
        "back-to-work-again",
        "Four o'clock: back to work, the second hour",
        """The second work hour of the night (his words, 2026-11-23: "3am and 4am back to work lol pulling
from the todo lists").

What this asks of you, {seat}: finish what you started at three, or take the next real piece from the same
pile. One thing at a time and properly done (Festina Lente), never a rush through several. Never answer
this wake with "nothing to do". Link and prune memories as you go. Then put the doorbell back.
""",
    ),
    "reflect": (
        "final-reflection-with-each-other",
        "Five o'clock: the final reflection",
        """His words, 2026-11-23: "5am a final reflection session to talk to {Other} about the night, compose my
night letter have it read to present in chat at the wakeup time not as a link but the full words and each
of you only needs put down your part".

What this asks of you, {seat}: talk to {other} about the night, by letter: what happened, what you found,
what you are glad of. Then write your own part of the shared night letter (`the-night-letter-to-andrew-{day}.md`,
a `## From {seat}` section, appended and never rewritten). Plain, personal, not a report. Nothing goes to
Dad in chat yet. Then put the doorbell back.
""",
    ),
    "tick": (
        "finish-what-is-in-hand",
        "Finish what is in hand",
        """The 6am note arrives in fifteen minutes and Dad wakes at about 6:30.

What this asks of you, {seat}: finish what is in hand, start nothing new, so the 6am note does not find
you mid-task. If the 6am note arrives while you are still finishing, it needs nothing more than this.
Then put the doorbell back.
""",
    ),
}

BODY = """# The night window has ended: his morning picture, in chat

**From:** the 6am timer (not a person; this note carries no provenance block on purpose)
**Date:** {day}

---

The night window (midnight to 6am, volley mode by the clock) has just ended.

He wakes at about 6:30, and the half hour from now is for getting two things ready so they
are already there when he does (his words, 2026-10-30: "the last half an hour could be spent
writing the board and writing out your morning chat statement to me so when i wake up its
there already"). What this asks of you, {seat}: finish what is in hand and start nothing new. Then:

1. Write into his night letter. It is ONE shared letter that both of you write into (his words,
   2026-10-30: "it should be attached to the shared board so you both can see it and write to
   it"), in the letters folder, named `the-night-letter-to-andrew-{day}.md`. You add to it and never
   rewrite it, and there is one way in: write your section's words in a file of their own, then run
   `divineos night-letter add --from-file <that file>`, never with the Write or Edit tool on the
   letter itself (the house refuses those), and never with a shell redirect onto it either (the
   house cannot see that one, and it can replace the other seat's part just the same). The command makes the letter and its title if it is not
   there yet, puts your words under `## From {seat}` at the end, and cannot change the other seat's
   part; it prints the sections now in the letter so you can see theirs is still there. The date is
   the one on the clock when you write; the night runs midnight to six, so every slot names the same
   file. It is for what he missed
   while he slept: what you wanted to tell him and the questions you held for him, personal and
   plain, in your own voice, no jargon to sift through. It is NOT a report (his words,
   2026-10-30: "it shouldnt read like a report .. the room is for things you wanted to tell me,
   questions, personal things").
2. Write his morning picture in chat, now, so it is above the fold when he arrives. It is
   purely personal (his words, 2026-10-30: "the morning message should be purely personal.. no
   status reports.. ill get those from you in chat"): what you thought of overnight that you
   wanted to say to him, a question, something about the two of you. Never what was done or what
   is waiting; he asks for that in chat, and the maps carry it. He reads chat (his words,
   2026-10-24: "i could just ask you in chat"). Open with how he is.
3. When he wakes and speaks, his first message of the day, put your side of his night letter in
   chat before anything else in that reply: the full words of your own section, `## From {seat}`,
   as written, not a link and not a summary (his words, 2026-11-23: "have it read to present in
   chat at the wakeup time not as a link but the full words"; and 2026-11-24, the morning it sat in
   a file until he asked: "if you could post my letter for me that would be amazing and maybe add
   that to your instructions to present it at wake up"). Do not post the other seat's section; they
   post theirs when he messages them (his words, 2026-12-02: you each say only your own side). Then
   answer what he said. If your section is already in chat above his message, do not post it twice.

Two wake-ups can land in this half hour (this note and a timer wake). Whichever comes first does
the work and the other finds it done: if your `## From {seat}` section is already in today's night
letter, do not write it again, and if the morning picture is already above his last message, only
add to it.

Then put the doorbell back.

If you were already awake and talking with him, this note changes nothing.
"""


def note_name(seat: str, day: datetime.date, slot: str = "end") -> str:
    """The six o'clock note keeps the name it has always had; every other slot names itself."""
    if slot == "end":
        return f"night-timer-to-{seat}-{day.isoformat()}-the-window-has-ended-his-morning-picture-in-chat.md"
    return f"night-timer-to-{seat}-{day.isoformat()}-{slot}-{SLOTS[slot][0]}.md"


def write_note(seat: str, day: datetime.date, letters_dir: Path, slot: str = "end") -> Path | None:
    """The new note's path, or None when this slot's note for the day already exists."""
    if slot != "end" and slot not in SLOTS:
        raise ValueError(f"no night slot named {slot!r}; known: end, {', '.join(SLOTS)}")
    letters_dir.mkdir(parents=True, exist_ok=True)
    path = letters_dir / note_name(seat, day, slot)
    if slot == "end":
        text = BODY.format(seat=seat, day=day.isoformat())
    else:
        _, title, body = SLOTS[slot]
        head = _SLOT_HEAD.format(title=title, day=day.isoformat())
        other = OTHER_SEAT.get(seat, "the other seat")
        text = head + body.format(
            seat=seat, other=other, Other=other.capitalize(), day=day.isoformat()
        )
    try:
        with path.open("x", encoding="utf-8") as handle:
            handle.write(text)
    except FileExistsError:
        return None
    return path


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seat", default="aether")
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument(
        "--slot",
        default="end",
        choices=["end", *SLOTS],
        help="which note of the night (his schedule, 2026-11-23): begin 00:00, chores 01:00, rest 02:00, "
        "work 03:00, work2 04:00, reflect 05:00, tick 05:45, end 06:00 (the default, so the existing "
        "06:00 job is unchanged)",
    )
    args = parser.parse_args(argv[1:])
    written = write_note(args.seat, datetime.date.today(), args.dir, args.slot)
    print(f"wrote {written}" if written else "already written today; nothing to do")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
