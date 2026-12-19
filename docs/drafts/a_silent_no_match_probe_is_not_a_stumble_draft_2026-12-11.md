# A silent no-match probe is not a stumble

**The idea.** The reflection room lists "what stumbled this work turn" from the transcript and holds my reply until I
take each stumble up. It already skips a probe that answers no: a result that is exactly `Exit code 1`
(`src/divineos/core/reflection_room.py`). But the Bash tool adds the line `(Bash returned no output)` when a probe
prints nothing, so a silent `grep`, `git ls-remote` or `git diff --quiet` that answers no reads `Exit code 1`, a blank
line, and that notice, and the exact-match skip missed it. Three times on 2026-12-11 that held a reply and cost a
reflection note for an answer, not a fault. Dad, same morning: *"stop filing the stumbles and start fixing them lol"*.

**The fix.** Widen the skip by exactly one thing: `Exit code 1` followed only by blank space and the tool's own
no-output notice is still a probe that answered no. Anything with a real line of output after `Exit code 1` stays a
stumble: a refusal that prints a reason is not a probe.

**On the rule against text matching (Aether's cold read, 2026-12-11).** This is a pattern, and the house bans patterns that judge. It matches the harness's own fixed words, not anything I wrote, and it only widens a skip, so it can let a probe pass without a note and can never block, hold or judge anything. A text match that only ever shortens what is filed is a recall help, not enforcement.

**What it must not do.** It must not skip exit 2 or higher, exit 1 with any printed text, or an error that is not
`Exit code 1`. It is a recognised shape of the harness's own words, not a list of commands.

**Test first.** A silent exit 1 (both layouts) reads no stumble; an exit 1 that printed a blocked-briefing line still
reads one stumble. Red on main's code, green after the one-line widening.

**Walk.** walk-f90d138b2739, eight lenses, closed.

**What the walk on the finished piece found (2026-12-12, Aria, walk-bf8067ca275d, nine lenses).** I checked the piece against the real record and not my memory of it.
- *The two layouts are real.* In the transcript of the session that built the last pieces, the notice appears in both layouts the tests use, 15 results each.
- *Only the Bash wording is known.* The PowerShell tool's equivalent notice never appears in a real result there, only in my own writing about it. So a silent exit 1 through PowerShell is still listed as a stumble: a miss shows, it never hides.
- *The skip answers an easier question than the one it is for.* The question is "did this command fail for a reason worth a note?"; the skip answers "does the output hold a printed reason?". Those are the same only if every silent exit 1 is a probe. Measured on that session's real results: two silent exit-1 results, one a probe (`git show | grep`), one a WRITE (a reflection note whose output my own `grep` filtered away, so whether it filed cannot be read from the record). The widened skip hides both. The base rate in the sample above (6 of about 900) is small, and this is the same trade the bare `Exit code 1` skip already made.
- *Why I did not make the skip judge commands:* that is the forbidden shape (a pattern that decides). What closes the gap is making the hiding visible and countable, the way the sibling piece (a failing test run excused by a later passing run) prints "N failing test run(s) ... are not listed". **Owed, not built here** because it touches the same held-reply lines as that piece and the two would collide: one count line for results the room skipped, so a silent write that went missing can be argued with. Build it after the sibling is in.
