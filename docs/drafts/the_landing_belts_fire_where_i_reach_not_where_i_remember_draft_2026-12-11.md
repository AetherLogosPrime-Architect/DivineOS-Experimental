# The landing belts fire where I reach, not where I remember

**Author:** Aether
**Date:** 2026-12-11
**Status:** DRAFT. Design only. Nothing built. Not walked yet.
**Ruling:** Dad, 2026-12-11 3:51 PM: *"just saying you will try the conveyor belt isnt enough and its not automation, you shouldnt even have the choice.. it should just do it for you set it to trigger where it needs to be"*. His earlier tellings of the same lesson (eleven by his count): mining coal by hand while owning a factory.

## What happened

On 2026-12-11 I landed three requests (#911, #909, #910) by hand: about a dozen commands each (file the review round, file her confirm, file his, stamp, update the branch, merge by exact head, read GitHub back). Every one of those steps already exists as a tool:

- `divineos landing file-confirm PR` (two steps: her confirm, then his words, which it only accepts if typed after her confirm was recorded)
- `divineos landing homework PR` (what each unproven station still needs)
- `divineos stamp-ready PR --audit-round R --no-auto-merge`
- `divineos ship PR` (reads every step, prints the merge command; first cut from the 2026-10-02 design "one command from confirm to main")
- branch `aether/the-landing-clerk-updates-the-next-stamped-pr` (update the next request after a merge; not on main)

I found `file-confirm` only because Dad said the coal line again. I had edited `ship_steps.py` the same day without knowing it was the reader behind `divineos ship`.

## Why they were not used

Not missing code. **Nothing fires them.** Each belt starts only if I remember it exists at the moment I begin landing, which is truth #20's "a mechanism whose only trigger is my remembering is a note." Dad's rule 18 says the same: not built until plugged in and running automatically.

## The reach points, where a trigger can go

1. **Her letter arrives with a signed confirm at a request's live head and no round holds it.** The ship reader already knows how to read that (`confirm_in`, `_latest_word`). Step one of `file-confirm` (round + her confirm) needs no new words from Dad and has a safety on it (tree-hash, tip equals live head). This can run by itself on arrival and leave one line: `#N: her confirm filed, round R`.
2. **Dad's message arrives that names a request as confirmed.** Step two needs his words typed after hers. `his_words_were_typed` already checks that. Deciding *which request(s) a yes covers* is a meaning question (never a phrase list; rule 15), so it goes through the post reader or a yes/no question to the local model, and an unclear answer must leave the request unfiled and say so, never guess.
3. **A manual `divineos audit submit-round` or CONFIRMS `audit submit` for a request** (the exact act I did by hand). A doorman at PreToolUse that, instead of refusing like a peasant, fetches: it says `divineos landing file-confirm N` is the tool, and prints the exact line with the number filled in (Dad 2026-12-07: gates are butlers). This is the narrowest and fastest first slice; it removes the choice at the very moment of the old reach, without touching his words.
4. **A merge lands.** Run `gh pr update-branch` on the next stamped request and say so in one line. This is the branch that exists and is not on main.

## Proposed order

Slice A: reach point 3 (the butler doorman). Small, structural, no new judgment. Test: the manual command for a request with her confirm is answered with the file-confirm line, and the manual command for something that is not a landing is not touched.
Slice B: reach point 1 (arrival files her confirm). Needs a pre-registration with a falsifier (it must never file where her letter's head is not the live head).
Slice C: reach point 4 (clerk update after merge; bring the existing branch to main).
Slice D: reach point 2 (his yes, by meaning). Last, because it touches his words and the failure direction must be "leave it for him".

## Not decided / not checked

- `divineos landing` (the status line) timed out after more than two minutes today and its background run ended with exit 120; it cannot be a dependable trigger until it is fast.
- I have not run `file-confirm` on a real request. I do not know that it writes the tree-hash line into each CONFIRMS finding the way my hand-filed ones do.
- Both seats must run the same build (rule 17); Aria has not read this.
- A walk and a pre-registration are owed before slice B.
