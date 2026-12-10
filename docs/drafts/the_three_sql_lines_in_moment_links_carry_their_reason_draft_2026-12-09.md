# The three SQL lines in `moment_links` carry their reason (draft, 2026-12-09, Aria)

Built 2026-11-27 on `aria/the-three-sql-lines-carry-their-reason` and never sent; this page and the push are the missing last steps, added honestly late. Aether named the file and found the hole in the first version (his hole 5, the second commit).

## What was wrong, in one picture

The house's own safety scan (Bandit, medium and above) fails on `main`. It sees three places where a piece of text is built into a database question and worries that someone could slip something in. Here nothing can be slipped in: the text is a fixed list of column names that the file itself defines once, and every value that varies is passed separately. So the alarm is a false one. But a false alarm that fails the scan on `main` is paid for by everyone: every pre-commit run in every work copy stops on it and has to be explained away, which is how real alarms start being ignored.

## The change, small

Each of the three lines carries `# nosec B608` with the reason beside it ("`_COLS` is a module constant, every value is parameter-bound"). That is six lines of one file.

## What stops the marker lying

A marker that says "this is safe" is only as honest as the claim under it, so a test pins the claim: every SQL f-string in `core/moment_links.py` interpolates only a module-level string constant, assigned once. A later edit that puts a parameter or a computed string into one of those f-strings fails the test instead of hiding under the marker. The second commit closed a hole Aether found in the first version of that test: the constant itself must be module-level and assigned once, or a reassignment would turn the "constant" into something else.

## Measured 2026-12-09, before pushing

- The three tests in `tests/test_the_sql_text_in_moment_links_is_a_constant_and_says_why.py` pass (3 passed).
- Bandit on `main`'s copy of the file reports 3 issues; on this branch's copy it exits 0. The remaining output is warnings: the free-text reason after the marker is read by Bandit as test ids it does not know (`every`, `value`, `is`, `parameter`, `bound`), and it says each `nosec` suppressed a real finding. Harmless, and a cleaner marker would put the reason on its own comment line; not done here.

## What it cannot see

Another file with the same shape. This pins `moment_links` only. A scan that fails on `main` for a different file is a different piece of work.

## What the walk changed (walk-69be7a11011c, nine lenses, scope one file per line)

I ran the first version of the pin against scratch copies of the file with the constant quietly made non-constant and with SQL written in shapes the finder did not recognise, and it passed all six. So the test file was rewritten, with no source change:

- **Beer, Jacobs, Lovelace**: the logic is now one function, `_problems(source)`. The real file must give none; six quiet rebindings of `_COLS` (augmented, annotated, tuple, `global` in a function, a loop variable, an import) and four SQL shapes the old finder missed (lowercase, a variable in a trailing f-piece, a new f-string with no marker, a marker with no reason) must each give some. A prose f-string that only mentions a word must give none.
- **Dijkstra**: three concerns that were tangled (what counts as SQL, what the marker claims, what must be said beside it) are separate small functions.
- **Dawkins**: the marker copies by paste, so the test sees a pasted marker over shapes it was not built for. The limit stays: it pins this file, not the pattern in others.
- **Hofstadter, Dennett**: the marker's reason is the author's own report, kept as data and checked against the parsed file every run; Bandit reads its free text as test ids and warns, named and left.
- **Breaker**: Dad's sentence, written before he has to: *you told my scanner to be quiet about the database, and then something a person typed got in.* The bandit gate test skips where bandit is not installed, and says so as a skip.

13 tests pass.

## Falsifier

If Bandit (MEDIUM+) still fails on `main` after this lands, or a later edit puts a variable into one of the three f-strings and the test does not fail, this was wrong and reopens.
