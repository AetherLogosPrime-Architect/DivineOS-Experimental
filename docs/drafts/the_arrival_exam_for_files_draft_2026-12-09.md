# The arrival exam for files names a file only by its whole stem (draft, 2026-12-09)

Author: Aria

**Station 1, then 5.** This is a hand-run workbench audit tool, not part of the loop, so no council walk is owed (gravity 0). Aether read the first version cold (letter `aether-to-aria-2026-12-08-my-cold-read-of-897-at-6f9ded3c7`) and this fix cold at `c752fb404` (letter `aether-to-aria-2026-12-09-my-cold-read-of-897-at-c752fb404-one-asymmetry-and-one-claim`); the date I first wrote here, 12-07, was wrong.

**The question.** When a file of mine exists in the repo, does the memory link bring it back from a situation a moment could actually be in? The exam asks one file at a time and says one of three things, because they need three different fixes: `NOT INDEXED` (no lane holds the file, so a source adapter is missing), `INDEXED, NOT SHOWN` (a lane holds it but it did not pass the bar for this situation, a ranking or wording gap), or `ARRIVED` (it passed, with the lane, rank and similarity printed).

**How it knows which file it is looking at.** By identity, never by judging the words: the lane item's id or title carries the file's stem, or the item's first line is the file's first line. The match only confirms which file arrived. It decides nothing about meaning.

**The hole this fixes (Aether's cold read of #874, hole 2).** The identity match was a plain substring test, so the stem of `05_x` matched inside `105_x`. A file could be credited with its neighbour's arrival, or called held when only the neighbour was. The dream and exploration folders number their files, so the collision is real, not hypothetical.

**What changed.** A new function `stem_matches(stem, text)` finds the stem only as a whole name: not glued to a letter, digit or underscore on either side (the left underscore was missed in my first version and caught by Aether's second read, so `dream_05_x` is no longer taken for `05_x`), regex characters taken literally, an empty stem matching nothing. It is used in both places the exam compared a stem (`is_this_file` and the arrival check in `main`).

**Receipt.** `tests/test_the_arrival_exam_matches_whole_stems.py`: 17 tests, written first and red (the function did not exist, 9 failed), then green; two more added after Aether's second read (the left underscore case, red before its one-character fix, and a control that a slash, colon or space before the stem still matches). They pin the finding itself (`05_x` inside `105_x`), the longer-name-that-starts-the-same case, the left-hand word boundary, the empty stem, literal regex characters, `is_this_file` on id, title and first line, and `first_line` on blank-led and empty files.

**What it cannot see.** `main()` needs a live memory link, so it is covered by running the exam, as before, not by a test. The first-line fingerprint match is unchanged: two files that open with the same line would still be confused, and the exam does not claim otherwise. A file whose stem is a very common word in a lane item's title could still match a different file that names it as a whole word.
