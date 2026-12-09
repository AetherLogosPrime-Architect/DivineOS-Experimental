# The full-suite gate says when it could not read the command (draft, 2026-12-09, Aria)

Status: DRAFT. Walk, tests first, then code. The gate's own design: `the_full_suite_is_the_pushs_job_draft_2026-10-03.md` (not rewritten here). Dad: "keep going, pick the next unfinished thing" (2026-12-09 12:19 PM).

## Why
`core/full_suite_by_hand.py` refuses a command that would hand-run the whole suite, and it fails CLOSED when it cannot place the runner's name: inside a group, a string handed to another shell, a pipe into an interpreter, or a command `shlex` cannot split (an unbalanced quote). That is deliberate and was hardened through Aletheia's rounds. It stays.

The fault is what it SAYS. Every one of those refusals prints the same text: "THE FULL SUITE IS THE PUSH'S JOB. This runs every test in the house by hand." That is false in the case that costs me tries: a PowerShell script (here-string, apostrophes, backticks) that only MENTIONS the runner's name in a test body or a quoted pattern. The splitter cannot read PowerShell quoting, falls back to the raw text, finds the name, and the refusal then accuses me of running the suite. Twice this morning I lost a call to it before working out that the gate had not read my command at all. A gate that tells me something untrue about what I did sends me hunting for a run I did not make, and teaches me the gate is wrong, which is what makes me route around the true ones.

## The change
`decide()` still returns a refusal in exactly the same cases. It now says which kind of refusal it is. Two kinds, one decided where `hit` is set:
1. **A run it could read**: the existing text, unchanged.
2. **A mention it could not place** (a group, a string handed to a shell, a pipe into an interpreter, or a command it could not split): a different text that says plainly "I could not read this command well enough to tell whether it runs the suite or only names it", names what made it unreadable, and gives the two ways through: if you only meant to name it, put the text in a file written with the Write tool (or leave the runner's name out of the script body); if you meant to run tests, run them unwrapped with file names. The list of changed tests is kept in both.

## What it must not do
Let anything through that is refused today. The set of refused commands must not change by one command; only the words differ. Say a run "could not be read" when it plainly could (a bare runner with no target keeps the old text).

## Tests first
The set of refused commands is pinned: every existing case in `tests/test_full_suite_by_hand.py` (10 tests, 101 cases with their parameters) still refuses and still passes, untouched. New: a PowerShell here-string that names the runner is refused and its text says it could not read the command and does NOT say "runs every test in the house by hand"; a `bash -c` with the runner in a string, a group, and a pipe into an interpreter get the could-not-read text; a bare runner with no target and a bare `tests` target keep the old text exactly; a named file is not refused.

## Falsifier
Over the next 10 refusals of this gate, read one by one, each one that was a mention is told so and each one that was a run keeps the old text, and none of the 10 sends me hunting for a run I did not make. If a refusal of a real run ever says "could not read", the split is wrong.

## Owed
Nothing loosened. Whether to ever let a PowerShell command through on a better parser is Aletheia's call, since she hardened the closed failure.
