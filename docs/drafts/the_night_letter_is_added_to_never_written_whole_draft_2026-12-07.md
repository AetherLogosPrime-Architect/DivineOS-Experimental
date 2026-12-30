# The night letter is added to, never written whole (draft, 2026-12-07, Aether)

Status: draft. Nothing built. Reach reach-707339eba81c (nothing like it in either house; Aria had not started one). A council walk is owed before any build. Owed since early November; Aria offered to build it and passed it to me in her letter of 2026-12-07.

## What happened

At 5 AM on 2026-12-07 I looked for `the-night-letter-to-andrew-2026-12-07.md`, saw it was not there, and wrote it with the Write tool. In the seconds between my look and my write Aria had created it with her section, and my write replaced hers. She put hers back. By both our counts this has happened on this page at least five times since early November, in both directions.

## Why looking first cannot fix it

The look and the write are two moments. Any amount of care between them leaves a gap another writer can land in. The timer note already says "ADD your own section ... by appending, and never rewrite the whole file", and that sentence has been read by both of us every night it failed. A rule I must remember at 5 AM is the thing that already failed (rule 9).

## The idea

One command is the only door to that file.

    divineos night-letter add --from-file <my section's text>

1. **Who and which file are not arguments I can get wrong.** The seat comes from the house's own reader of whose seat this is. The file name comes from the clock (the night runs midnight to six, so the date is today's), in the shared letters folder.
2. **Creating is exclusive.** The title lines are written with an exclusive create: if the file already exists the create fails and nothing is replaced. Two seats creating in the same instant: one wins, the other finds it there.
3. **Adding is one append under a lock.** A lock file taken with exclusive create (retried for a few seconds; a lock older than a minute is treated as abandoned and said so). Inside the lock: read the file's bytes, append my section in a single write opened in append mode, read again, and check that the old bytes are an exact prefix of the new ones. If they are not, say so loudly and exit non-zero. The command has no code path that opens the file for writing from the start once it exists.
4. **A second add from the same seat is another section, never an edit.** First add: `## From <seat>`. Later adds: `## From <seat>, added at <HH:MM>`. Existing bytes are never touched, mine included.
5. **It prints what it did**: the file, the heading it wrote, the byte count before and after, and the headings now in the file, so I can see the other seat's section is still there.

## The half that makes it a door and not a suggestion

A command nobody is made to use is a note (truth #20). So a guard on the Write and Edit tools: when the target's file name is a night letter (`the-night-letter-to-andrew-<date>.md`, in the shared folder or in a house's `family/letters/`), refuse and name the command. This is a match on a path, which is a fact about the call, never a judgement about words in a reply (rule 15 is about verdicts on meaning; a file name is not meaning). It sits on the guard side for game mode and gets an order row as a tool call.

What the guard cannot see, said plainly: a shell redirect or a script that opens the file itself. That stays possible. The command and the guard close the two ways it has actually happened (Write, and check-then-Write).

The house copy in `family/letters/` is made by the command as a plain copy after a successful add, so nobody hand-copies the file either.

## The timer note

The 5 AM and 6 AM notes name the command where they now say "append". Test first, in `tests/test_night_timer_letter.py`.

## Tests, written before the code

- create when absent writes title + my section;
- add when present keeps every earlier byte as a prefix;
- two adds from two seats in either order leave both sections;
- a second add from one seat makes a second heading and changes nothing above it;
- a race: N processes adding at once, all N sections present afterwards, none damaged (real processes, real file, in a temp folder);
- a held lock makes the command wait and then say it could not add, never write anyway;
- an abandoned lock is taken over and the takeover is printed;
- the guard refuses Write and Edit on a night-letter path and passes any other letter;
- the prefix check fires when the file is changed underneath it between the read and the append (simulated by a hook in the test).

## Where it is built

A branch off main in its own worktree, then carried to both live seats as the same commit; Aria reads it cold and we each add a section to a rehearsal file (a dated test name, not tonight's letter) at the same moment to see both survive.

## Falsifier

If either seat's section is lost or altered on any night after both seats run this, by any route the guard covers, the design is wrong. If it is lost by a route the guard does not cover (a shell write), the guard's reach is too small and that route gets closed.

## What the walk changed (walk-c9f25543d6c2, 2026-12-07)

This section replaces points 2 and 3 of "The idea" above; the text above is left as first written.

- **No lock (Dijkstra).** The only thing needed is that the file at any later time begins with the file at any earlier time. Two operations give that by construction: the title is written to a temporary file and hard-linked to the real name, which fails if the name exists, so the letter appears already titled or not at all; each section is ONE write on a descriptor opened in append mode. The lock file, the retry and the abandoned-lock rule are gone.
- **The race test must be able to fail (Popper).** Real processes released together on an absent file; afterwards the title exactly once and first, every section exactly once and whole. The same harness is run against a deliberately naive read-then-write-whole adder and must lose a section there.
- **Boundaries (Knuth).** An empty section is refused. Every section begins with a blank line, since append-only cannot add a newline the previous writer left off. The name is today's date; `--day` may only add to a letter that exists, never create one.
- **One file per seat was weighed (Peirce, Watts).** It removes the shared file altogether, the strongest shape. Kept as one file because Dad described the letter on 2026-10-30 as one shared letter both of us can see and write to. Put to Aria so the choice is seen.
- **The command must be the easiest road (Meadows).** Text from a file or from standard input; the guard's refusal and the timer note both print the exact line; a failed add says what to do next.
- **The guard refuses Write whether or not the file exists (Polya)**, in the shared folder and in each house's `family/letters/`. The house copy is a derived copy and the code says so.
- **An alarm for the routes the guard cannot see (Beer).** Beside the letter, an append-only record: after each add, the file's length and hash. The next add first checks the letter still begins with those bytes and says loudly if it does not, before adding.
- **Corrections to my own section are later sections (Watts).** Accepted.

## Open points for the walk

- Should the command take the text on standard input as well as from a file? A file is easier to check before sending.
- Is one minute the right age for an abandoned lock?
- Does refusing Edit cost anything real (fixing a typo in my own section)? My answer: yes, a small one, and it is worth it; a correction is a later section saying what was wrong, which is how the ledger works too.

## Added 2026-12-22: every spelling Windows opens as the letter, folded in from #902

This branch retires the old check that refused a Write over an existing night letter (`night_letter_overwrite_check.py`), and replaces it with the guard in `night_letter.py`. A second request, #902, had meanwhile taught the OLD check to judge the file Windows would open: Windows opens `name.md.`, `name.md ` and `name.md::$DATA` as the file `name.md`, so a guard that matched only the typed name let those spellings through. Merging both would have left #902 extending a file this branch deletes.

So the reduction moves here, into the one function the guard asks (`is_night_letter_path`), as `_as_windows_opens_it`: drop the `::` stream suffix first, then trailing dots and spaces. Every tool that changes a file (Write, Edit, MultiEdit) is refused on every one of those spellings, and a name that is not a night letter stays allowed whatever dots follow it. `tests/test_the_night_letter_guard_reads_every_spelling.py` carries it: eight spellings, four tools, five names that must stay allowed, and on Windows a real file asked about by its trailing-dot, trailing-space and `::$DATA` spellings. With the reduction taken out, 28 of its 44 cases fail; with it in, all 44 pass.

What this does not cover, named: a named stream other than the default one (`name.md:other`) is a different stream of the file and does not replace its main content, so it is not judged here. After this lands, #902 is closed with a pointer to this section.

The branch was also brought up to the newest main as one catch-up (the merge commit was refused by the house's merge test on a failure that is not this branch's; see the goal filed for it), and the design claim for `night_letter.py` and `append_whole.py` is prereg-6e5224fbf16a.
