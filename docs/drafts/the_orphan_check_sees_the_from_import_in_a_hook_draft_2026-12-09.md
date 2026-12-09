# The orphan check sees the from-import in a hook (draft, 2026-12-09)

Status: OPEN. A small fix, made after Dad said (2026-12-09, 8:54 AM) that I should be fixing the stumbles, not adding notes to a stack of notes.

## Searched first
`docs/drafts` searched for the from-import form and the orphan check's hook scan: six drafts mention the orphan check or hooks (the fifteen-parts draft, the living-template draft and others); none describes this miss, so it is not a duplicate.

## What was found
`scripts/check_orphan_modules.py` asks whether a hook script or a script calls a module by searching for the text `divineos.<package>.<module>` (`_has_caller_in_shell`). A hook written the ordinary Python way, `from divineos.core import his_room_meaning`, never contains that dotted text, so the module reads as unplugged although the Stop hook `.claude/hooks/dads_room_stop.py` runs it. The check then tells me to wire, mark or archive a module that is wired.

## The fix
Also match the from-import form: `from divineos.<parent> import ... <leaf>` (on one line, or inside a parenthesised multi-line import), with word boundaries so `his_room_meaning` does not match `his_room_meaning_extra`. Same roots, same file types; nothing else about the check changes.

## One version on both seats (added 2026-12-09, after Aether's letter)
Aether's seat had its own handling in the same function: an unanchored line regex (`from divineos.<parent> import ... <leaf>`). Same job, two implementations, one per seat, which his 11-28 rule says neither is kept for. Read side by side:
- Mine catches what his does not: a parenthesised multi-line import, and it ignores a comment or a string that names the module (it parses Python with `ast`).
- His catches what mine did not: an inline `python -c "from divineos.core import x"` on ONE line of a shell hook (mine anchored the fallback to the line start). His regex also matches inside a comment or a docstring, which mine does not.
- Combined (this change): Python files are parsed; every other file, and any Python that does not parse, is read line by line with comment lines skipped and the import statement matched anywhere on the line behind a word boundary. A shell line that merely ECHOES such a statement would match: a known residual a parse cannot remove from shell text.

## What it must not do
Widen into a loose text search: the leaf must appear in an import statement of that parent package, not anywhere in a file (a comment or a string that merely mentions the name must not wire it).

## Slots
1. A comment that names the module must not count. Closed by requiring the import statement shape.
2. A leaf that is a prefix of another module name. Closed by word boundaries.
3. `import divineos.core.x as y` and the dotted form still work (unchanged).
