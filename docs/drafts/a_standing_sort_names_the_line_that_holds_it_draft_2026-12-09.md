# A standing sort names the line that holds it (draft, 2026-12-09, Aria)

Status: DRAFT. Walk, tests first, then code. Aether's cold read of #907 (letter, 11:06 AM), hole 1: "existing is not holding". Dad, 2026-12-09 1:33 PM: "ok keep going". The first piece is `a_standing_sort_names_where_it_was_built_in_draft_2026-12-09.md`; this is its second half.

## The hole
`--integrated-at <path>` accepts any readable file. One path, pasted every time (CLAUDE.md, say), passes every standing sort whatever the instruction was. The first piece said so itself: only a reader can tell whether a file holds an instruction. The cheap break that stays open is the one path for everything.

## The change (Aether's, taken as he wrote it)
A standing sort takes a second argument, `--holds-line "<the exact line>"`: the one line in that file that carries the instruction.
1. It is refused unless that exact line is present in the file at sort time. A whole line, matched after trimming surrounding space, never a substring and never a similarity score. A plain presence check, a spyglass: it checks the line is there and never that the line answers his words.
2. The line must be a real one: at least twelve characters, so a single word that every file contains cannot stand for an instruction.
3. The line is stored beside the path, in its own table (no ALTER on a store both seats already opened), at sort time.
4. A reader gets a third fact beside the file's existence: whether the stored line is still in the file now. Three answers, never two: present; the file is readable and the line is gone; the file could not be read. A standing sort made before this has no stored line, and says so; it is never shown as holding.
5. `--holds-line` is refused on any other kind (the same rule as `--integrated-at` and `--continues`).

A reader still judges whether the line answers his words. This only makes the pasted-path shortcut cost a different, real line each time, and makes a later edit that deletes the line visible.

## What it must not do
Judge meaning. Match his words. Accept a substring. Show a sort as holding when its file was unreadable or its line is gone. Break the standing sorts already in the real store.

## Tests first
A standing sort with no line is refused and writes nothing, and the refusal prints the flag. A line absent from the file is refused. A substring of a line is refused. A line under twelve characters is refused. A real whole line is accepted and stored, and the reader says it is present. The same path pasted for two instructions fails the second, because the second instruction's line is not in that file. Deleting the line from the file later reads "gone"; deleting the file reads "could not read", not "gone". A sort made before this (no stored line) reads as no line recorded. `--holds-line` on build, not_an_ask or go_ahead is refused. The real sort command takes the flag and prints whether it still holds. The nine tests of the first piece are updated to give a line, because the contract is now stricter, and still pass.

## Falsifier
Over the next 10 standing sorts, read one by one, each stored line is a line of the file that actually carries the instruction he gave, and no two of them are the same line for different instructions. If a line is present but does not carry the instruction, the check is satisfied and the sort is still a shelf: that is the part only a reader catches, and I say so here.

## Not in this piece
Whether `could_not_file` rows reach a reader (Aether's last question). Separate.
