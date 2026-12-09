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

## The test that pins it

A stored correction carrying a held phrase, with an embedding identical to the prompt, must
not come back. The same line with the phrase removed must come back (the control proving the
test can see a surfaced line).

## What retires it

When Dad and Aether have replaced the harsh words in the store, the code list goes empty and
the sidecar stays as the way to add one if a new one is found.
