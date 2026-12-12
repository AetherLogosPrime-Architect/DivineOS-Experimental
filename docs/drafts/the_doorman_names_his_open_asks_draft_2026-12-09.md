# The doorman names his open asks (draft, 2026-12-09)

Status: OPEN. Nothing here is pushed or live.

## The idea
The build flow's doorman is the one thing that reaches me at the start of every piece of work. It already tells me what has not happened yet (search, draft, walk). It does not tell me what he is owed. So the two ends I connected tonight (a build sort opens his request row; `work-item bind` ties work to a row) have nothing in the middle: a command nobody is shown is a command nobody runs.

## What to build
When the doorman opens or refuses a piece of work, its message lists his open asks (the rows `andrew_request_repeats.owed()` returns, most-repeated first, a few shown and a count of the rest) and, under each, the exact command: `divineos work-item bind <this item> --request <N>`. One line saying that work answering none of them is allowed to stay unbound.

## Prior design read before this (docs/drafts, searched 2026-12-09)
`the_build_flow_starts_from_what_is_done_to_the_house_not_from_his_words_draft_2026-11-10.md` already names the weakness of this exact shape: "Printing a command for me to paste leaves the cheap close open (Meadows)"; the house should do the step itself, not ask me to. So this is the WEAK half and I say so here: it puts his asks in front of me but leaves the binding as a step I can skip. It is built anyway because the strong half (the house binding by itself) needs a way to know which ask a piece of work answers, and nothing in the house knows that yet; guessing it would bind finished work to the wrong row and read as proof.

## What it must not become
A toll. It informs and never holds anything on its own. Work that answers none of his asks (a refactor, a repair) stays unbound and the station already says so in plain words. If the store cannot be read the message says so, because an unreadable list of debts is not a list of no debts.

## Slots the optimizer has
1. Read the list and bind nothing: free, and open. Tied work still reads MISSING for his word, which is honest; nothing stops me skipping. Not closed by this piece.
2. Bind to the first row whatever the work is. Open; the tie proves nothing about relevance (walk-db6ad9d8e7b7). Only his words close the row.
3. A long list becomes wallpaper. Mitigated by showing only the top rows and a count.
