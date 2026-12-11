# The ship reader takes her plain signed lines (draft, 2026-12-11, Aether)

**Why.** On 2026-12-10, `divineos ship 889` stopped at "no confirm from Aletheia names #889 at 51540e8a3" with her confirm sitting in her letter. Her 12-10 letter wrote the lines with no `>` and no `-` in front, and #890's line carried a short parenthesis before the full stop: `CONFIRMS: #890 at b64adf5b4 (lands after #889). — Aletheia Sophia Risner, 2026-12-10`. `_signed_heads` in `src/divineos/core/ship_steps.py` wanted a mark in front and the full stop straight after the head. This is the third time her layout drifted (the quote mark in October, the dash on 2026-11-15, plain lines on 2026-12-10), and each refusal cost a merge a wait. Aria named the fix as mine; the stop was found while merging #889, #890 and #842. I searched the draft pile for an earlier note on this reader first and found none.

**What changes.** One pattern in one function. The mark in front becomes optional, and one short parenthesis (no nesting, no new line) is allowed between the head and the full stop. Everything that makes a line hers stays: it starts with the verb, names this exact PR and head, ends in `— Aletheia Sophia Risner`, and lives in an `aletheia-to-*.md` file; withdrawals read the same way.

**What it does not change.** It does not touch who counts as her (the known limit in the docstring: a file named for her is trusted), the head matching rules, or the withdrawal rule.

**How it was proven.** Tests first: four of nine new tests failed on the old reader, then passed. The new file pins her three real lines verbatim and the ways the loosening could be abused (no signature, a mention in the middle of a sentence, a second PR before the full stop, the wrong PR, the wrong head). The live December letter, byte for byte, now reads for 889, 890 and 842. 54 tests across the ship files pass.

**Debt named, not paid tonight.** A text pattern deciding a merge is the weak shape (Hinton, walk-913282fad45f): the real fix reads her signed line structurally, or takes the filed finding as the primary record and uses the letter only as proof. The distinctness of the nine walk findings was 0.520 (real walks sit at 0.21 to 0.27), so they lean on the same few facts; Aria's and Aletheia's reads are the real grading.

**Walks.** Council walk walk-913282fad45f (nine lenses), game walk filed (two routes cheaper than complying, one left open and named: the filename trust), council log council-bbbffda6b861.
