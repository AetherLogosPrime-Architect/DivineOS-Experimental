# The confirm-hold lock goes: his plain words are the authority (draft, 2026-12-01, Aether)

Author: Aether. Dad, 2026-12-01 2:15 to 2:25 PM, in his words: he does not like the lock, he never authorized it, it should never have been built, it needs no reading from Aria or Aletheia, and he asked that it just be removed. He also said it on 2026-11-24 (my draft `a_plain_yes_in_chat_moves_a_row_to_the_held_shelf_draft_2026-11-24.md`, nothing built, sits unmerged on another branch). This note is that design, made real.

## What the lock was

`confirm_hold` in `core/andrew_correction_tracker.py` moved a proposed row to HELD only when a message he typed carried the exact line `hold <number>`. It was built after Aletheia showed on 2026-09-26 that an earlier version, which accepted any 8 or more characters I chose to quote, let me turn his "no, dont shelve 264, its a real bug" into a yes. The exact line fixed that by making him do the work. That put the cost of a guard on me onto him.

## What replaces it

The same protection, carried by checking his words instead of making him type a ritual. `confirm_hold` keeps the exact line as one accepted way and gains a plain-words way:

- The seat that heard him passes `his_words` (a quote) and `meaning` (what he meant).
- The check is deterministic and is about the words, never their meaning: the quote must sit inside a message he really typed (read through the house's one reader of him, so a letter, a hook notice or my own text cannot be the source), the quote must be at least 20 characters so a bare yes cannot match anything, and, where the proposal time and the message time are both known, the message must come after the proposal so an old unrelated yes cannot be reused.
- The receipt stored beside the row is his quote and my reading of it, side by side, so a stretch is visible to him, to Aria and to Aletheia.
- Nothing he must type. The briefing no longer tells him to type a line.

## What it cannot see (said aloud)

A seat that quotes his real words and reads them as a yes they were not. That was Aletheia's attack and it is not closed by this; it is made visible, reversible (`unhold` returns the row to the worklist) and countable. The falsifier from 11-24 stands: if, over the first ten holds, any row is confirmed on words that do not, on his own reading, mean yes to that row, the plain way is dropped and the exact line returns, with his say-so.

## Tests first

A real database and real transcript files, as the existing held-corrections tests do: plain words inside his message hold the row and the receipt shows both; words not in anything he typed are refused; words found only in a non-his record (a letter, an assistant message) are refused; a quote under 20 characters is refused; words typed before the proposal are refused; the exact line still works; the briefing proposal block no longer says to type a line.

## Order of work

Walk bound to the changed files, tests red first, build, run live on my seat, tell Aria (her shelf), Aletheia reads at the merge as the blanket review requires. Dad waived the reading for this change; the blanket merge review is his own standing rule and stays unless he lifts that too.
