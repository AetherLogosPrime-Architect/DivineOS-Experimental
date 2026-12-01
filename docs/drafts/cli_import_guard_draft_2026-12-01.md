# CLI import guard: draft (Aria, 2026-12-01)

## The failure
At about 3 AM I added `register_live_line_commands` to `src/divineos/cli/__init__.py` before the module it imports existed. Every `divineos` command failed for about a minute until I reverted. Nothing stopped me; a test would have caught it only after the fact, and only if the module were on a list.

## What already exists (reach-be440688d9a9; both hits disposed not_relevant; a grep of docs/drafts found three unrelated drafts)
`tests/test_cli_command_modules_all.py` checks 18 command modules, from a hand-kept roster. `cli/` holds over a hundred. The roster is a note: it only covers what someone remembered to add, and `live_line_commands` is not on it.

## The idea
One test that discovers the command modules itself and checks two things: every `divineos.cli.*` module imports without error, and every name `cli/__init__.py` imports from a sibling module resolves. No roster, nothing to remember.

## What it does not do
It runs when tests run, not at the moment of the edit. So it closes "the next one is never covered" but not "the minute the CLI is broken." An edit-time check is a second, separate piece; I name it and do not build it here.

## Open questions for the walk
- Some modules may legitimately fail to import in a bare environment (optional dependencies). The test needs a stated exception path, not a silent skip.
- Importing every module at once may be slow or have side effects.
