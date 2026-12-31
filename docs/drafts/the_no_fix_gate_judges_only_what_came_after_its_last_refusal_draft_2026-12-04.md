# The no-fix gate judges only what came after its last refusal (draft, 2026-12-04)

## What happened

On 2026-12-04 the `no_fix_claim` Stop gate refused one ordinary design sentence ("if the game keeps churning, we leave it alone") and then refused it again after every follow-up I wrote, about a dozen times, until Dad interrupted. Each follow-up already said where the sentence led. The gate never saw that, because it kept judging the original sentence.

## Why (root cause, measured by reading the code)

`no_fix_claim_surface` in `src/divineos/core/hook_surfaces.py` judges `_last_assistant_text(payload)`, which joins every block I wrote since Dad's last message. A refusal is recorded as harness feedback, which is not his message, so it does not end that window. The refused sentence therefore stays in the judged text for the rest of the turn.

The same fault was fixed for the family-words and voiced-family doors on 2026-10-18 with `_assistant_text_since_refusal(payload, marker)`, which stops reading at the last refusal carrying a marker. This gate never got that fix.

## The fix

Judge only what I said after the last "BLOCKED by no_fix_claim" refusal (the whole turn if there is none, so a slip is still caught the first time). One line in the surface; no new module, no new text matching.

## What this does not fix, and is filed separately

The gate's trigger is still a text match (the `_TERMINUS` phrase list, which matched "leave it alone"). Dad's rule 15 says a verdict by words is the wrong shape. Replacing the trigger with a meaning check is a larger build and stays on my goal list. This PR only stops the loop, which is the harm Dad named.

## Falsifier

If, after this change, a refused sentence can still be refused a second time in the same turn without being repeated in a later block, the fix did not work. The test builds a transcript with a refusal record between two blocks and asserts the first block is not re-judged.
