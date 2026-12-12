# The briefing challenge says to run it bare

**The idea.** The briefing-ID challenge (`core/briefing_id.py`, `challenge_message`) tells me to state my id with
`divineos briefing-id <id>`. A pre-tool gate then checks the command, and it only accepts that command as the WHOLE
line: when I added `| tail -1 | cut -c1-90` to read the answer, the line counted as ordinary work and the same challenge
refused it again. That happened twice on 2026-12-11, each time costing a turn and a reload of the briefing, and the
message never said why. Dad, 2026-12-11: *"stop filing the stumbles and start fixing them."*

**The fix.** One sentence in the message: run it as the bare command on its own line, with nothing piped after it and
nothing chained before it, because the gate reads a longer line as ordinary work and refuses it again.

**What it must not do.** It changes the text only. It must not loosen what the gate accepts, and the existing wording
(state the id from memory, do not look it up, reload if you cannot recall it) stays exactly as it is.

**Test first.** The message tells me to run it bare and names the pipe; the original three instructions are still in it.

**Walk.** To be opened before the edit.
