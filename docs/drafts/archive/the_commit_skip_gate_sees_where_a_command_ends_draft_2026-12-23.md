# The commit-skip gate sees where one command ends (draft, 2026-12-23)

Written after the build, from the letters and the record; it is not a design made beforehand.

## The idea

The gate that stops a commit or push from skipping its checks reads a whole line. It has to know which words belong to which command. Splitting only on spaces was wrong both ways: `tail -n 5` after a commit was read as the commit's `-n`, and `ok;git commit -n` was never seen.

## What changed

1. `;`, `&`, `|` and newlines split commands even when glued to a word.
2. `( )`, `$( )`, `<( )` and backtick bodies are lifted out and read as commands of their own, so the outer command stays whole.
3. A line continued with a backslash (or a spaced backtick) is joined first.

## What was tried and was wrong

Splitting on brackets cut the outer command in two, so `git commit -m $(date) --no-verify` passed where main refused it. Aletheia showed it; lifting the bodies out replaced it.

## Left open, named

- A comment's `-n` still refuses an honest commit.
- A `case` pattern inside a substitution closes the bracket early.
- A skip after a comment holding an apostrophe passes (old).
- Only the Bash tool is judged. PowerShell stays open by Andrew's ruling of 2026-12-07; a record-only witness is the proposed follow-up.
