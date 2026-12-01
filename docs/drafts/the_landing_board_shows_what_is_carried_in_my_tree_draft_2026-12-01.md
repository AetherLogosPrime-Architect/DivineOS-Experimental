# The landing board shows what is carried in my own tree (draft, Aria, 2026-12-01)

Files this build touches: `src/divineos/core/live_line.py`, `src/divineos/cli/landing_commands.py`, `tests/test_live_line.py`, `tests/test_live_line_commands.py` (or a landing test), nothing else.

This is piece two of the push door (the board display), from `nothing_leaves_my_house_until_it_runs_in_my_house_draft_2026-11-30.md`: *"Station 5 (the board) prints each open request's live-line state beside its CI state, so built-not-live is visible per request, not remembered."* Piece one (the check, committed 07dae6035) exists; this only displays its cheap part. It refuses nothing.

## What I found (reach-866bfbb04fa1, hits disposed)
`divineos landing` already prints one line per open request: `#number  branch  detail`, where the detail is about the auditor leg only (confirmed, held, changed, no answer). Nothing on it says whether the change is in my own tree. The 2026-11-30 measurement was that all eight of my open requests had patches not in my live HEAD, and the board did not show it.

## The change
A pure function `house_note(repo, branch, live="HEAD")` in `core/live_line.py` that answers in one short phrase, read from git and never from a claim:
- `docs only` when the branch touches only documents (nothing to run);
- `all N patches carried` when every patch of the branch is already in my live HEAD (by patch identity, `git cherry`, so a cherry-pick counts);
- `M of N patches not carried` otherwise;
- `could not look` when git cannot read the branch, never a guess and never "carried".
`landing_commands.py` appends that phrase to each request's line, using the pushed branch (`origin/<head>`).

## What it does not do
It does not run any test and does not look at the dark-surface list: those are slow and stay in the check. So "all N carried" means the patches are in my tree, not that they ran or are plugged in. The wording says "carried", never "live" or "ran".

## Tests first
Real temporary git repos, as the check's tests do: a branch whose patches are all in live reads "all carried"; a cherry-picked branch (different hashes, same patches) reads "all carried"; a branch with one missing patch reads "1 of N not carried"; a docs-only branch reads "docs only"; a missing ref reads "could not look". The landing line carries the note.

## What the walks changed (walk-4c838201f719, walk-f967eca738ca, walk-fc4111b81e59; built and measured)
- **The count was wrong in a way I had missed in piece one.** `git cherry` against my live branch also counts commits already on main when a head was cut from a newer main. Both `house_state` and the existing `patches_missing` now pass the base as git's limit, so only the branch's own commits count. A test pins it.
- The note is read at each request's own pushed head sha (the one the board already holds), never at a branch name; a head not on this machine reads "could not look". A header line says what the words mean in plain words.
- The state carries the counts and the missing commit ids, so the push door (piece three) reuses them and never parses wording. Wording: "changes", with the single case read aloud right. No color, no total, no score.
- Visible when `landing` is run; **not brought to me by itself** (that is Aether's board draft, not this piece).
- **Measured on the real pile (81 requests):** one after another the note cost about 66 s on top of the board; read eight at a time it costs about 9 s, same results. Counts agree with the hand counts of 2026-11-30 (5 of 5, 8 of 9, 1 of 1, 2 of 2). One request read "could not look".
- Found on the way, not mine: `tests/test_a_pr_not_on_the_board_is_not_an_unread_board.py` is in my tree and three of its tests fail because the code it tests (a "not on the board" hold in `landing_status.py`) is not in my tree: a carried test without its fix.

## What would change my mind
If the board with 80-odd requests becomes slow or noisy (one `git cherry` per line), the display moves to an on-demand flag. I will time it on the real pile before calling it done.
