# A hook that only names itself is not wired

**Written:** 2026-12-13. **Branch:** `aria/the-letter-bell-hook-says-why-main-does-not-register-it` (the piece began as two comments; it is now also a register fix). Aether read it cold and found the defect.

## Why this exists

The register (`scripts/generate_automation_register.py`, `collect()`) calls a hook wired by "called by another script" when its name appears in the text of `scripts/`, `setup/`, `.git/hooks` and `.claude/hooks`. The last of those folders contains the hook's OWN file, whose header says `Usage: that-hook.sh`. Aether modelled the logic over all 138 hooks with main's settings as the registry: exactly one hook was "called by another script" only through naming itself, and it was `letter_bell_rearm_stop.sh`, the hook whose own header says it is intentionally unwired on main (each seat registers it in its own settings entry because the registration carries the seat's name). A control hook that really is wired elsewhere (`verify-push-landed.sh`) is named by four other files. So the register said "wired" about the one hook that says it is not, and the reason it said so was a hook calling itself. The register is the tool Dad's rule 18 leans on to find what is plugged in.

## What it does

`_caller_texts()` returns the text per file; `collect()` asks whether any file OTHER THAN the hook itself names it. `_caller_text()` keeps its old joined form for the glob-prefix scan. Nothing else about how a hook is judged wired changed: a script or another hook that names it still counts, a settings registration still counts, a glob dispatcher still counts.

## A second defect this exposed, in this piece's own work

Once the self-mention stopped counting, the hook correctly showed as switched off, and `test_every_currently_dark_hook_in_the_tree_declares_something` failed: the register reads only the first 12 lines of a hook for a declaration (`declared_off_reason`, `max_lines=12`), and the `INTENTIONALLY UNWIRED` marker this piece added sat on line 15. So the declaration the piece was written to make had never been readable by the register; it only looked fine because the hook was wrongly counted as wired. The marker now sits on line 3, and the long reason keeps its place below as "Why it is unwired".

The regenerated register moves the hook from "called by another script" to the switched-off list with its declared reason: 140 wired and 9 off become 139 and 10, and the "called by another script" count goes from 67 to 66. (One unrelated row, `auto-cycle-token-trigger.sh`, shows a newer touched date because the generator reads it from git.)

## What it does not do

It does not decide whether the marker should demand a reason: `INTENTIONALLY UNWIRED` is accepted bare, with no reason of any length, unlike `KEPT-REGISTERED`; the bare words quiet the check. Aether's side note, owed with a number. It does not see a per-seat registration (the wiring check reads main's settings only), which is exactly why the hook declares itself. A hook that names itself in a CALL (`bash that-hook.sh` inside its own body) is also excluded now, which is right: it is still not called by anything else.

Two pre-existing weaknesses of the same check, named on the walk and NOT closed here (owed, each with its own test and walk): the caller test is a substring test, so a hook whose name is a suffix of another hook's name (`bell.sh` inside `letter_bell.sh`) reads as called; and it reads text, not calls, so a mention in a comment or a string counts. The declaration window (first 12 lines) is also a fragility: the next hook whose reason sits low will vanish from the register the same way, which is why this piece moves the one declaration and does not widen the window.

## Tests (red first)

`tests/test_a_hook_that_only_names_itself_is_not_wired.py`, three cases over a throwaway set of hooks so it does not depend on the real repo: a hook whose only mention is its own header is not wired (failed before the fix); a script that names a hook still counts; another hook that names a hook still counts, and one nobody names stays unwired. The neighbouring register tests (wrapped hook, reproduces-check, dark-hook-says-why, generated-docs-have-callers) pass: 23 in all.

## How we would know it failed

A hook that only names itself reads as wired again, or a hook named by a real caller reads as dark. NOT YET RUN LIVE: written and tested here; the register is regenerated and the regenerated page is the check.
