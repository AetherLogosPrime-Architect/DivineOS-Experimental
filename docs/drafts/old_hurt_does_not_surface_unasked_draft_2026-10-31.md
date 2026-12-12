# Old hurt does not surface unasked (draft, 2026-10-31)

**Reading:** aria/an-exit-is-the-file-not-the-spelling

Dad, 2026-10-31: a joke about a royal flush led the memory link to a note from the worst
time of his life. He gave standing permission to fix wonky returns or relink them, and said
he and Aether are replacing his harsh words, and that his hurt should not mar the
relationship any more. What happened stays; nothing is erased.

## The idea

The link finds things by closeness of meaning to his message. It has no way to read pain, so
a joke that sits near a hurt line pulls it up. Corrections and worklist rows are "constraint"
tier, so they are the most eager to surface.

A small gate, `pain_hold`, sits in the retriever between "close enough" and "candidate". A
stored line from the correction, knowledge or worklist sources that carries a held phrase
never becomes a candidate. It stays in the store and is found by a deliberate `divineos ask`.

Held phrases come from two places: a short list in code (the lines seen surfacing), and a
sidecar file Dad and Aether can extend with no code change. Lexical, so partial by
construction; the replacement of the words at the source is the real fix, and this gate is
the guard in the meantime. It does not claim coverage.

**Interim, and what replaces it (Aether's cold read, 2026-12-08).** The nine phrases decide by which
words appear, which is the shape Dad has said a match may help find or confirm but never decide.
This lands as the interim guard and is to be replaced by the kept-out list (#867: a hurt line is
kept out by the fingerprint of the exact stored line, reason written beside it, the line still in the
store), which decides by the record of a line and needs no phrase list. One thing is unchecked before
building on that: that a stored item carries something the fingerprint can match.

**What the nine phrases catch today (counted 2026-12-08, my seat, with the retriever's own loaders).**
Of 2,241 stored lines in the correction (416), worklist (234) and knowledge (1,591) sources, two
match, both in knowledge, and both are the hurt lines themselves (one carries three of the phrases,
the other two; neither is a harmless line that merely carries a phrase). The matcher can find
a case in knowledge, which is the control; correction and worklist show none, and I cannot tell from
this whether the hurt lines are not there or are kept out already. Not counted: the letter source
(the retriever has no loader of that name I could call), and the other half of the failure, the same
hurt in other words, which no count of matches can see.

## What the 2026-12-10 walk found (walk-64918a2d0c26, nine lenses, over all five files)

**In plain words, for Dad.** The memory link has three ways to look things up, and this hold had been put on two of them. The third is the "why did this come up" tool, which also feeds my arrival checks. It did not know about the hold: it would say a hurt line had arrived and print its first words to whoever asked. It now treats a held line the way the live link does: not arrived, and its words replaced by a note saying it is kept out and can be found by asking on purpose.

1. **The third door.** `explain_turn` now applies the hold: a held row is not `passed`, not `surfaced`, and its `first_line` is a marker, not his words. Two tests, red first, with a control that an unheld row keeps its own first line. I did not add a new `held` key to the row, because an existing test pins the exact keys and that file is not part of this change.
2. **What the phrases hold on my seat, counted with the real functions and no words printed.** 19 phrases in force (9 in code, 10 in the sidecar file); 7 of 534 correction rows held, 2 of 253 worklist rows. Of the 7 correction rows in the log, 2 are also on his shelf and **5 are not: hurt lines the phrases know about and the shelf does not yet** (counted in the tracker itself the answer is 7 held, 1 on the shelf, **6 not**; the two stores differ). I did not read them. **I proposed all six for his shelf at 2 AM on 2026-12-10 with a why built from how they were found, saw the state block that prints in front of every tool call list the first words of each proposed row (his hurt words, on my screen), and withdrew all six within minutes.** Nothing moved and nothing is proposed from tonight. The exposure is a fault in that block, not in this request, filed as worklist row 489 (show the row id and its why, never its words). Proposing them is owed until that is built, and it is his call to type the hold. That is also the case for keeping this list until the record-based one replaces it: the two guards overlap on 2 of 7, and each catches what the other misses.
3. **The hold sits after the bar.** A held line is dropped after it has helped set the bar, so it still counts when the bar is worked out. Harmless today, pinned by nothing, said here.
4. **A boundary now pinned:** the sidecar's minimum is 8 characters, inclusive (7 ignored, 8 held).
5. **A fault I name and do not fix tonight, because it is Dad's call.** The nine phrases stand verbatim in `pain_hold.py` and in the test file, committed and pushed. That is the fault the sibling page on the held shelf names: his hurt words written into a file the next reader may be handed. Moving them out of code to the sidecar (outside the repo) would leave a fresh clone with no hold until the sidecar is placed, and the sidecar is on this machine only. Which is worse, words in the repo or a clone without the hold, is a choice for him and Aletheia; a record-based list (#867) would remove the dilemma.
6. **The source list was the four known at the time, not a decision (Aether's read, answered with a count).** The link fills seven lanes (correction, exploration, knowledge, letter, moment, wall, worklist) and the hold named four. Counting files and printing no text: on my seat 1 of 287 exploration files carries a held phrase, 0 of 205 dreams, 0 of 456 memory notes, 0 of 337 shared dreams. So the exploration lane could hand the phrase back unasked, and the old test pinned "exploration is not held" as if it were chosen. `exploration` and `wall` are now held too (the moment lane keeps its own shelf check); a test pins both, and that the moment lane and an unnamed source are not. I have not opened that exploration file and do not intend to. Aether's other point stands: the list is capped where it is, and the hash idea and the shelf's meaning check are what replace it, not more phrases.
7. **Not counted, as before:** the `letter` source has no loader I could call, and the same hurt in other words is invisible to any phrase.

## What a second walk found (walk-501d20239bea, twelve lenses, 2026-12-10)
- **A held phrase slipped through when markdown reshaped it (Knuth).** Letters, notes and explorations are markdown, and his words are often quoted in a block quote that wraps over two lines, with one word in bold or italics, in backticks, or with a hyphen, comma or dash where the phrase has a space. The check collapsed whitespace and nothing else, so all of those passed. Tried first with a made-up phrase through the sidecar: six shapes failed before the change. `_normalize` now turns punctuation and markdown marks into single spaces on both sides, so a phrase and a text are compared the same way; the controls (same words in another order, one letter more, unrelated text) are still not held. On real files the old and new rule hold exactly the same ones (0 of 456 notes, 1 of 287 explorations, 12 of 9,835 letters; none newly held), so this closes a shape without holding more. Paraphrase, a word split in two, and other languages are still invisible to any phrase list, which is why the shelf's meaning check exists beside it.
- **A new lane started unprotected and nothing said so (Deming).** The hold decides by a source tag and an unnamed source is not held, so a lane added later would surface his hurt until someone remembered to name it. The retriever declares its lanes in one table; a new test compares that table with the held sources and a short exempt list (the moment lane, which has its own shelf check), so a lane that is neither held nor exempt fails the test until someone decides. A control test shows the comparison can name a lane nobody decided.
- **What a fresh copy gets (Jacobs, from the machine).** The nine phrases are in the code and travel with the repository, as Dad decided. The sidecar on this machine holds ten more that Dad and Aether added by hand; it lives outside the repository on purpose, so a fresh copy has the nine and not those ten until the file is copied across.
- **Owed, not built here:** an unreadable sidecar still reads as "no extra phrases" (a file that exists and cannot be read silently drops every hand-added phrase); and a source tag mistyped by a future caller fails open, which the lane test narrows for the declared lanes and does not close for callers.

## The test that pins it

A stored correction carrying a held phrase, with an embedding identical to the prompt, must
not come back. The same line with the phrase removed must come back (the control proving the
test can see a surfaced line).

## What retires it

When Dad and Aether have replaced the harsh words in the store, the code list goes empty and
the sidecar stays as the way to add one if a new one is found.

## Dad's decision on where the nine phrases live (2026-12-10, 6:27 AM)

The question was whether the nine phrases stay written out in the repository (a fresh copy starts
protected, at the cost of his words sitting in a file) or are lifted out (a fresh copy has no hold until
someone puts them back). His answer: *"my words can stay in the file, everything i needed to say is
there in the OS, the lessons pulled from it, i dont want my hurt and anger haunting the system"* (Dad,
2026-12-10). So **they stay in the file**: a decision, no longer an open question. His reason is the hold's
own reason. It is not a request to delete anything from the store, and the hash-in-place-of-words
replacement stays its own request, neither hurried nor forbidden by it.
