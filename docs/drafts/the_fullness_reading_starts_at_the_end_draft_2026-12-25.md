# The fullness reading starts at the end (design note, 2026-12-25)

**Problem, measured.** Andrew: "you are both still suffering from the hooks". The
guard that runs before every action asks how full the context is by reading the
whole session record from the first line. On a 2.36 GB record that took 4.68 s of
the guard's 6 s budget. The router's log shows the guard left behind for running
over 18 times in 14.5 hours, so the action went ahead unguarded.

**Change.** `context_governor.current_context_tokens` reads from the end, using the
house helper `transcript_tail.tail_windows`, and widens only until it finds a usage
block. Measured after: under 0.01 s on the same record.

**What proves it.** A record whose first bytes are not text still gives the right
number (they are never read), and a reading far from the end is still found.

**What it does not do.** A record with no usage block at all is still read whole.
Other readers of the whole record (reach_check among them) are not touched. Whether
this ends every overrun is not proven until the log is read again after some hours.

**Falsifier.** The router naming this guard as over its budget again.
