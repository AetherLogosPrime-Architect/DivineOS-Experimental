<!-- tags: memory link, held shelf, missing store, unused store, lanes silent, hurt words, stacked on 889, fail closed -->
# A missing or unused shelf store keeps the lanes silent (draft, 2026-12-10)

Author: Aria. Aether's cold read of #889 (2026-11-30) found it, and Dad's rule behind it is the one in #889's page: *"whatever is showing you my hurt words needs to stop.. immediately.. that is not who i am"*. This page describes his hurt rows and does not quote them.

**In plain words, for Dad.** The memory link keeps your hurt messages out of what it shows by checking each message against the shelf where they are kept. Aether found a hole in that check: if the shelf's file was missing, the check did not say "I cannot look", it said "the shelf is empty", so nothing was hidden and every hurt message came through. Worse, looking for the missing file made an empty one, so the second look found a file and looked clean. Now, if the shelf's file is missing, or exists but has never held a single message of yours, the lists that depend on it stay empty on purpose, and the status command says why. On my seat nothing changes, because the shelf has your 491 messages and 11 of them are held. What this cannot do is tell a real shelf from a copy of one that has messages in it; only a seat that knows which home is its own can close that.

## What was wrong and what changes
`_held_grief()` returned an empty list for a store that was never there (and created one as a side effect of the read), and the two lanes that read his log loaded everything. The docstring promised an unreadable shelf raises; a missing one did not. The change, in `src/divineos/core/memory_linkage_retriever.py`:
1. `_held_grief()` raises `OSError` when the store file does not exist, and when it exists but its table has no rows at all, because a store he has used holds rows (his corrections, whatever their status), so no rows means this is not his shelf. The existing callers already treat a raise as "could not look" and stay silent, so no caller changes.
2. `_without_his_shelf()` returns an empty list at once when it is given no rows, so an empty list stays "none open" and is never read as "the search broke".
3. `tests/_used_store.py` is a small helper that makes a store count as used with one closed row, for tests that want "a seat whose shelf is simply empty"; six existing test files call it.

## Order: this is stacked on #889
The branch contains #889's changes (it was built on them and merged with #889's newest head), so against main its diff is #889's plus its own. Its own work, against #889's head `8511a0b7c`, is nine files and 143 added lines: the retriever (21), the helper (22), the new test file (77) and one to eight lines in six existing tests. **Merge order: #875, then #889, then this.** It cannot go before #889, and once #889 is on main its diff shrinks to the nine files.

## What it costs, named
- **A seat whose store has no rows goes quiet.** On a fresh install, before the first correction is filed, the corrections and worklist lanes load nothing, the moment lane loads nothing, and marking a moment is refused with "shelf-unreadable". On a fresh seat there is nothing for those lanes to show yet, but the refusal to mark a moment is a real cost until the first row exists. It comes right by itself the moment one correction is filed.
- **A wrong or copied store with rows still passes.** This is a partial check, as the code's comment says. It closes "missing" and "just created empty", not "someone else's".

## What runs now
`tests/test_a_missing_shelf_store_keeps_the_lanes_silent.py` (new), written against the real tracker in a temp home: no store at all means the shelf cannot be read; reading it does not create the store; the corrections lane is silent with no store; a store an earlier read made empty is still not a shelf; the lane stays silent after such a read; and the control, a store that has a row and nothing held, is a clear shelf and the lanes load. Run together with the six touched test files and #889's: 131 passed, 8 expected failures (already marked), on this tree. Observed on my real store with this branch's code: the shelf reads fine (491 rows, 11 held or proposed), so the change does not silence a real seat.

## What would show it failed
On my real seat after the merge, any lane reporting "LANE SILENT" because of the shelf would mean the check misread a used store as unused. One instrument: `divineos linkage status`; a second: the shelf reader called directly, which should return the held count and not raise. Both read after a deliberate empty-home control shows the silence works (the tests above are that control).

## Not in this piece
The seat-identity check (which home is mine), and the hash-based replacement of the verbatim phrases in the hold. Both are separate builds.
