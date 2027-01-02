# The full-suite door knows a folder that is not the house (draft, 2026-12-21, Aether)

Status: written to carry PR #887 through the build flow. The change was made and signed first; this note and the walk over both of its files came after, because the board asked for them.

## What Dad said

2026-09-09: a hand-run of the house's whole test suite takes fifteen to twenty minutes and the push runs it anyway, so the door refuses the hand-run.

## What was wrong

After a `cd`, the door treated wherever the shell stood as "the repository". That is right for `cd src` inside the house and wrong for an unrelated folder: `cd C:/monopoly-play && python -m pytest tests -q` ran about 150 tests in another project and the door refused it as if it were the house's suite.

## What changes

A place the shell has `cd`ed to counts as the house only if it is the house, inside it, or a checkout of it (it has `src/divineos`), or if it cannot be seen at all, because a place the door cannot place still counts as everything (the door's own principle: when it cannot tell, it refuses). A bare run with no target follows the same place rule.

## Proof

Tests first, watched fail: `tests/test_the_full_suite_door_knows_a_folder_that_is_not_the_house.py` (9 tests). An existing test then caught my first version being too eager: one case cds to a work-copy path that is not on disk and must stay refused; that case is now its own test. 106 pass across the two test files.

## Known gaps, named

Aletheia's read (2026-12-21) found two guards no test pins: a bare run after `cd src` and a bare run after a `cd` into an unknown variable. Breaking either lets a run through and nothing goes red. They are filed for one follow-up PR together with the same small additions to #904, #913 and #922, so none of the four signed heads moves.

## Falsifier

If a hand-run of the whole house suite is let through from any folder that is the house, inside it or a checkout of it, or from a folder the door cannot see, the change is wrong.

## Mend after Aletheia's hold (2026-12-31)

Four whole runs that main refuses got through this change: from a work copy's tests folder, from the folder above the house, after pushd then popd, and after `true || cd elsewhere`. The door now judges where the shell could really be standing:

- A folder belongs to the house if it, or a parent up to its own repository edge, is a checkout of the house. That checkout's root counts as a whole-run target too.
- A folder that holds the house counts as the house.
- pushd and popd are followed as a stack; a popd with nothing to return to is an unknown place.
- A cd that may not have run (after `||`, inside a pipe, a group or a shell keyword, or a `&&` chain that is later broken) keeps BOTH places, and a run that is whole from either one is refused.

The same piece carries the 12-30 live change that never reached main: the upload check, the merge check and the ready tool never run every test on this machine (at most 60 files, or none).

The mend fails if any of the four forms, or a group `(true; cd elsewhere)` followed by a bare run, is let through; or if a plain cd into another project followed by its own run is refused.
