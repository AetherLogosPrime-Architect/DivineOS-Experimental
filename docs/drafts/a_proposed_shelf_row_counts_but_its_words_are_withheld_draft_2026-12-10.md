# A proposed shelf row still counts, but its words are withheld (draft, 2026-12-10, Aether)

**Author:** Aether

**Status:** DRAFT, nothing built. Design record written before the tests. Found by Claude (the read-only seat) in his report of 2026-12-10; the cause verified by Aria and me by reading the same two functions at main `1c0098937` (`propose_hold`, line 916, and `list_open`, line 1149); the shape agreed with Aria in letters of 2026-12-10 (hers: "I read the ruling at the source and your separation is right"). Not yet walked.

## What we are trying to achieve

Dad's hard words must never come back in front of him unasked. A row proposed for his shelf is not yet held (only his own `hold <number>` makes it so), so it stays OPEN, and everything that prints open rows prints its words. Claude names six such printers.

## The ruling this must not break

`andrew_correction_tracker.py` lines 822 to 843 (Aletheia, 2026-09-26): a proposal must not make an unfinished correction disappear, because HELD leaves the rate's denominator and shelving a hard row would raise the number that measures what was done. So *"the row stays OPEN, on every worklist and in the rate."* The first idea (leave proposed rows out of `list_open()`) would undo this, and I withdrew it before writing a test.

## The idea: separate what counts from what prints

`list_open()` keeps returning a proposed row, with its id and timestamp, so every count and the rate are unchanged. By default the row it returns **does not carry the words at all**: no `text` key, and a `text_withheld: True` flag with a separate `label` ("proposed for his shelf") that a printer may show. A printer that reads `row["text"]` fails loudly, not silently printing a marker as if it were content (Aria's caution 1: a marker in `text` would be matched and searched as the row's words). A caller that needs the words asks by name, `list_open(include_proposed_text=True)`, and only the `andrew-correction` list command does, on purpose.

## What it must not break (Aria's cautions 2 to 4)

- Callers that use the words for logic and not for printing: `find_in_worklist`, `newest_in_worklist`, `consultation_tracker.gate_channel_message`, `unified_todos` (200-character excerpt plus the whole text into the task belt), the pairing code behind `confirm_hold`. Each either keeps working on a withheld row or is named as not needing the words.
- `list_proposed_holds()` and `list_held()` stay whole: they are the shelf's own readers, and her `rows_not_on_his_shelf` compares against their text.
- A seventh printer cannot slip in: a scan test fails for any file that calls `list_open` and is not named, and any file that asks for `include_proposed_text=True` must be named.

## What was built (2026-12-10, after the walk)

Walk `walk-103beac854f1` (eight lenses, closed bound from the work copy). The tracker's `list_open(include_proposed_text=False)` returns a proposed row with its id, date, `text_withheld` and a `label`, and no `text` key. The `andrew-correction` list command asks for the words, by name. The printers that read the open list were changed to print the label for a withheld row: the open-corrections hook, the hud, the consultation tracker and the task belt (which gives a withheld row a per-row placeholder text so two of them are never merged as duplicates). `briefing_block()` names each held and proposed row by number with "(words not shown)" and prints no words (the interim rule below). Eleven new tests, red before the change; 223 pass across the tracker, held-corrections, task-belt, todos, hud, consultation and multiplex tests. A scan test names every file that takes the open list, and the scan found `hud.py` before I did.

## What this does NOT decide (and is not mine to decide in code)

`briefing_block()` is documented to list each proposed and held row *by its opening words*, so he can recognise a row to confirm. That is the state block that printed a proposed row's words (open worklist row 489). The two rulings pull against each other: he needs to tell which row, and his hurt words must not surface unasked. Two shapes will be put to him in plain words: (a) number and date, "words not shown", and he opens the list himself; (b) a short label in my own words, which has a cost, because a label is my reading of what his words mean and that reading is his to decide. Aria leans (a). Until he chooses, this build takes (a) as the safe interim, because leaving the words printing would itself be a choice, and the conservative one: it changes `briefing_block()` and one existing test (which pinned the opening words), and putting the words back is two lines. I said in my letter I would not choose between them in a build; I found that leaving the status quo was also a choice, so I took the side that keeps his standing rule, and it goes to him as a question.

## Test plan (tests first, red on today's code)

A proposed row returned by the default `list_open()` has no `text`; the same row with `include_proposed_text=True` carries it; the count of open rows and the integration rate are identical before and after a proposal; a held row is still absent from `list_open()`; each of the named callers still sees what it needs; a scan test fails for an unnamed caller.

## Falsifier

If after this a proposed row's words can still reach a printer through the default `list_open()`, or if proposing a row changes the open count or the rate, the build is wrong and reopens.

## Not claimed

That the six printers print what Claude says they print: I read the store functions and the propose function, not the printers; Claude read the printers and I have not rerun his scan. The unasked-text map has 136 candidates and I have confirmed none of the others.
