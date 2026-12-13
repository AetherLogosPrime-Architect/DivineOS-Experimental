# A test run I meant to fail is not a stumble (draft, 2026-12-09)

Status: OPEN. Small. Found in my own reflection of this morning: every piece started with a test run that fails on purpose (red before green is the method), and the stumble reader listed it as a stumble of mine each time.

## Searched first
`divineos reach` found no prior art on the code or CLI axis. `docs/drafts` searched for red-then-green handling in the reflection room: two drafts mention nearby ideas (the fingerprint-reads-every-write draft and the artifact-before-channel row) and neither handles a failing test that a later run fixes. `reflection_room.this_turn` already skips a tool result that is exactly "Exit code 1" (a probe answering no); a failing test run carries more text after that line, so it is counted.

## The fix
In `this_turn`, a failing result from a command that runs tests is not counted when a LATER command in the same turn runs at least one of the same test files and does not fail. The pairing is by test file path (the `tests/...py` tokens in the command), never by the word pytest alone, and never by a count.

## What it must not do
Hide a real failure. If the last run of that file is red, it is still a stumble; a failure with no later green run counts; a later green run of a DIFFERENT test file does not excuse an earlier failure (otherwise one passing file would mask any failing one).

## Slots
1. Run a trivial passing test after a failing one to mask it: closed by naming the same file **and running the whole of it**. (Corrected 2026-12-12: this line first said "closed by naming the same file", which was wrong. A later run of one test by `::`, or with `-k`, `-m`, `--deselect`, `--lf`, `--last-failed` or `--ignore`, names the same file and passes while the rest is red, so it no longer clears anything. Found walking the finished piece, written as two red tests first. The option list is a list of the names I know, so another selector can slip past it; that miss shows a stumble and never hides one.)
1b. The same file name in a different work copy is a different file. The path is read as written, folder included, so a red run in one copy is not cleared by a green run in another. A relative path after two different `cd`s still pairs, because the folder the shell was in is not in the command text: the one accepted gap, written in the code.
2. A command with no test file path (`pytest -q` alone, or a loop over files): cannot be paired, so it is counted. Falls toward showing, never toward hiding.
3. The pair only exists inside one turn (since his last message): a red run left open across turns is still counted in the turn it happened.
4. **A later run counts as a pass only if it PRINTED one** (Aether's cold read, 2026-12-13, four holes, each now a red test first). The old rule read the tool result's `is_error` flag, and that flag is not evidence: a run sent to the background returns at once without an error whatever the tests later do; a command ending `|| true`, `; echo done` or a pipe hides a red exit code. A later run now counts only when its output carries a `N passed` line and no `N failed` or `N error(s)` anywhere beside it. Output filtered down to nothing proves nothing, and that only ever shows a stumble.
5. `--collect-only`, `--co`, `--setup-plan` and kin run no test and exit 0, and the attached short forms `-kfoo` and `-mslow` are valid filters; both now count as narrowing, and so does `PYTEST_ADDOPTS` anywhere in the command (it sits before the word pytest). A combined short form such as `-xk foo` is still not seen: named so silence is not read as coverage.
6. The excusal is visible even when nothing else stumbled: the hook now prints one plain line (`N failing test runs this turn counted as meant-to-fail`) in exactly that case, where before the count only appeared inside the hold message that is shown when something else stumbled.

Not changed, and why: the pairing still reads file paths and flags from the command text. The verdict that decides is now the printed result; the command text only decides which file a result belongs to and whether it was narrowed. It fails toward showing a stumble.
7. `0 passed` is nothing having passed, so only a nonzero pass count counts (found on the second walk, written red first).
8. NOT CLOSED, named: a command that names the test file, contains the runner's name and merely PRINTS a pass line (an echo) can still excuse a red. It needs intent, not accident, and this reader is a self-honesty aid, not a defence against me. Also not seen: a combined short flag such as `-xk foo`. Both fail in the direction of staying quiet only when someone built the case on purpose.
NOT YET RUN LIVE: the new reader has been exercised on built transcripts only, not on a real stop with a backgrounded test run in it; a stumble reported for a plainly passing foreground run after this lands is a defect to report.
