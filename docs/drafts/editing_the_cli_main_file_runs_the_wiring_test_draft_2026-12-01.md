# Editing the CLI main file runs the wiring test (draft, Aria, 2026-12-01)

Files this build touches: `src/divineos/hooks/targeted_tests.py`, `tests/test_targeted_tests.py`.

## What I found when I went looking (reach-a6378bb92276)
I was about to build a new hook that runs my wiring test the moment `src/divineos/cli/__init__.py` is edited. It already exists in nearly the right form: `run-tests.sh` is a PostToolUse hook that runs the matching test after every `.py` edit, async, waking me only on a failure (the 2026-11-17 draft, settings entry has `asyncRewake: true`, timeout 120). Its mapper, `targeted_tests.find_target_tests`, deliberately skips every `__init__.py` ("no test_init.py convention"). That skip is exactly the hole: the one file whose edit broke every command this morning is the one file the hook ignores.

## The change
One special case in `find_target_tests`: an edit to `src/divineos/cli/__init__.py` maps to `tests/test_cli_wiring_discovered.py`. Every other `__init__.py` still skips. No new hook, no new settings entry, no new core module.

## Tests first (in `tests/test_targeted_tests.py`)
- The cli main file maps to the wiring test.
- A different `__init__.py` (for example under `core/`) still returns nothing.
- If the wiring test file is absent, the mapper returns nothing and stays silent, not an error.

## What it still does not do
It runs after the edit, in the background, so the CLI is broken for the few seconds before the wake arrives; it does not stop the edit. It only covers the main file; an edit to a command module that breaks its own import is caught by that module's own test or by the wiring test only for the named-module case.

## What would change my mind
If a measurement shows the async wake does not arrive on a pytest failure for an `__init__.py` edit (checked by a real deliberate break on a scratch copy), then the hook path is not live and the fix moves to a blocking pre-edit check instead.
