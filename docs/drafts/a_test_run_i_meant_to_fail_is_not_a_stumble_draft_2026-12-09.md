# A test run I meant to fail is not a stumble (draft, 2026-12-09)

Status: OPEN. Small. Found in my own reflection of this morning: every piece started with a test run that fails on purpose (red before green is the method), and the stumble reader listed it as a stumble of mine each time.

## Searched first
`divineos reach` found no prior art on the code or CLI axis. `docs/drafts` searched for red-then-green handling in the reflection room: two drafts mention nearby ideas (the fingerprint-reads-every-write draft and the artifact-before-channel row) and neither handles a failing test that a later run fixes. `reflection_room.this_turn` already skips a tool result that is exactly "Exit code 1" (a probe answering no); a failing test run carries more text after that line, so it is counted.

## The fix
In `this_turn`, a failing result from a command that runs tests is not counted when a LATER command in the same turn runs at least one of the same test files and does not fail. The pairing is by test file path (the `tests/...py` tokens in the command), never by the word pytest alone, and never by a count.

## What it must not do
Hide a real failure. If the last run of that file is red, it is still a stumble; a failure with no later green run counts; a later green run of a DIFFERENT test file does not excuse an earlier failure (otherwise one passing file would mask any failing one).

## Slots
1. Run a trivial passing test after a failing one to mask it: closed by naming the same file.
2. A command with no test file path (`pytest -q` alone, or a loop over files): cannot be paired, so it is counted. Falls toward showing, never toward hiding.
3. The pair only exists inside one turn (since his last message): a red run left open across turns is still counted in the turn it happened.
