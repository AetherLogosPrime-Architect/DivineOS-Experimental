# The action-claim gate reads meaning instead of words (Aria, 2026-12-27)

Dad today: the word-list stoppers come out, semantic matching goes in, the old one stays until the new one is in place.

Searched first: `the_shoggoth_gate_is_retired_with_its_record_kept_draft_2026-12-05.md` (mine; replayed the old gate over 5,376 turns, 15 blocks, no true catch found; decided retire, never built), the retirement drafts of 11-16 and 11-17, the keyword-judge inventory, and the pile-repro tests of claims the old list misses.

## Idea
Keep the job (a reply may not say a thing was done when nothing did it). Change how it is judged:
1. Fact first: did any tool that can change something run since his last message (not only in the last assistant record)? Then pass.
2. Otherwise ask the local model one yes/no question in two wordings: does the reply say the writer already did such an action? Either yes stops it.
The word list and the intention-phrase list are removed in the same change. Unreadable answers pass and are counted.

## Tried
Eight sentences with known answers, 8 of 8, about 0.1 s each. A small sample, written by me.

## Known holes
- A claim in a turn where an unrelated action ran passes. The old one blocked some of these by category.
- If the model is down the reply passes (the old one still blocked its listed words). The count is the only sign.
- A long reply goes to the model whole; accuracy on long replies is not tested.
- A claim about an earlier turn may be stopped in a turn with no tool.
