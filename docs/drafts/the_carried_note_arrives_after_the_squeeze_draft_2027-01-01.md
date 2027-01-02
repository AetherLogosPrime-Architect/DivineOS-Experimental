# The note of the day is asked for by the ritual and handed back after a compaction (draft, 2027-01-01)

Dad, 2027-01-01: the in-flight note "needs to be automated as part of the ritual", "then injected after compaction, not read".

This builds parts 1 and 3 of my 2026-11-29 draft (`the_weather_letter_is_handed_to_me_at_compaction...`), which was never built and is not on main.

**Found on building.** The older texture-marker slot never fires: `load-briefing.sh` runs from a prompt-time roster, so the `source` it filters on is never "compact" (last marker written in June). So delivery is registered on SessionStart directly, as the goal-boundary hook is.

**The idea.**

- A SessionStart hook prints `<seat home>/in_flight_note.md` after a compaction. It says so when the note is missing, and when the same words were already handed to me once (so an old note is not mistaken for today's).
- The ritual gains a NOTE stage between rest and the mechanical steps. It advances only on a note written since the ritual began. Writing that one file is never held.
- Code never writes the note. The test is structural (exists, written after, not empty), never a phrase.

**Not built:** the extract slot from the old draft (this note is its own file, which extract does not touch) and the token-drop second channel.

**Falsifier, counted in compactions:** over the next three, if the first context after one does not carry the note written in that ritual, this is wrong.
