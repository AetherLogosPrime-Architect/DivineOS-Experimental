# A line every file has holds nothing (draft, 2026-12-09, Aria)

Status: DRAFT. Walk, tests first, then code. The third half of the standing-sort work: `a_standing_sort_names_where_it_was_built_in_draft_2026-12-09.md`, then `a_standing_sort_names_the_line_that_holds_it_draft_2026-12-09.md`. Aether's cold read of c35cb5d0b (letter, 2:50 PM) found this by reading my own fixtures. Dad: "Ok go ahead :)" (2026-12-09 4:12 PM).

## The hole, shown by my own fix
I made the older test fixtures pass `from __future__ import annotations` as the holding line and wrote that "every test file has" it. That is the loophole, in my own words. The line is a whole, trimmed, 35-character line, it clears the twelve-character floor with room to spare, and it is in nearly every Python file in the house. `--integrated-at <any .py> --holds-line "from __future__ import annotations"` passes every standing sort of every instruction. The floor cannot be the guard: length says nothing about whether a line is specific.

## The change (Aether's, taken as he wrote it; the second idea left out)
When a sort names a line, count how many OTHER files in the same folder hold that exact whole line (trimmed, the same match the check already uses), and refuse above three, with a message that says the line is not specific to this file and tells him what to do: name a line that only this file has.
1. Counting files is structural, not a judgement of words: it is the same family as the presence check. A real instruction line (a rule in CLAUDE.md, a note in the memory folder) appears in one or two files.
2. The scan is bounded so a sort never hangs: the same folder only (not recursive), regular text files only, each read at most once, files over a megabyte skipped, and it stops the moment the count passes the limit. A folder too large to scan to the limit is scanned only that far, and a line that has not reached the limit by then passes: the check refuses what it can show is common, never what it could not look at.
3. The existing twelve-character floor stays; it is a different guard (a stand-in for a word every file has).
4. The softer idea (show "this same line also holds N other standing sorts") is not built. Aether predicted I would say it is too soft to be needed, and I do: it shows a pasted line after the fact, and this refuses it before.

## What it must not do
Judge meaning. Refuse a real instruction line that two or three notes legitimately share. Scan the world: only the file's own folder. Slow a sort to a crawl.

## Tests first
A line that is in the file and in no other file passes. The exact case: `from __future__ import annotations` in a folder of Python files that each have it is refused with the "not specific" message and writes nothing. A line shared with exactly three other files passes; with four it is refused (the boundary). A line shared with files in another folder only passes (the scan is the same folder). A folder of unreadable or huge files does not crash the sort. The scan stops early (a counter on file reads stays bounded in a folder of many files). The older fixtures now carry a line only their own file has, because the contract is stricter again, and still pass.

## Falsifier
Over the next 10 standing sorts, read one by one, none stores a line that most files in its folder also hold. If a line every file has is accepted because the scan ran out of files to read before the limit, the bound is too tight; if a real instruction is refused because two notes legitimately share it, the limit is too low.

## Not in this piece
A long boilerplate line written once and copied into every sort file by hand stays possible only if the sorter also creates those files; the folder count would catch the copies. Whether the same line is stored by two sorts for different instructions is the display Aether suggested, and not built here.
