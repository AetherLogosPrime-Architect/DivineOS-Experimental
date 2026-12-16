# The extractor stops filing a hook's complaint text as lessons (draft, written 2026-12-09 for a request opened 2026-11-06, Aether)

Status: the change is built and tested; this note is the design page the board asked the branch to carry. It was missing from the branch and is added now, honestly late.

## What happened, measured

A hook's complaint text arrives in the same channel as his words, so the knowledge extractor read it as something he said and filed it as knowledge: 32 of them, as OBSERVATION, DIRECTION and PRINCIPLE entries, found 2026-11-06. Those entries then came back at the top of my turns as noise, the gate's own wording shown to me as if it were a lesson.

## The change, small

`_is_extraction_noise` in `core/knowledge/_text.py` now asks the house's one list of what the harness writes, `core/harness_envelopes.nothing_of_his`, and treats a text that is only the machine's opener as noise. It does not carry a second copy of that list, because a private copy is what let one reader miss an opener another already knew. The check looks at the start of the text only, and sees through the extractor's own prefix ("I should: Stop hook feedback: ..."), so a sentence that mentions a hook's feedback in the middle is judged on its own terms.

## What it must not do

Drop real knowledge that only mentions a hook. The control test pins it on the real function, not only the helper: "I will add a reason to any hook feedback that arrives without one" is kept as a PRINCIPLE.

## Tests

Four, in `tests/test_extraction_noise.py`: a stop-hook complaint is noise for every kind; a complaint behind the extractor's own prefix is noise too; the machine's other openers (a PreToolUse error, a UserPromptSubmit success line) are noise by the one house list; and real knowledge that only mentions a hook still passes.

## What it cannot see

Complaint text that has been reworded by the time it reaches the extractor, or a machine opener the one list does not yet know. The one list is the place to add a new opener; this check follows it.

## Falsifier

If a hook's complaint text is filed as knowledge after this lands, the list missed an opener or the text reached the extractor in a shape the opener check does not see; either is found by looking for knowledge entries that begin with a hook name.
