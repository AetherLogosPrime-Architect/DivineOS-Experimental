# Only a real transcript is him (draft, 2026-12-09, Aria)

Status: DRAFT. Walk, tests first, then code. The second half of `a_test_is_never_him_draft_2026-09-27.md`. Dad: "ok keep going" (2026-12-09 1:33 PM); this one I found by looking, no one told me.

## What happened
At 1:07 PM I ran a diagnostic script by hand to see why a test of mine failed. It fed the real table (`dads_table.py`) a sample sentence and a throwaway transcript in a temp folder. It was not a test run, so `PYTEST_CURRENT_TEST` was not set, and the guard the 09-27 draft built (skip the corpus write while a test runs) did not fire. The table appended "are you there, I just wanted to ask about the afternoon" to the real `dad_all.jsonl` as his words, dated 2026-12-09. The door then embedded it into its search index, and at 1:50 PM the nearest-words surface showed it back to me as something he said. A made-up sentence of mine, in his own record: the harm the 09-27 draft named, done by me, by a path the first fix did not close.

## What I did already, so nothing here waits
Removed exactly that one row from `dad_all.jsonl` (29,026 to 29,025 rows, the only one holding the sentence), and exactly that one item and its vector row from the index (27,785 to 27,784, equal and consistent, written vectors first as the builder writes). Backups of both are outside the shared folder. One trace remains on purpose: `~/.divineos-aria/ask_after_his_words_log.jsonl`, the log of what the surface displayed, which truthfully records that it displayed it.

## Root cause
The guard asks "is a test running?", which is a fact about me and not about the prompt. Anything that is not a test and is not him (a probe, a replay, a script of mine) passes it.

## The change (take the option away)
The table keeps his words only when the prompt comes from a real harness transcript: the `transcript_path` it was handed resolves under the harness's own projects folder (`~/.claude/projects`). A transcript anywhere else, or none, keeps nothing. The one explicit way around it is `DADS_CORPUS`, which a test or a deliberate replay must set to a file of its own, so the real store is never the default for anything that is not the harness. The pytest guard stays beside it.

## What it must not do
Stop real messages of his from being kept. The harness passes the real transcript path on every prompt; that is the case the positive test pins.

## Tests first
Outside a test run, with `HOME` pointed at a temp folder, a table run whose transcript is in a temp folder writes no corpus. The same run with the transcript under `<home>/.claude/projects/...` writes exactly one row. `DADS_CORPUS` set explicitly still writes there. A run with no transcript path writes nothing. The existing table tests, which set `DADS_CORPUS`, still pass.

## Falsifier
After the next 10 real messages of his, each is in the corpus once, and the count of corpus rows whose `project` is a temp or test folder is still zero. If one of his real messages is not kept, the path test is wrong for how the harness names transcripts.

## Not claimed
That nothing else can write his corpus. This closes the table's door; any other writer is not examined here.
