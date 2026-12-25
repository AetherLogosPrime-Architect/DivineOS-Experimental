# The newest confirm decides, and a whitespace-only edit is not "the same change" (draft, 2026-12-20, Aether)

**Status: DRAFT.** Aletheia's hold on #864 at 3224ebd5a (letter 2026-12-20 13:46), two faults she reproduced with real git and a real store (her scripts are in `aletheia_seat/ledger/repro/pr864/`). Extends `prepare_merge_refuses_when_the_confirm_no_longer_covers_the_branch_draft_2026-11-19.md`. Pre-existence checked 2026-12-20 ~2:25 PM: no draft or code names a verbatim patch-id for confirms (the only hit for `--verbatim` anywhere is my own 2026-06-20 letter to her, which lists it as a third variant of the id and does not use it); nothing picks a confirm by `created_at`.

## Fault 1: a fresh confirm does not clear the refusal

`anchor_state_for_round` and `confirm-holds` read the confirm as `ext[-1]`, the LAST one in the list. `list_findings` returns newest first (`ORDER BY created_at DESC`), so the last element is the OLDEST. The refusal text tells the operator to file a fresh confirm in the same round; the tool then keeps reading the oldest one, so the refusal repeats forever. My tests missed it because they patch the store and hand back a list in a hand-picked oldest-first order. The same pick exists in `confirm-holds` (and on main, where it only fed a board; this PR is the first to make it a gate).

**Change.** One small helper, `_newest_confirm(ext)`, that picks by `created_at` (the largest), never by position, and every site that picks a confirm calls it. A test writes two confirms into a REAL store (not patched) in an order where position and age disagree, and reads the newer.

## Fault 2: a whitespace-only edit reads as "holds"

`git patch-id --stable` ignores whitespace, so "same change after a catch-up" cannot see an edit that only moves indentation: a Python line dedented out of its loop, a Makefile recipe turned from a tab into spaces, a YAML key moved up one level. These change what the code does. `git patch-id --verbatim` tells them apart (Aletheia checked on git 2.43: different ids under verbatim, same under stable and default).

**Change.**
1. `compute_branch_patch_id` gains `verbatim=False`; with it on, `git patch-id --verbatim`.
2. `file-external-confirm` records a `verbatim-patch-id <40 hex>` token in the confirm description beside the stable one (read back with the same no-regex whitespace-split reader `_anchor_after`).
3. `validate_external_confirm_inputs` gains `claimed_verbatim` and `actual_verbatim`. On the catch-up rung (tree differs, stable patch-id matches): if the confirm recorded a verbatim id, the current one must equal it, else REFUSE (the change matches ignoring whitespace but the whitespace differs: re-sign). If the current verbatim id cannot be computed while the confirm recorded one, REFUSE (could not check is not a pass). If the confirm recorded none (an old confirm), it still holds but the reason says plainly "matched ignoring whitespace; this confirm predates the exact check".
4. The confirm-holds and prepare-merge green lines say what was checked.

**What I will not claim until it is tested.** That a clean catch-up (main moved, the change untouched) leaves the verbatim id the same: I have not run it, and if `--verbatim` turned out to depend on the base, the treadmill would come back, so that is the first test. Also not tested: a different git version, and `core.autocrlf` machines. `git diff` between two commits reads stored objects, not the working tree, so autocrlf should not enter the id; I will test a CRLF file with autocrlf on and off before saying so.

## Also from her letter (not holds)
- The PR body no longer matches the head (it describes `--branch` defaulting to the checked-out branch and a warn-and-hand-over for cannot-check; the head refuses, takes `--pr`, and `--branch` only agrees). Rewrite the body.
- "[+] The external confirm still covers PR #N" reads as "good to merge" but only sees confirms; a later HOLD in a letter or on GitHub is not in the store. Say what it checked: a confirm exists that names this version; it does not see later holds.
- "Refuse unanchored confirms from 2026-11-20": her question is whether that change is filed. I have not checked; I will look and answer in the letter, not guess.

## Tests first (red before green), on real git with a bare remote like the existing file
newest-by-created_at in a real store; the remedy actually clears the refusal; the three whitespace edits (dedent out of a loop, tab to spaces, YAML key moved) each REFUSED on a catch-up; a changed word still refused; a genuine catch-up with no edit still HOLDS; an old confirm with no verbatim id holds with the plain reason; a confirm with a verbatim id and an uncomputable current one is refused; CRLF with autocrlf on and off.

## What would show it failed
A fresh confirm filed in the same round leaving the state stale; any of the three whitespace edits reading as holds; a clean catch-up reading as stale (the treadmill coming back).
