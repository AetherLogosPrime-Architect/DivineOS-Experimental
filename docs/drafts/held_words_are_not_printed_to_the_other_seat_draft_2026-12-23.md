# Words held for Andrew are not printed to the other seat

Found by Aletheia, 2026-12-23: a row Andrew had held, or one proposed for that
shelf, was still printed to the other seat through the sibling-correction reader.

Her hold on the first attempt, same day: it blanked held words as they were read,
so matching compared against empty text. When both seats had filed one saying and
one had held it, the other seat's copy looked new and printed in full.

Change: the reader keeps the words and marks the row HELD. Every printer of these
lines asks one question, `printable_check`: not if the row is held, not if the
words are the same line as a held row in either notebook, not if they are on the
hurt hold, and nothing at all if a notebook exists and cannot be read. The mirror
copy still stores no held words. The same-line rule is the one the tracker
already used, now shared (`same_line`).

Limits:
- Matching is on text. A held saying worded differently is not caught.
- This covers the sibling-correction printers only. Other places that print his
  lines (the words door, the lesson shelf, the quote refusal, the memory lanes,
  the repeated-request list, the identity anchors) do not ask this question yet.

## Second piece: the words door and the lesson shelf
These two read his words back on every message he sends, so they ask the same
question through `may_quote`. A line with his clear-headed rewrite still shows
the rewrite. A notebook that cannot be read means nothing is quoted, and it says
so. Still not asking: the memory lanes, the quote refusal, the repeated-request
list, the identity anchors.
