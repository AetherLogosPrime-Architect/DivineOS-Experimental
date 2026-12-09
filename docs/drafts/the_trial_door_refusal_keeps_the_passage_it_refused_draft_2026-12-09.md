# The trial-in-days refusal keeps the passage it refused (draft, 2026-12-09, Aria)

Status: DRAFT. Walk, tests first, then code. Dad: "ok go ahead and build the passage fix" (2026-12-09 12:05 PM). The door's own design is `a_trial_measured_in_days_is_refused_where_it_is_written_draft_2026-10-21.md`.

## Why
The pre-registration `prereg-fc69f26b3263` for this door reaches its review after the first ten refusals, "each is a TRIAL_IN_DAYS_REFUSED event, read one by one". This morning I read them and found each event stores only `path` and `found` (the duration phrase), not the passage. For six of ten the draft had been rewritten, so the phrase was gone and I could only infer a real trial from the fact of the rewrite. I recorded INCONCLUSIVE because of it. A review that must be read one by one cannot be read when the evidence was thrown away at the moment it was produced.

## The change
`trial_in_days_surface` (in `core/hook_surfaces.py`) already has each hit's `excerpt` (about 140 characters around the duration, from `Hit.excerpt`). It now stores them with the event: a `hits` list of `{duration, trial_word, excerpt}` beside the existing `path` and `found`. `found` is kept as it is, so nothing that reads the old shape breaks. Nothing is stored about the rest of the draft.

A rule for reading, not a function (walk-ac5ad373f314, which dropped a reader helper nothing would call): an old event with no `hits` key kept no passage, and a review reads that as "not stored", never as "nothing was found".

## What it must not do
Slow or block the refusal: it stays inside the existing guard (a failed log line never costs the refusal). Store whole drafts: only the excerpts the refusal text already shows him. Change what is refused.

## Tests first
A refusal event carries `hits` with the excerpt and the trial word for each hit, up to the four shown. The old `found` and `path` keys are unchanged. A log failure still lets the refusal through. A draft with no trial in days writes no event.

## Falsifier
Over the next 10 refusals, each event carries its excerpt and the review can be done by reading them; if any of the 10 has an empty or missing excerpt, the storage is wrong. And the review of this door is then a SUCCESS or FAILED, not another INCONCLUSIVE for lack of evidence.

## Owed
The same question for the other doors that log a refusal as a use: do their events keep what was refused? Not checked here.
